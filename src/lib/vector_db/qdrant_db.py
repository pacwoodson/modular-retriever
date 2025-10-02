from qdrant_client import models, QdrantClient
from tqdm import tqdm
import os
from dotenv import load_dotenv
load_dotenv()

class QdrantVectorDB():
    client: QdrantClient

    def __init__(self):
        self.client = QdrantClient(url=os.getenv("QDRANT_URL"))


    def delete_collection(self, collection_name: str): 
        self.client.delete_collection(
            collection_name=collection_name,
        )

    def prepare_basic(self, collection_name, dim = 768): 
        print(f"Recreating qdrant collection [{collection_name}] with default parameters(wiping points)")
        self.client.recreate_collection(
            collection_name=collection_name,
            vectors_config=models.VectorParams(
                size=dim, 
                distance=models.Distance.COSINE,
            ),
        )

    def prepare_collection(self, collection_name, vectors_config, sparse_vectors_config = None): 
        print(f"Recreating qdrant collection [{collection_name}] (wiping points)")
        self.client.recreate_collection(
            collection_name=collection_name,
            vectors_config=vectors_config,
            sparse_vectors_config=sparse_vectors_config
        )

    # TODO create indexes
    def get_schema(self, collection_name):
        collection_info = self.client.get_collection(collection_name=collection_name)
        indexes = collection_info.payload_schema
        return indexes

    def get_schema_formatted(self, collection_name):
        schema = self.get_schema(collection_name)
        formatted_indexes = "\n".join([
            f"- {index_name} - {index.data_type.name}"
            for index_name, index in schema.items()
        ])
        return formatted_indexes

    def create_filter(self, fields):
        musts = [
            models.FieldCondition(
                key=field,
                match=models.MatchAny(any=[str(value) for value in fields[field]])
            )
            for field in fields if fields[field] is not None    
        ]
        return models.Filter(
            must=musts
        )


    def copy_collection(
        self,
        old_collection, 
        new_collection, 
        kept_vectors = None,
    ):
        total_points = self.client.count(
            collection_name=old_collection,
            exact=True,
        ).count

        next_page_offset = "first"

        with tqdm(total=total_points, desc=f"Copying collection [{old_collection}] to [{new_collection}]") as pbar:
            while next_page_offset:
                if next_page_offset == "first":
                    offset = None
                else:
                    offset = next_page_offset

                records = self.client.scroll(
                    collection_name=old_collection,
                    limit=100,
                    with_payload=True,
                    with_vectors=True,
                    offset=offset
                )
                if len(records[0]) == 0:
                    break

                next_page_offset = records[1]

                points = []
                for record in records[0]:
                    vector = {}

                    if kept_vectors is not None:
                        for vector_name in kept_vectors:
                            vector[vector_name] = record.vector[vector_name]
                    else:
                        # TODO: do not copy unused vectors
                        vector = record.vector

                    point = {
                        "id": record.id,
                        "payload": record.payload,
                        "vector": vector
                    }

                    embedding_point = models.PointStruct(**point)
                    points.append(embedding_point)

                self.client.upsert(
                    collection_name=new_collection,
                    points=points
                )

                pbar.update(len(points))
