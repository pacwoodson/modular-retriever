from qdrant_client import models

from lib.extract.ingester import Ingester

class TransformPreparer():
    ingester: Ingester

    def __init__(self, ingester: Ingester):
        self.ingester = ingester

    def get_vector_db_config(self):
        vectors_config = {}
        sparse_vectors_config = {}

        for transform_config in self.ingester.transformer.transform_configs.values():
            vector_name = self.ingester.transformer.embedder.get_vector_name(transform_config)
            embedding_config = self.ingester.transformer.embedder.embeddings_configs[transform_config.embedding_model]

            if(embedding_config.type == 'dense'):
                size = self.ingester.transformer.embedder.embedding_generator.get_vector_size(embedding_config)
                vectors_config[vector_name] = models.VectorParams(
                    size=size, 
                    distance=models.Distance.COSINE
                )
                
            if(embedding_config.type == 'sparse'):
                sparse_vectors_config[vector_name] = models.SparseVectorParams()

            if(embedding_config.type == 'late-interaction'):
                size = self.ingester.transformer.embedder.embedding_generator.get_vector_size(embedding_config)
                vectors_config[vector_name] = models.VectorParams(
                    size=size, 
                    distance=models.Distance.COSINE,
                    multivector_config=models.MultiVectorConfig(
                        comparator=models.MultiVectorComparator.MAX_SIM
                    ),
                )

        return vectors_config, sparse_vectors_config

    def prepare_vector_db(self, migrate = False, wipe = False):
        vectors_config, sparse_vectors_config = self.get_vector_db_config()

        if migrate:
            self.ingester.transformer.vector_repository.migrate_collection(vectors_config, sparse_vectors_config)
        elif wipe:
            self.ingester.transformer.vector_repository.prepare_collection(vectors_config, sparse_vectors_config)
        else:
            raise Exception("Invalid prepare mode")

        self.ingester.transformer.vector_repository.create_index("document_id", models.KeywordIndexParams(
            type=models.KeywordIndexType.KEYWORD,
            on_disk=True,
        ))
        self.ingester.transformer.vector_repository.create_index("chunk_hash", models.KeywordIndexParams(
            type=models.KeywordIndexType.KEYWORD,
            on_disk=True,
        ))

    def prepare_cache(self, wipe = False):
        if wipe:
            self.ingester.transformer.cache.delete_indexes()

        self.ingester.transformer.cache.create_indexes_and_mapping()
        self.ingester.index_documents()
        self.ingester.transformer.cache.refresh_index()

    def reset_errors(self):
        self.ingester.transformer.cache.reset_transformation_errors()
        
    def connect_vector_db(self):
        self.ingester.transformer.vector_repository.get_collection_info()
