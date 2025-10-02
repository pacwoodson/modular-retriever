from typing import List, Union
#from functools import lru_cache
from qdrant_client import models, QdrantClient
from lib.vector_db.qdrant_db import QdrantVectorDB
from lib.vector_db.types import ScoredPoint

class QdrantVectorRepository():
    collection_name: str
    qdrant_db: QdrantVectorDB
    client: QdrantClient

    def __init__(self, collection_name: str, qdrant_db: QdrantVectorDB | None = None):
        self.collection_name = collection_name
        self.qdrant_db = qdrant_db if qdrant_db else QdrantVectorDB()
        self.client = self.qdrant_db.client

    def add_points(self, points: List[models.PointStruct]):
        self.client.upsert(
            collection_name=self.collection_name,
            points=points,
        )

    def update_point_payload(self, id, payload, key = None):
        # TODO overwrite/merge 
        self.client.set_payload(
            collection_name=self.collection_name,
            points=[id],
            payload=payload,
            key=key,
        )

    def update_points_vectors(self, points: List[models.PointVectors]):
        self.client.update_vectors(
            collection_name=self.collection_name,
            points=points,
        )

    def scroll_points(self, filter = None, limit = 10, after_id = None, with_vectors = False, with_payload = True, order_by = None, timeout = None):
        return self.client.scroll(
            collection_name=self.collection_name,
            scroll_filter=filter,
            with_vectors=with_vectors,
            with_payload=with_payload,
            limit=limit,
            offset=after_id,
            order_by=order_by,
            timeout=timeout,
        )
    
    def count_points(self, filter = None, exact = False, timeout = None):
        return self.client.count(
            collection_name=self.collection_name,
            count_filter=filter,
            exact=exact,
            timeout=timeout,
        ).count

    def search_points(self, query = None, limit = 5, prefetch = None, query_filter = None, using = None)->List[ScoredPoint]:
        search_result = self.client.query_points(
            collection_name=self.collection_name,
            query=query,
            using=using,
            prefetch=prefetch,
            query_filter=query_filter,
            with_payload=True,
            limit=limit,
        )

        points = [ScoredPoint.model_validate({
            'id': point.id,
            'score': point.score,
            'payload': point.payload,
        }) for point in search_result.points]

        return points

    #@lru_cache(maxsize=128)
    def get_point_by_id(self, id: Union[str, int], with_vectors = False, with_payload = True) -> models.Record | None:
        result = self.client.retrieve(
            collection_name=self.collection_name,
            ids=[id],
            with_vectors=with_vectors,
            with_payload=with_payload,
        )

        return result[0]
    
    def get_point_by_key(self, key: str, value: str, with_vectors = False, with_payload = True) -> models.Record | None:
        (results, _) = self.client.scroll(
            collection_name=self.collection_name,
            scroll_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key=key,
                        match=models.MatchValue(value=value),
                    )
                ]
            ),
            with_vectors=with_vectors,
            with_payload=with_payload,
            limit=1,
        )

        return results[0] if results else None

    def prepare_collection(self, vectors_config, sparse_vectors_config):
        self.qdrant_db.prepare_collection(self.collection_name, vectors_config, sparse_vectors_config)

    def migrate_collection(self, vectors_config, sparse_vectors_config):
        ## Create a duplicate collection
        copy_collection_name = f"{self.collection_name}_copy"
        self.qdrant_db.prepare_collection(copy_collection_name, vectors_config, sparse_vectors_config)

        ## Copy collection data
        self.qdrant_db.copy_collection(
            old_collection=self.collection_name,
            new_collection=copy_collection_name,
        )

        ## Re-create the original collection
        self.prepare_collection(vectors_config, sparse_vectors_config)

        ## Copy duplicated collection data to the original collection
        self.qdrant_db.copy_collection(
            old_collection=copy_collection_name,
            new_collection=self.collection_name,
        )

        self.qdrant_db.delete_collection(
            collection_name=copy_collection_name,
        )
        
    def get_schema(self):
        return self.qdrant_db.get_schema(self.collection_name)

    def create_index(self, field_name: str, field_schema: models.PayloadSchemaParams):
        self.client.create_payload_index(
            collection_name=self.collection_name,
            field_name=field_name,
            field_schema=field_schema,
        )

    def get_collection_info(self):
        return self.client.get_collection(self.collection_name)


repositories_store = {}
db_store = None

def QdrantVectorRepositoryFactory(collection_name: str, qdrant_db: QdrantVectorDB | None = None):
    global db_store, repositories_store
    
    if qdrant_db is None:
        if db_store is None:
            db_store = QdrantVectorDB()
        qdrant_db = db_store

    if collection_name not in repositories_store:
        repositories_store[collection_name] = QdrantVectorRepository(collection_name, qdrant_db)
    return repositories_store[collection_name]
