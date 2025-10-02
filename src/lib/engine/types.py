
from typing import Dict, List
from pydantic import BaseModel

from lib.extract.ingester import IngesterConfig
from lib.inference.embedding_generator import EmbeddingModelConfig
from lib.retrieve.retriever import SearchStrategy
from lib.transform.types import TransformConfig


class EngineConfig(BaseModel):
    document_type: str
    search_strategies: Dict[str, SearchStrategy]
    transform_configs: Dict[str, TransformConfig]
    embeddings_configs: Dict[str, EmbeddingModelConfig]
    ingester_config: IngesterConfig