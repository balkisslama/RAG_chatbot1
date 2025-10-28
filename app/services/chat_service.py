from groq import Groq
from app.config import settings
from app.services.retrieval_service import RetrievalService
from typing import List, Dict, Optional
import uuid
import logging

logger = logging.getLogger(__name__)

class ChatService:
    def __init__(self):
        self.retrieval_service = RetrievalService()
        self.conversations = {}  # In-memory (use DB in production)
        
        # Initialize Groq client
        logger.info(f"Initializing Groq API with model: {settings.LLM_MODEL}")
        self.client = Groq(api_key=settings.GROQ_API_KEY)
        logger.info("Groq API client initialized successfully")
    
    def chat(self, message: str, workspace_id: Optional[str] = None, 
             conversation_id: Optional[str] = None,
             filters: Optional[Dict] = None,
             prompt_template: Optional[str] = None) -> Dict:
        """Chat with optional RAG"""
        
        # Create or get conversation
        if not conversation_id:
            conversation_id = str(uuid.uuid4())
            self.conversations[conversation_id] = []
        
        # Retrieve relevant context only if workspace_id is provided and valid
        search_results = []
        # Only search if workspace_id is provided, not empty, and not a placeholder value
        if workspace_id and workspace_id not in ["string", "", "null", "none"]:
            try:
                search_results = self.retrieval_service.hybrid_search(
                    query=message,
                    workspace_id=workspace_id,
                    filters=filters
                )
                # If no results found, just continue without context
                if not search_results:
                    logger.info(f"No documents found for workspace_id: {workspace_id}. Continuing without RAG context.")
            except Exception as e:
                logger.warning(f"Retrieval failed: {str(e)}. Continuing without context.")
                search_results = []
        
        # Build context
        context = self._build_context(search_results) if search_results else None
        
        # Build prompt
        system_prompt = prompt_template or self._default_system_prompt(has_context=bool(search_results))
        user_prompt = self._build_user_prompt(message, context) if context else message
        
        # Get conversation history
        history = self.conversations.get(conversation_id, [])
        
        # Build messages for Groq API
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history (last 10 messages)
        for msg in history[-10:]:
            messages.append({"role": msg['role'], "content": msg['content']})
        
        # Add current user message
        messages.append({"role": "user", "content": user_prompt})
        
        # Generate response using Groq API
        try:
            response = self.client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=messages,
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_LENGTH,
            )
            
            # Extract assistant's response
            assistant_message = response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Groq API error: {str(e)}", exc_info=True)
            assistant_message = "I apologize, but I'm having trouble generating a response. Please try again."
        
        # Update conversation history
        self.conversations[conversation_id].append(
            {"role": "user", "content": message}
        )
        self.conversations[conversation_id].append(
            {"role": "assistant", "content": assistant_message}
        )
        
        return {
            "response": assistant_message,
            "sources": search_results,
            "conversation_id": conversation_id
        }
    
    def _build_context(self, search_results: List[Dict]) -> str:
        """Format search results into context"""
        
        if not search_results:
            return "No relevant information found."
        
        context_parts = []
        for i, result in enumerate(search_results, 1):
            context_parts.append(
                f"[Source {i}]\n{result['content']}\n"
            )
        
        return "\n".join(context_parts)
    
    def _default_system_prompt(self, has_context: bool = True) -> str:
        """Default system prompt"""
        if has_context:
            return """You are a helpful AI assistant. You answer questions based on the provided context.

Rules:
1. Only use information from the provided context
2. If the context doesn't contain relevant information, say so
3. Cite sources when appropriate [Source N]
4. Be concise and accurate
5. If asked about something not in the context, politely explain you can only answer based on the available documents"""
        else:
            return """You are a helpful AI assistant. Answer questions in a clear, accurate, and concise manner."""
    
    def _build_user_prompt(self, query: str, context: str) -> str:
        """Build user prompt with context"""
        return f"""Context:
{context}

Question: {query}

Please answer based on the context provided above."""