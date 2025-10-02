import math
import time
from typing import Any, Dict, List, Literal, Union
from qdrant_client import models
from pydantic import BaseModel
from lib.extract.types import Document
from lib.extract.source import Source
from lib.vector_db.types import PointPayload, ScoredPoint
from lib.transform.transformer import TransformConfig, Transformer
from lib.vector_db.qdrant_repository import QdrantVectorRepository

class SearchStrategy(BaseModel):
    transforms_configs_names: List[str]
    rerank: bool = False
    extract_semantics: bool = False
    extract_filter: bool = False
    queries_order: Literal['sequential', 'parallel'] = 'parallel'

class SearchConfig(BaseModel):
    limit: int = 5
    strategy: SearchStrategy

class SearchIntent(BaseModel):
    query: str
    query_semantics: Union[Dict[str, Any], None] = None
    filter: Union[Dict[str, Any], None] = None

class SearchResult(BaseModel):
    document: Document
    points: List[ScoredPoint]
    max_score: float
    
class SearchOutcome(BaseModel):
    results: List[SearchResult]
    intent: SearchIntent
    duration: float
    
class Retriever():
    search_strategies: Dict[str, SearchStrategy]
    vector_repository: QdrantVectorRepository
    transformer: Transformer
    source: Source

    def __init__(self, 
                 search_strategies: Dict[str, SearchStrategy],
                 vector_repository: QdrantVectorRepository,
                 transformer: Transformer,
                 source: Source
                ):
        self.search_strategies = search_strategies
        self.vector_repository = vector_repository
        self.transformer = transformer
        self.source = source

    def search(self, query: str, config: SearchConfig | None = None) -> SearchOutcome:
        start_time = time.time()

        if config is None:
            config = SearchConfig(
                limit=5,
                strategy=list(self.search_strategies.items())[0][1]
            )
            
        query_semantics = {}
        if config.strategy.extract_semantics:
            for transform_config_name in config.strategy.transforms_configs_names:
                transform_config = self.transformer.transform_configs[transform_config_name]
                if transform_config.semantic_type not in query_semantics:
                    query_semantics[transform_config.semantic_type] = self.transformer.semantic.derive(query, transform_config.semantic_type)
       

        query_vectors = []
        for transform_config_name in config.strategy.transforms_configs_names:
            transform_config = self.transformer.transform_configs[transform_config_name]
            if config.strategy.extract_semantics:
                query = query_semantics[transform_config.semantic_type]
            vector_name = self.transformer.embedder.get_vector_name(transform_config)
            query_embedding = self.transformer.embedder.embed([query], transform_config.embedding_model, input_type='query')[0]
            query_vectors.append((query_embedding, vector_name))

        prefetch = None
        if config.strategy.queries_order == 'parallel':
            prefetch = [
                models.Prefetch(
                    query=query_embedding,
                    limit=config.limit * 4,
                    using=vector_name,
                )
                for query_embedding, vector_name in query_vectors
            ]
        elif config.strategy.queries_order == 'sequential':
            for query_embedding, vector_name in query_vectors:
                prefetch = models.Prefetch(
                    prefetch=prefetch,
                    query=query_embedding,
                    limit=config.limit * 4,
                    using=vector_name,
                )
        else:
            raise ValueError(f"Invalid queries order: {config.strategy.queries_order}")

        point_results = self.vector_repository.search_points(
            prefetch=prefetch,
            query=models.FusionQuery(fusion=models.Fusion.RRF),
            #query_filter=filter_qdrant,
            limit=config.limit,
        )

        # TODO: rerank
        # if config.strategy.rerank:
        #     results = self.transformer.embedder.rerank_results(query, results, 'keywords', config.limit)

        results: List[SearchResult] = []

        documents_ids = list(set([point.payload.document_id for point in point_results]))
        documents = self.source.fetch_by_ids(documents_ids)
        documents_by_id = {document.id: document for document in documents}

        # Group results per document
        for point in point_results:
            existing_result = next((result for result in results if result.document.id == point.payload.document_id), None)
            if existing_result is None:
                results.append(
                    SearchResult(
                        document=documents_by_id[point.payload.document_id],
                        points=[point],
                        max_score=point.score,
                ))
            else:
                existing_result.points.append(point)
                existing_result.max_score = max(existing_result.max_score, point.score)

        # Sort results by max_score
        results.sort(key=lambda x: x.max_score, reverse=True)

        intent = SearchIntent(
            query=query,
            query_semantics=query_semantics,
        )
        duration = math.floor((time.time() - start_time)*1000)/1000

        return SearchOutcome(results=results, intent=intent, duration=duration)
