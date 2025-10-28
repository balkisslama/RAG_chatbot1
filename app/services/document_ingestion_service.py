from app.services.file_processor import FileProcessor
from app.services.embedding_service import EmbeddingService
from app.services.vector_store import VectorStore
from app.utils.text_utils import TextChunker
from app.models.schemas import FileType, DocumentStatus
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


class DocumentIngestionService:
    """Orchestrates the complete RAG pipeline: extract -> chunk -> embed -> store"""

    def __init__(self):
        self.file_processor = FileProcessor()
        self.text_chunker = TextChunker()
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStore()

    def ingest_document(self, file_path: str, file_type: str,
                        document_id: str, filename: str,
                        workspace_id: str) -> Dict[str, Any]:
        """
        Complete document ingestion pipeline:
        1. Extract text and metadata from file
        2. Chunk the text into smaller pieces
        3. Generate embeddings for each chunk
        4. Store chunks and embeddings in vector database

        Args:
            file_path: Path to the uploaded file
            file_type: Type of file (pdf, image, text, etc.)
            document_id: Unique identifier for the document
            filename: Original filename
            workspace_id: Workspace identifier for multi-tenancy

        Returns:
            Dictionary with processing results
        """

        try:
            logger.info(f"Starting ingestion for document {document_id}")

            # Step 1: Extract data from file
            logger.info(f"Extracting content from {file_type} file")
            processed_data = self.file_processor.process_file(
                file_path=file_path,
                file_type=FileType(file_type),
                doc_id=document_id,
                filename=filename
            )

            content = processed_data['content']
            metadata = processed_data['metadata']

            if not content or len(content.strip()) < 10:
                raise ValueError("No meaningful content extracted from file")

            # Step 2: Chunk the text
            logger.info(f"Chunking text content")
            chunks = self.text_chunker.chunk_text(
                text=content,
                document_id=document_id
            )

            if not chunks:
                raise ValueError("No chunks created from content")

            # Add additional metadata to chunks
            for chunk in chunks:
                chunk['metadata'] = {
                    'filename': filename,
                    'file_type': file_type,
                    'language': metadata.get('language', 'unknown'),
                    **metadata
                }

            logger.info(f"Created {len(chunks)} chunks")

            # Step 3: Generate embeddings
            logger.info(f"Generating embeddings for {len(chunks)} chunks")
            chunk_texts = [chunk['content'] for chunk in chunks]
            embeddings = self.embedding_service.embed_batch(chunk_texts)

            logger.info(f"Generated {len(embeddings)} embeddings")

            # Step 4: Store in vector database
            logger.info(f"Storing chunks in vector database")
            self.vector_store.add_chunks(
                workspace_id=workspace_id,
                chunks=chunks,
                embeddings=embeddings
            )

            logger.info(f"Successfully ingested document {document_id}")

            return {
                'status': DocumentStatus.COMPLETED,
                'document_id': document_id,
                'chunk_count': len(chunks),
                'metadata': metadata,
                'message': f'Successfully processed {filename} into {len(chunks)} chunks'
            }

        except Exception as e:
            logger.error(f"Error ingesting document {document_id}: {str(e)}")
            return {
                'status': DocumentStatus.FAILED,
                'document_id': document_id,
                'error': str(e),
                'message': f'Failed to process {filename}: {str(e)}'
            }

    def delete_document(self, workspace_id: str, document_id: str) -> Dict[str, Any]:
        """Delete a document and all its chunks from the vector store"""

        try:
            self.vector_store.delete_document(workspace_id, document_id)
            return {
                'status': 'success',
                'message': f'Deleted document {document_id}'
            }
        except Exception as e:
            logger.error(f"Error deleting document {document_id}: {str(e)}")
            return {
                'status': 'failed',
                'error': str(e)
            }
