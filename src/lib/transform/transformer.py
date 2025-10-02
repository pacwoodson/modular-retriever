import json
from typing import Dict, List, cast
from qdrant_client import models
import uuid

from lib.extract.types import Document
from lib.transform.cache import TransformerCache
from lib.transform.chunker import ChunkerBase, DocumentChunk
from lib.transform.embedder import Embedder
from lib.transform.semantic import SemanticBase
from lib.transform.types import TransformConfig
from lib.vector_db.qdrant_repository import QdrantVectorRepository
from lib.vector_db.types import PointPayload

class Transformer:
    transform_configs: Dict[str, TransformConfig]
    embedder: Embedder
    chunker: ChunkerBase
    semantic: SemanticBase
    vector_repository: QdrantVectorRepository
    cache: TransformerCache

    def __init__(
        self,
        document_type: str,
        transform_configs: Dict[str, TransformConfig],
        embedder: Embedder,
        chunker: ChunkerBase,
        semantic: SemanticBase,
        vector_repository: QdrantVectorRepository,
    ):
        self.transform_configs = transform_configs
        self.embedder = embedder
        self.chunker = chunker
        self.semantic = semantic
        self.vector_repository = vector_repository
        self.cache = TransformerCache(document_type)

    def get_chunks(self, document: Document, transform_config: TransformConfig) -> List[DocumentChunk]:
        chunks_cache_key = f"chunks:{transform_config.chunker_config.chunk_type}"
        chunks = self.cache.get_transform_cache(document, chunks_cache_key)
        if chunks:
            chunks = [DocumentChunk.model_validate(chunk) for chunk in chunks]
        else:
            chunks = self.chunker.chunk(document, transform_config.chunker_config)
            self.cache.set_transform_cache(document, chunks_cache_key, [chunk.model_dump() for chunk in chunks])
        
        return chunks
    
    def get_derived_chunks(self, document: Document, transform_config: TransformConfig, chunks: List[DocumentChunk]) -> List[str]:
        derived_chunks_cache_key = f"derived_chunks:{transform_config.chunker_config.chunk_type}:{transform_config.semantic_type}"
        derived_chunks: List[str] = cast(List[str], self.cache.get_transform_cache(document, derived_chunks_cache_key))
        if not derived_chunks:
            derived_chunks = [self.semantic.derive(chunk.content, transform_config.semantic_type) for chunk in chunks]
            self.cache.set_transform_cache(document, derived_chunks_cache_key, derived_chunks)

        return derived_chunks

    def add_point(self, document: Document, transform_config: TransformConfig, chunk: DocumentChunk, embedding: list[float] | models.SparseVector):
        payload = PointPayload(
            document_id=document.id,
            chunk_type=transform_config.chunker_config.chunk_type,
            chunk_hash=chunk.content_hash,
            chunk_selector=chunk.chunk_selector,
            # Can disable those to save memory in vector db
            chunk_content=chunk.content, 
        ).model_dump()

        vector_id = self.embedder.get_vector_name(transform_config)
        vectors: models.VectorStruct = {
            vector_id: embedding,
        }

        # TODO: batch add points, but can't because we don't know if the point already exists. 
        # Upserting would delete the others existing vectors in the point
        # One solution would be to create all the points beforehand and expect they exists here, but we can't create points before chunking
        # solution : get points ids and compare ?

        # Try first to batch upload, if it fails, do that
        # no because we don't know the id 
        existing_point = self.vector_repository.get_point_by_key("chunk_hash", chunk.content_hash)
        if existing_point:
            point_vectors = models.PointVectors(
                id=existing_point.id,
                vector=vectors,
            )
            self.vector_repository.update_points_vectors([point_vectors])
        else:
            point = models.PointStruct(
                id=str(uuid.uuid4()),
                payload=payload,
                vector=vectors,
            )
            self.vector_repository.add_points([point])

    def transform(self, document: Document, transform_config: TransformConfig):
        try:
            chunks = self.get_chunks(document, transform_config)
        
            derived_chunks = self.get_derived_chunks(document, transform_config, chunks)

            embeddings = self.embedder.embed(derived_chunks, transform_config.embedding_model)
            
            for chunk, embedding in zip(chunks, embeddings):
                self.add_point(document, transform_config, chunk, embedding)
            
            self.cache.set_transformation_processed(document, transform_config)
        
        except Exception as e:
            self.cache.set_transformation_error(document, transform_config, str(e))
            raise e
