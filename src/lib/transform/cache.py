import os
from typing import Any
from elasticsearch import Elasticsearch, NotFoundError
from elasticsearch.helpers import bulk
import time

from lib.extract.types import Document
from lib.transform.types import TransformConfig

from dotenv import load_dotenv
load_dotenv()

class TransformerCache:
    def __init__(self, document_type: str):
        self.es = Elasticsearch(os.getenv("ELASTICSEARCH_URL", "http://localhost:9200")) 
        self.TRANSFORM_STATE_INDEX_NAME = f"transform_state_{document_type}"
        self.TRANSFORM_CACHE_INDEX_NAME = f"transform_cache_{document_type}"
        self.TRANSFORM_KEY = "transforms_processed"
        self.TRANSFORM_ERROR_KEY = "transforms_error"
        self.TRANSFORM_ERROR_MESSAGE_KEY = "transforms_error_message"
        self.CACHE_KEY = "transforms_cache"
        self.BATCH_SIZE = 100 
        self.PAGE_SIZE = 5 

    def delete_indexes(self):
        if self.es.indices.exists(index=self.TRANSFORM_STATE_INDEX_NAME):
            self.es.indices.delete(index=self.TRANSFORM_STATE_INDEX_NAME)
            print(f"Deleted index '{self.TRANSFORM_STATE_INDEX_NAME}'")

        if self.es.indices.exists(index=self.TRANSFORM_CACHE_INDEX_NAME):
            self.es.indices.delete(index=self.TRANSFORM_CACHE_INDEX_NAME)
            print(f"Deleted index '{self.TRANSFORM_CACHE_INDEX_NAME}'")

    def create_indexes_and_mapping(self):
        """Creates the Elasticsearch index with a specific mapping for tags."""
        if not self.es.indices.exists(index=self.TRANSFORM_STATE_INDEX_NAME):
            mapping_state = {
                "mappings": {
                    "properties": {
                        "document_id": {"type": "keyword"},
                        self.TRANSFORM_KEY: {"type": "keyword"},
                        self.TRANSFORM_ERROR_KEY: {"type": "keyword"},
                        self.TRANSFORM_ERROR_MESSAGE_KEY: {"type": "object", "dynamic": False},
                    }
                }
            }
            self.es.indices.create(index=self.TRANSFORM_STATE_INDEX_NAME, body=mapping_state)
            print(f"Created index '{self.TRANSFORM_STATE_INDEX_NAME}' with mapping.")
            
        if not self.es.indices.exists(index=self.TRANSFORM_CACHE_INDEX_NAME):
            mapping_cache = {
                "mappings": {
                    "properties": {
                        "document_id": {"type": "keyword"},
                        self.CACHE_KEY: {"type": "object", "enabled": False}
                    }
                }
            }
            self.es.indices.create(index=self.TRANSFORM_CACHE_INDEX_NAME, body=mapping_cache)
            print(f"Created index '{self.TRANSFORM_CACHE_INDEX_NAME}' with mapping.")

    def reset_indexed_documents(self):
        self.es.delete_by_query(index=self.TRANSFORM_STATE_INDEX_NAME, body={"query": {"match_all": {}}})

    def index_documents(self, documents: list[Document]):
        indexes = [
        {
            "_index": self.TRANSFORM_STATE_INDEX_NAME,
            "_id": document.id,
            "_op_type": "create",
            "_source": {
                "document_id": document.id,
                self.TRANSFORM_KEY: [],
                self.TRANSFORM_ERROR_KEY: [],
                self.TRANSFORM_ERROR_MESSAGE_KEY: {},
            }
        }
            for document in documents
        ]

        success, failed = bulk(self.es, indexes, chunk_size=self.BATCH_SIZE, raise_on_error=False)
        
        if failed and isinstance(failed, list):
            actual_errors = [error for error in failed if 'document already exists' not in str(error)]
            if actual_errors:
                raise Exception(f"Indexed {success} documents, {len(actual_errors)} failed with errors.")

    def refresh_index(self):
        self.es.indices.refresh(index=self.TRANSFORM_STATE_INDEX_NAME)
        time.sleep(1)

    def set_transform_cache(self, document: Document, key: str, value: Any):
        try:
            existing_doc = self.es.get(index=self.TRANSFORM_CACHE_INDEX_NAME, id=document.id)
            existing_source = existing_doc['_source']
            
            cache = existing_source.get(self.CACHE_KEY, {})
            if value is None:
                del cache[key]
            else:
                cache[key] = value
            
            self.es.update(
                index=self.TRANSFORM_CACHE_INDEX_NAME,
                id=document.id,
                body={
                    "doc": {
                        self.CACHE_KEY: cache
                    }
                }
            )
            
        except NotFoundError:
            new_doc = {
                "document_id": document.id,
                self.CACHE_KEY: {
                    key: value
                }
            }
            self.es.index(
                index=self.TRANSFORM_CACHE_INDEX_NAME,
                id=document.id,
                body=new_doc
            )
        except Exception as e:
            raise e

    def get_transform_cache(self, document: Document, key: str) -> Any | None:
        try:
            res = self.es.get(index=self.TRANSFORM_CACHE_INDEX_NAME, id=document.id)
            if key not in res['_source'][self.CACHE_KEY]:
                return None
            return res['_source'][self.CACHE_KEY][key]
      
        except NotFoundError:
            return None
        except Exception as e:
            raise e
        
    def _search_documents(self, query_body, page_size, index_name, search_after=None):
        """
        Performs a search query with pagination using search_after.
        Returns a tuple: (list of hits, search_after_key for next page)
        """
        body = {
            "size": page_size,
            "query": query_body,
            "sort": [{"document_id": "asc"}] # Must sort consistently for search_after
        }
        if search_after:
            body["search_after"] = search_after

        response = self.es.search(index=index_name, body=body)
        
        hits = response['hits']['hits']
        
        cursor = hits[-1]['sort'] if hits else None
        
        return hits, cursor

    def _unprocessed_documents_query(self, transform_config: TransformConfig) -> dict:
        return {
            "bool": {
                "must_not": [
                    {"term": {self.TRANSFORM_KEY: transform_config.__hash__()}},
                    {"term": {self.TRANSFORM_ERROR_KEY: transform_config.__hash__()}}
                ]
            }
        }
    
    def count_unprocessed_documents_ids(self, transform_config: TransformConfig) -> int:
        body = {
            "query": self._unprocessed_documents_query(transform_config)
        }
        res = self.es.count(index=self.TRANSFORM_STATE_INDEX_NAME, body=body)
        return res['count']
    
    def get_unprocessed_documents_ids(self, transform_config: TransformConfig, limit: int = 10, search_after=None) -> tuple[list[str], Any | None]:
        query_body = self._unprocessed_documents_query(transform_config)
        docs, cursor = self._search_documents(query_body, limit, self.TRANSFORM_STATE_INDEX_NAME, search_after)
        return [doc['_id'] for doc in docs], cursor
    
    def get_errored_documents(self, limit: int = 10, search_after = None) -> tuple[list[str], Any | None]:
        query_body = {
            "exists": {
                "field": self.TRANSFORM_ERROR_KEY,
            }
        }
        docs, cursor = self._search_documents(query_body, limit, self.TRANSFORM_STATE_INDEX_NAME, search_after)
        return [doc['_source'] for doc in docs], cursor
    
    def set_transformation_processed(self, document: Document, transform_config: TransformConfig):
        transform_name = transform_config.__hash__()
        
        try: 
            script_source = f"""
                if (ctx._source.containsKey('{self.TRANSFORM_KEY}')) {{
                    if (!ctx._source.{self.TRANSFORM_KEY}.contains(params.transform_name)) {{
                       ctx._source.{self.TRANSFORM_KEY}.add(params.transform_name);
                    }}
                }} else {{
                   ctx._source.{self.TRANSFORM_KEY} = [params.transform_name];
                }}
            """
            
            self.es.update(
                index=self.TRANSFORM_STATE_INDEX_NAME,
                id=document.id,
                script={
                    "source": script_source,
                    "lang": "painless",
                    "params": {
                        "transform_name": transform_name
                    }
                }
            )

        # except NotFoundError:
        #     self.index_documents([document])
        #     self.set_transformation_processed(document, transform_config)
        except Exception as e:
            raise e
        
    def set_transformation_error(self, document: Document, transform_config: TransformConfig, error: str):
        transform_name = transform_config.__hash__()
        
        try: 
            script_source = f"""
                if (ctx._source.containsKey('{self.TRANSFORM_ERROR_KEY}')) {{
                    if (!ctx._source.{self.TRANSFORM_ERROR_KEY}.contains(params.transform_name)) {{
                       ctx._source.{self.TRANSFORM_ERROR_KEY}.add(params.transform_name);
                    }}
                }} else {{
                   ctx._source.{self.TRANSFORM_ERROR_KEY} = [params.transform_name];
                }}

                if (!ctx._source.containsKey('{self.TRANSFORM_ERROR_MESSAGE_KEY}')) {{
                    ctx._source.{self.TRANSFORM_ERROR_MESSAGE_KEY} = new HashMap();
                }}
                ctx._source.{self.TRANSFORM_ERROR_MESSAGE_KEY}[params.transform_name] = params.error;
            """
            
            self.es.update(
                index=self.TRANSFORM_STATE_INDEX_NAME,
                id=document.id,
                script={
                    "source": script_source,
                    "lang": "painless",
                    "params": {
                        "transform_name": transform_name,
                        "error": error,
                    }
                }
            )

        except Exception as e:
            raise e

        
    def get_document_state(self, document: Document) -> dict[str, Any] | None:
        try: 
            res = self.es.get(
                index=self.TRANSFORM_STATE_INDEX_NAME,
                id=document.id,
            )
            return res['_source']
        except NotFoundError:
            return None
        except Exception as e:
            raise e
    
    def reset_transformation_errors(self):
        try:
            script_source = f"""
                ctx._source.{self.TRANSFORM_ERROR_KEY} = [];
                ctx._source.{self.TRANSFORM_ERROR_MESSAGE_KEY} = [:];
            """
            
            self.es.update_by_query(
                index=self.TRANSFORM_STATE_INDEX_NAME,
                body={
                    "query": {
                        "match_all": {}  # Match all documents
                    },
                    "script": {
                        "source": script_source,
                        "lang": "painless"
                    }
                }
            )
            
            self.refresh_index()
            print(f"Reset transformation errors for {self.count_transforms_documents()} documents")
            
        except Exception as e:
            raise e

    def count_transforms_documents(self) -> int:
        res = self.es.count(index=self.TRANSFORM_STATE_INDEX_NAME)
        return res['count']
    
    def get_index_stats(self) -> dict[str, int]:
        """
        Returns statistics about the Elasticsearch index:
        - total_documents: number of documents in the index
        - total_transforms: sum of TRANSFORM_KEY lengths for all documents
        """
        # Get total document count
        count_res = self.es.count(index=self.TRANSFORM_STATE_INDEX_NAME)
        total_documents = count_res['count']
        
        body = {
            "size": 0,  # Don't return documents, only aggregations
            "aggs": {
                "total_processed": {
                    "sum": {
                        "script": {
                            "source": f"if (doc.containsKey('{self.TRANSFORM_KEY}')) {{ return doc['{self.TRANSFORM_KEY}'].size(); }} else {{ return 0; }}"
                        }
                    }
                },
                "total_error": {
                    "sum": {
                        "script": {
                            "source": f"if (doc.containsKey('{self.TRANSFORM_ERROR_KEY}')) {{ return doc['{self.TRANSFORM_ERROR_KEY}'].size(); }} else {{ return 0; }}"
                        }
                    }
                }
            }
        }
        
        try:
            agg_res = self.es.search(index=self.TRANSFORM_STATE_INDEX_NAME, body=body)
            total_processed = int(agg_res['aggregations']['total_processed']['value'])
            total_error = int(agg_res['aggregations']['total_error']['value'])
        except Exception as e:
            raise e
        
        return {
            "total_documents": total_documents,
            "total_transforms": total_processed + total_error,
            "total_processed": total_processed,
            "total_error": total_error
        }