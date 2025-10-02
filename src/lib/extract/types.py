from typing import Any
from pydantic import BaseModel


class Document(BaseModel):
    "PK, can be hash of content"
    id: str 
    content: str
    content_hash: str
    metadata: dict[str, Any] = {}
    
    def __str__(self):
        return f"Document(id={self.id}, content_hash={self.content_hash}, metadata={self.metadata})"