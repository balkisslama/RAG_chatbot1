from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.api import upload, chat, search, index
import os

app = FastAPI(
    title="AI Chatbot API with RAG (Groq)", 
    version="2.0.0",
    description="Custom RAG system with document upload, embedding, and AI-powered chat using Groq API (LLaMA 3.1 70B). Works with or without document context."
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(upload.router, tags=["Upload & Processing"])
app.include_router(chat.router, tags=["Chat"])
app.include_router(search.router, tags=["Search"])
app.include_router(index.router, tags=["Index"])

# Mount static files for web console
app.mount("/console", StaticFiles(directory="web_console", html=True), name="console")

# Create upload directory
os.makedirs("uploads/default", exist_ok=True)

@app.get("/")
async def root():
    return {
        "message": "AI Chatbot API with RAG (Groq)", 
        "version": "2.0.0",
        "llm_provider": "Groq API",
        "llm_model": "llama-3.3-70b-versatile",
        "status": "running",
        "docs": "/docs",
        "web_console": "/console/index.html",
        "endpoints": {
            "upload_and_process": "/upload-and-process",
            "chat": "/chat (workspace_id is optional - works with or without RAG)",
            "search": "/search",
            "health": "/health"
        }
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "version": "2.0.0",
        "components": {
            "api": "operational",
            "vector_store": "operational",
            "embedding_service": "operational"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)