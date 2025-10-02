from pydantic import BaseModel

from lib.transform.chunker import ChunkerConfig

class TransformConfig(BaseModel):
    chunker_config: ChunkerConfig = ChunkerConfig()
    semantic_type: str = 'raw'
    embedding_model: str 

    def __hash__(self):
        return f"{self.chunker_config.chunk_type}-{self.semantic_type}-{self.embedding_model}"