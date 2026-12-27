// Agent status

export type AgentStatus =
  | "success"
  | "fallback"
  | "error"


export type MessageRole =
  | "user"
  | "assistant"

// Chat request

export interface ChatRequest {

  question: string
  session_id?: string | null
  document_id?: string | null

}

// Source citations

export interface SourceResponse {

  source_id: number
  document_id: string | null
  file_name: string
  page: number | null
  chunk_id: string | null
  similarity: number

}

// Execution trace

export interface TraceResponse {

  node: string
  message: string
  status: string
  timestamp: string
  duration_ms: number
  details: Record<string, unknown>

}

// Agentic RAG response

export interface ChatResponse {

  session_id: string

  question: string
  final_query: string
  document_id: string | null

  answer: string

  sources: SourceResponse[]
  execution_trace: TraceResponse[]

  status: AgentStatus

  grounded: boolean
  relevant: boolean
  total_chunks: number

  retrieval_retries: number
  generation_retries: number
  execution_time_ms: number

  error: string | null

}
// Chat session

export interface SessionCreate {

  title: string

}


export interface SessionResponse {

  id: string
  title: string
  created_at: string
  updated_at: string

}
// Stored chat messages

export interface MessageResponse {

  id: number
  session_id: string
  document_id: string | null

  role: MessageRole
  content: string

  sources: SourceResponse[]
  execution_trace: TraceResponse[]

  status: string
  grounded: boolean

  final_query: string | null

  retrieval_retries: number
  generation_retries: number
  execution_time_ms: number

  error: string | null
  created_at: string

}


// Chat history

export interface ChatHistoryResponse {

  session: SessionResponse
  messages: MessageResponse[]

}


// Delete session

export interface SessionDeleteResponse {

  message: string
  session_id: string

}


// Mermaid workflow

export interface WorkflowResponse {

  format: string
  workflow: string

}