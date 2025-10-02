from pydantic import BaseModel
from qdrant_client import models

Point = models.PointStruct

class PointPayload(BaseModel):
    document_id: str 
    chunk_type: str
    chunk_hash: str
    chunk_selector: str | int
    chunk_content: str
    
class ScoredPoint(BaseModel):
    id: str | int
    score: float
    payload: PointPayload