# This endpoint takes your message and generates a response.
# If workspace_id is provided, it finds relevant info from uploaded documents (RAG).
# Otherwise, it works as a regular chatbot without context.

from fastapi import APIRouter, HTTPException
from app.models.schemas import ChatRequest, ChatResponse
from app.services.chat_service import ChatService

router = APIRouter()
chat_service = ChatService()

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Chat endpoint with optional RAG"""
    
    try:
        result = chat_service.chat(
            message=request.message,
            workspace_id=request.workspace_id,
            conversation_id=request.conversation_id,
            filters=request.filters
        )
        
        return ChatResponse(**result)
        
    except Exception as e:
        raise HTTPException(500, f"Chat failed: {str(e)}")