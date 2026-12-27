import api from "@/services/api"

import type {

  ChatRequest,
  ChatResponse,
  SessionCreate,
  SessionResponse,
  ChatHistoryResponse,
  SessionDeleteResponse,
  WorkflowResponse

} from "@/types/chat"


export const chatService = {

  // Send question

  async sendMessage(request: ChatRequest): Promise<ChatResponse> {

    const response = await api.post<ChatResponse>("/api/chat", request)

    return response.data

  },


  // Create session

  async createSession(

    request: SessionCreate

  ): Promise<SessionResponse> {

    const response =
      await api.post<SessionResponse>(
        "/api/chat/sessions",
        request
      )

    return response.data

  },


  // Get all sessions

  async getSessions():
    Promise<SessionResponse[]> {

    const response =
      await api.get<SessionResponse[]>(
        "/api/chat/sessions"
      )

    return response.data

  },


  // Get chat history

  async getHistory(

    sessionId: string

  ): Promise<ChatHistoryResponse> {

    const response =
      await api.get<ChatHistoryResponse>(
        `/api/chat/sessions/${sessionId}/history`
      )

    return response.data

  },


  // Delete session

  async deleteSession(

    sessionId: string

  ): Promise<SessionDeleteResponse> {

    const response =
      await api.delete<SessionDeleteResponse>(
        `/api/chat/sessions/${sessionId}`
      )

    return response.data

  },


  // Get Mermaid workflow

  async getWorkflow():
    Promise<WorkflowResponse> {

    const response =
      await api.get<WorkflowResponse>(
        "/api/chat/workflow"
      )

    return response.data

  }

}