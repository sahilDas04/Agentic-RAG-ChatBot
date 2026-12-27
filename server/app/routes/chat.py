import logging
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request
)
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.database.models import (
    ChatSession,
    ChatMessage,
    DocumentModel,
    utc_now
)
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    SessionCreate,
    SessionResponse,
    ChatHistoryResponse
)
from app.agents.graph import get_agentic_rag
from app.config import settings
from app.core.rate_limit import limiter


router = APIRouter(
    prefix="/api/chat",
    tags=["Chat"]
)

logger = logging.getLogger(__name__)


# Create Chat Session

@router.post("/sessions", response_model=SessionResponse, status_code=201)
def create_session(request: SessionCreate, db: Session = Depends(get_db)):

    session = ChatSession(
        title=request.title.strip() or "New Chat"
    )

    db.add(session)

    db.commit()

    return session


# Get All Chat Sessions

@router.get("/sessions", response_model=list[SessionResponse])
def get_sessions(db: Session = Depends(get_db)):

    statement = select(
        ChatSession
    ).order_by(
        ChatSession.updated_at.desc()
    )

    return db.scalars(statement).all()


# Get Chat History

@router.get("/sessions/{session_id}/history", response_model=ChatHistoryResponse)
def get_chat_history(session_id: str, db: Session = Depends(get_db)):

    session = db.get(
        ChatSession,
        session_id
    )

    if session is None:

        raise HTTPException(
            status_code=404,
            detail="Chat session not found."
        )

    statement = select(
        ChatMessage
    ).where(
        ChatMessage.session_id == session_id
    ).order_by(
        ChatMessage.id.asc()
    )

    messages = db.scalars(statement).all()

    return {
        "session": session,
        "messages": messages
    }


# Delete Chat Session

@router.delete("/sessions/{session_id}")
def delete_session(session_id: str, db: Session = Depends(get_db)):

    session = db.get(
        ChatSession,
        session_id
    )

    if session is None:

        raise HTTPException(
            status_code=404,
            detail="Chat session not found."
        )

    db.delete(session)

    db.commit()

    return {
        "message": "Chat session deleted successfully.",
        "session_id": session_id
    }


# Get Agent Workflow

@router.get("/workflow")
def get_workflow():

    agent = get_agentic_rag()

    return {
        "format": "mermaid",
        "workflow": agent.get_mermaid()
    }


# Execute Agentic RAG

@router.post("", response_model=ChatResponse)
@limiter.limit(settings.CHAT_RATE_LIMIT)
def chat(request: Request, payload: ChatRequest, db: Session = Depends(get_db)):

    # Validate selected document
    if payload.document_id:

        document = db.get(
            DocumentModel,
            payload.document_id
        )

        if document is None:

            raise HTTPException(
                status_code=404,
                detail="Document not found."
            )

        if document.status != "ready":

            raise HTTPException(
                status_code=409,
                detail="Document is not available."
            )

    # Prevent retrieval during incomplete deletion
    if payload.document_id is None:

        unavailable_document = db.scalar(
            select(DocumentModel.id)
            .where(DocumentModel.status != "ready")
            .limit(1)
        )

        if unavailable_document:

            raise HTTPException(
                status_code=409,
                detail="Finish pending document deletion first."
            )

    # Validate existing session
    if payload.session_id:

        session = db.get(
            ChatSession,
            payload.session_id
        )

        if session is None:

            raise HTTPException(
                status_code=404,
                detail="Chat session not found."
            )

    else:

        session = None

    try:

        # Release read transaction before long LLM call
        db.commit()

        # Execute existing Agentic RAG engine
        agent = get_agentic_rag()

        result = agent.run(
            question=payload.question,
            document_id=payload.document_id
        )

        # Create session when needed
        if session is None:

            session = ChatSession(
                title=payload.question[:60]
            )

            db.add(session)

            db.flush()

        elif session.title == "New Chat":

            session.title = payload.question[:60]

        # Save user message
        user_message = ChatMessage(
            session_id=session.id,
            document_id=payload.document_id,
            role="user",
            content=payload.question
        )

        db.add(user_message)

        # Ensure correct message order
        db.flush()

        # Save assistant message
        assistant_message = ChatMessage(
            session_id=session.id,
            document_id=payload.document_id,
            role="assistant",

            content=result["answer"],
            sources=result["sources"],

            execution_trace=result[
                "execution_trace"
            ],

            status=result["status"],
            grounded=result["grounded"],

            final_query=result["final_query"],

            retrieval_retries=result[
                "retrieval_retries"
            ],

            generation_retries=result[
                "generation_retries"
            ],

            execution_time_ms=result[
                "execution_time_ms"
            ],

            error=result.get("error")
        )

        db.add(assistant_message)

        session.updated_at = utc_now()

        # Save messages and session
        db.commit()

        return {
            "session_id": session.id,
            **result
        }

    except Exception as error:

        db.rollback()

        logger.exception(
            "Agentic RAG chat failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to process the question."
        ) from error