import time
from typing import Any, Callable, Dict, List

from pydantic import BaseModel

from lib.extract.types import Document
from lib.extract.source import Source
from lib.utils.paginators import process_paginated
from lib.transform.transformer import TransformConfig, Transformer

class IngesterConfig(BaseModel):
    batch_size: int = 1
    parallel_size: int = 1
    transform_configs: Dict[str, TransformConfig] | None = None
    stop_on_error: bool = False

class Ingester():
    document_type: str
    transformer: Transformer
    config: IngesterConfig
    source: Source

    def __init__(self, document_type: str, ingester_config: IngesterConfig, transformer: Transformer, source: Source):
        self.document_type = document_type
        self.transformer = transformer
        self.config = ingester_config
        self.source = source

    def _get_fetch_unprocessed(self, transform_config: TransformConfig):
        def fetch_unprocessed_documents(limit: int, cursor: Any) -> tuple[list[Document], Any]:
            unprocessed_documents_ids, _ = self.transformer.cache.get_unprocessed_documents_ids(transform_config, limit, cursor)
            documents = self.source.fetch_by_ids(unprocessed_documents_ids)
            return documents, None
        return fetch_unprocessed_documents

    def _get_count_unprocessed(self, transform_config: TransformConfig):
        def count_unprocessed_documents() -> int:
            return self.transformer.cache.count_unprocessed_documents_ids(transform_config)
        return count_unprocessed_documents

    def index_documents(self):
        """
        Indexes all documents from the source into the transform state index.
        That allows to list all the documents that need to be transformed, and know which ones have been transformed or not.
        """
        self.transformer.cache.reset_indexed_documents()

        process_paginated(
            self.transformer.cache.index_documents,
            self.source.fetch_many, 
            batch_size=self.config.batch_size, 
            parallel_size=self.config.parallel_size, 
            count_fn=self.source.count, 
            desc=f"Inserting {self.document_type} transform cache documents", 
            stop_on_error=True,
            process_batch=True,
        )

    def ingest_source(self):
        """
        Ingests all documents from the source into the vector DB.
        Only ingests documents that have not been transformed yet.
        """
        # Prepare connections
        self.transformer.embedder.load_models()
        self.transformer.vector_repository.get_collection_info()

        # Count documents
        count_source = self.source.count()
        count_cache = self.transformer.cache.count_transforms_documents()
        
        if count_source != count_cache:
            self.index_documents()
            self.transformer.cache.refresh_index()

        configs = self.config.transform_configs or self.transformer.transform_configs
        configs = configs.values()

        for transform_config in configs:
            fetch_fn = self._get_fetch_unprocessed(transform_config)
            count_fn = self._get_count_unprocessed(transform_config)
            
            # TODO when not stopping on error, will infinite loop 
            process_paginated(
                lambda document: self.transformer.transform(document, transform_config),
                fetch_fn, 
                batch_size=self.config.batch_size, 
                parallel_size=self.config.parallel_size, 
                count_fn=count_fn, 
                desc=f"Ingesting {self.document_type} documents with {transform_config.__hash__()}", 
                stop_on_error=self.config.stop_on_error
            )

    def ingest_document(self, document: Document):
        configs = self.config.transform_configs or self.transformer.transform_configs
        configs = configs.values()

        for transform_config in configs:
            self.transformer.transform(document, transform_config)