from pydantic import BaseModel
from typing import List
from lib.extract.types import Document
from lib.utils.hash import hash_string
from lib.utils.paginators import chunker

class ChunkerConfig(BaseModel):
    chunk_type: str = 'one'
    chunk_size: int = 0

class DocumentChunk(BaseModel):
    content: str
    content_hash: str
    document_id: str 
    chunk_type: str
    chunk_selector: str | int

class ChunkerError(Exception):
    def __init__(self, message: str, document: Document, chunk_config: ChunkerConfig):
        self.message = message
        self.document = document
        self.chunk_config = chunk_config
        super().__init__(self.message)

    def __str__(self):
        return f"ChunkerError: {self.message} for document {self.document.id}. Chunk type: {self.chunk_config.chunk_type}. Chunk size: {self.chunk_config.chunk_size}"

class ChunkerBase():
    
    def _chunk(self, document: Document, chunk_config: ChunkerConfig) -> List[DocumentChunk]:
        if chunk_config.chunk_type == 'one':
            chunks = [
                DocumentChunk(
                    content=document.content,
                    content_hash=str(hash_string(document.content)),
                    document_id=document.id,
                    chunk_selector=0,
                    chunk_type=chunk_config.chunk_type
                )
            ]
            return chunks
        if chunk_config.chunk_type == 'lines':
            lines = document.content.splitlines()
            size = chunk_config.chunk_size if chunk_config.chunk_size != 0 else len(lines)
            chunks = []
            for i in range(0, len(lines), size):
                chunk_lines = lines[i:i+size]
                chunk_content = '\n'.join(chunk_lines)
                chunks.append(
                    DocumentChunk(
                        content=chunk_content,
                        content_hash=str(hash_string(chunk_content)),
                        document_id=document.id,
                        chunk_selector=i//size,
                        chunk_type=chunk_config.chunk_type
                    )
                )
            return chunks
        if chunk_config.chunk_type == 'chars':
            return [
                DocumentChunk(
                        content=chunk,
                        content_hash=str(hash_string(chunk)),
                        document_id=document.id,
                        chunk_selector=i,
                        chunk_type=chunk_config.chunk_type
                    )
                for i, chunk in enumerate(chunker(document.content, chunk_config.chunk_size))
            ]
        else:
            raise ValueError(f"Chunk type {chunk_config.chunk_type} not supported")

            
    def chunk(self, document: Document, chunk_config: ChunkerConfig) -> List[DocumentChunk]:
        try:
            chunks = self._chunk(document, chunk_config)

            for chunk in chunks:
                if chunk_config.chunk_size != 0 and len(chunk.content) > chunk_config.chunk_size:
                    raise ChunkerError(f"Chunk is too large, max size is {chunk_config.chunk_size} characters", document, chunk_config)

            return chunks
        except ChunkerError as e:
            raise e
        except Exception as e:
            raise ChunkerError(str(e), document, chunk_config) from e