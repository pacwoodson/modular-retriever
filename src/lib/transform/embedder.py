from typing import Dict, Literal, Union, Sequence
from qdrant_client import models
from tqdm import tqdm
from lib.extract.types import Document
from lib.inference.embedding_generator import EmbeddingGenerator, EmbeddingGeneratorFactory, EmbeddingModelConfig
from lib.transform.types import TransformConfig
from lib.utils.paginators import chunker

class EmbedderError(Exception):
    def __init__(self, message: str, inputs: list[str], embedding_config: EmbeddingModelConfig):
        self.message = message
        self.inputs = inputs
        self.embedding_config = embedding_config
        super().__init__(self.message)

    def __str__(self):
        return f"EmbedderError: {self.message} for {len(self.inputs)} inputs of max length {max([len(input) for input in self.inputs])} with embedding model {self.embedding_config.model} (engine: {self.embedding_config.engine})"

class Embedder():
    embedding_generator: EmbeddingGenerator
    embeddings_configs: Dict[str, EmbeddingModelConfig]
    batch_size: int = 8 # TODO get from somewhere (chunk number + chunks size)

    def __init__(self, embeddings_configs: Dict[str, EmbeddingModelConfig]):
        self.embeddings_configs = embeddings_configs
        self.embedding_generator = EmbeddingGeneratorFactory()

    def _embed(self, inputs: list[str], embedding_model: str, input_type: Literal['query', 'document'] = 'document') -> Union[list[list[float]], list[models.SparseVector]]:
        embeddings = []
        for chunk in chunker(inputs, self.batch_size):
            embeddings.extend(self.embedding_generator.generate_embeddings(
                input=chunk,
                embedding_config=self.embeddings_configs[embedding_model],
                input_type=input_type,
            ))
        return embeddings
        
    def embed(self, inputs: list[str], embedding_model: str, input_type: Literal['query', 'document'] = 'document') -> Union[list[list[float]], list[models.SparseVector]]:
        try:
            return self._embed(inputs, embedding_model, input_type)
        except EmbedderError as e:
            raise e
        except Exception as e:
            raise EmbedderError(str(e), inputs, self.embeddings_configs[embedding_model]) from e
    
    def load_models(self):
        embeddings_configs_to_load = set(self.embeddings_configs.values())

        embedding_generator = EmbeddingGeneratorFactory()

        for embedding_config in tqdm(embeddings_configs_to_load, desc="Loading embedding models"):
            embedding_generator.load_model(embedding_config)

    @staticmethod
    def get_vector_name(transform_config: TransformConfig) -> str:
        return f"{transform_config.semantic_type}:{transform_config.embedding_model}"

    # def rerank_results(self, query, results, analysis_key, limit=5):
    #     documents = [result.payload['semantic_analysis'][analysis_key] for result in results]
       
    #     reranker_config = self.RERANKERS_CONFIGS[0]
    #     reranked_scores = self.embedding_generator.generate_embeddings(
    #         input=query,
    #         embedding_config=reranker_config,
    #         documents=documents,
    #     )

    #     reranked_results = [results[i] for i in sorted(range(len(reranked_scores)), key=lambda i: reranked_scores[i], reverse=True)]
    #     reranked_results = reranked_results[:limit]

    #     return reranked_results
