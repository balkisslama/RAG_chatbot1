#This endpoint successfully uploads a file, 
#saves it with a unique name, and returns information about the upload!

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from app.models.schemas import UploadResponse, ProcessingResponse, FileType, DocumentStatus
from app.services.document_ingestion_service import DocumentIngestionService
import os
import uuid
from datetime import datetime
import magic
import logging

logger = logging.getLogger(__name__)

router = APIRouter()
ingestion_service = DocumentIngestionService()

def detect_file_type(content: bytes, filename: str) -> str:
    """Detect file type"""
    mime = magic.from_buffer(content, mime=True)
    ext = filename.split('.')[-1].lower()
    
    if 'pdf' in mime or ext == 'pdf':
        return 'pdf'
    elif 'image' in mime or ext in ['png', 'jpg', 'jpeg']:
        return 'image'
    elif ext == 'txt':
        return 'text'
    else:
        return ext

@router.post("/upload", response_model=UploadResponse)
async def upload_file(file: UploadFile = File(...), workspace_id: str = "default"):
    """Upload a file (returns immediately with PENDING status)"""
    
    content = await file.read()
    file_size = len(content)
    
    file_type = detect_file_type(content, file.filename)
    doc_id = str(uuid.uuid4())
    
    workspace_dir = os.path.join("uploads", workspace_id)
    os.makedirs(workspace_dir, exist_ok=True)
    
    file_path = os.path.join(workspace_dir, f"{doc_id}_{file.filename}")
    
    with open(file_path, 'wb') as f:
        f.write(content)
    
    return UploadResponse(
        document_id=doc_id,
        filename=file.filename,
        file_type=file_type,
        size=file_size,
        status=DocumentStatus.PENDING,
        uploaded_at=datetime.now()
    )

@router.post("/upload-and-process", response_model=ProcessingResponse)
async def upload_and_process_file(
    file: UploadFile = File(...), 
    workspace_id: str = "default",
    background_tasks: BackgroundTasks = None
):
    """
    Upload a file and process it through the complete RAG pipeline:
    1. Extract text/data from the file
    2. Chunk the content into smaller pieces
    3. Generate embeddings for each chunk
    4. Store in vector database for retrieval
    
    This endpoint processes synchronously and returns the full result.
    """
    
    try:
        # Read file content
        content = await file.read()
        file_size = len(content)
        
        # Detect file type
        file_type = detect_file_type(content, file.filename)
        doc_id = str(uuid.uuid4())
        
        # Save file
        workspace_dir = os.path.join("uploads", workspace_id)
        os.makedirs(workspace_dir, exist_ok=True)
        
        file_path = os.path.join(workspace_dir, f"{doc_id}_{file.filename}")
        
        with open(file_path, 'wb') as f:
            f.write(content)
        
        logger.info(f"File uploaded: {file_path}")
        
        # Process through RAG pipeline
        result = ingestion_service.ingest_document(
            file_path=file_path,
            file_type=file_type,
            document_id=doc_id,
            filename=file.filename,
            workspace_id=workspace_id
        )
        
        return ProcessingResponse(**result)
        
    except Exception as e:
        logger.error(f"Error uploading and processing file: {str(e)}")
        raise HTTPException(500, f"Upload and processing failed: {str(e)}")

@router.post("/process/{document_id}", response_model=ProcessingResponse)
async def process_document(document_id: str, workspace_id: str = "default"):
    """
    Process a previously uploaded document through the RAG pipeline.
    Use this if you uploaded with /upload and want to process later.
    """
    
    try:
        # Find the file
        workspace_dir = os.path.join("uploads", workspace_id)
        
        if not os.path.exists(workspace_dir):
            raise HTTPException(404, f"Workspace {workspace_id} not found")
        
        # Find file matching document_id
        file_path = None
        filename = None
        
        for file in os.listdir(workspace_dir):
            if file.startswith(document_id):
                file_path = os.path.join(workspace_dir, file)
                filename = file.split('_', 1)[1]  # Remove doc_id prefix
                break
        
        if not file_path:
            raise HTTPException(404, f"Document {document_id} not found")
        
        # Detect file type
        with open(file_path, 'rb') as f:
            content = f.read()
        
        file_type = detect_file_type(content, filename)
        
        # Process through RAG pipeline
        result = ingestion_service.ingest_document(
            file_path=file_path,
            file_type=file_type,
            document_id=document_id,
            filename=filename,
            workspace_id=workspace_id
        )
        
        return ProcessingResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing document: {str(e)}")
        raise HTTPException(500, f"Processing failed: {str(e)}")

@router.delete("/document/{document_id}")
async def delete_document(document_id: str, workspace_id: str = "default"):
    """Delete a document and all its chunks from the vector store"""
    
    try:
        result = ingestion_service.delete_document(workspace_id, document_id)
        
        # Also delete the file
        workspace_dir = os.path.join("uploads", workspace_id)
        for file in os.listdir(workspace_dir):
            if file.startswith(document_id):
                file_path = os.path.join(workspace_dir, file)
                os.remove(file_path)
                break
        
        return result
        
    except Exception as e:
        logger.error(f"Error deleting document: {str(e)}")
        raise HTTPException(500, f"Deletion failed: {str(e)}")