import json
from typing import Any, Callable, Literal

from dotenv import load_dotenv
load_dotenv()

from anthropic import BaseModel
from fastembed import (
    SparseTextEmbedding,
    TextEmbedding,
    LateInteractionTextEmbedding,
)
from fastembed.rerank.cross_encoder import TextCrossEncoder
from openai import NOT_GIVEN, OpenAI
from transformers.pipelines import pipeline
from qdrant_client import models
from sentence_transformers import SentenceTransformer

#os.environ["TOKENIZERS_PARALLELISM"] = "false"

class EmbeddingModelConfig(BaseModel):
    type: Literal['dense', 'sparse', 'late-interaction', 'cross-encoder']
    model: str
    engine: Literal['fastembed', 'transformers', 'sentence-transformers', 'openai-api', 'custom']  = 'fastembed'
    get_custom_generator: Callable[[], Callable[[str], list[float]]] | None = None
    vector_size: int
    args: dict[str, Any] = {}

    hash: int | None = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def __hash__(self):
        if self.hash is None:
            self.hash = hash(f"{self.type}-{self.model}-{self.engine}-{json.dumps(self.args)}")
        return self.hash
    
    def __eq__(self, other):
        if not isinstance(other, EmbeddingModelConfig):
            return False
        return self.__hash__() == other.__hash__()

class EmbeddingGenerator():
    def __init__(self):
        self.cached_models = {}

    def load_model(self, embedding_config: EmbeddingModelConfig):
        self.generate_embeddings(['a'], embedding_config)
    
    def generate_fastembed(
            self, 
            input: list[str],
            embedding_config: EmbeddingModelConfig, 
            input_type: Literal['query', 'document'] = 'document', 
            rerank_documents: None | list[str] = None
        ) -> list[list[float]] | list[models.SparseVector]:

        hash = embedding_config.__hash__()

        if hash not in self.cached_models:
            if embedding_config.type == 'late-interaction':
                self.cached_models[hash] = LateInteractionTextEmbedding(embedding_config.model)
            
            elif embedding_config.type == 'cross-encoder':
                self.cached_models[hash] = TextCrossEncoder(embedding_config.model)
            
            elif embedding_config.type == 'sparse':
                self.cached_models[hash] = SparseTextEmbedding(embedding_config.model)
            
            elif embedding_config.type == 'dense':
                self.cached_models[hash] = TextEmbedding(embedding_config.model)
            
            else:
                raise Exception(f"Unknown embedding model type: {embedding_config.type}")
        
        fastembed = self.cached_models[hash]

        if embedding_config.type == 'cross-encoder':
            return list(fastembed.rerank(input, rerank_documents))
        
        elif embedding_config.type == 'late-interaction' and input_type == 'query':
            return list(fastembed.query_embed(input))
        
        elif embedding_config.type == 'sparse':
            res = list(fastembed.embed(input))
            res = [
                models.SparseVector(
                    indices=embedding.indices,
                    values=embedding.values
                )
                for embedding in res
            ]
            return res
        
        elif embedding_config.type == 'dense':
            return list(fastembed.embed(input))
        
        else:
            raise Exception(f"Unknown embedding model type: {embedding_config.type}")

    def generate_transformers(
            self,
            input: list[str],
            embedding_config: EmbeddingModelConfig,
            input_type: Literal['query', 'document'] = 'document',
            rerank_documents: None | list[str] = None
        ) -> list[list[float]]:

        if hash not in self.cached_models:
            #device = torch.device("cuda" if torch.cuda.is_available() else "mps" if torch.mps.is_available() else "cpu")
            #tokenizer = AutoTokenizer.from_pretrained(embedding_config.model)
            #model = AutoModel.from_pretrained(embedding_config.model).to(device)
            
            pipe = pipeline(embedding_config.args['pipeline'], model=embedding_config.model)
            self.cached_models[hash] = pipe

        encoder = self.cached_models[hash]
        return list(encoder(input))
    
    def generate_sentence_transformers(
            self,
            input: list[str],
            embedding_config: EmbeddingModelConfig,
            input_type: Literal['query', 'document'] = 'document',
            rerank_documents: None | list[str] = None
        ) -> list[list[float]]:

        if hash not in self.cached_models:
            model = SentenceTransformer(embedding_config.model, trust_remote_code=True)
            self.cached_models[hash] = model.encode

        encoder = self.cached_models[hash]
        return list(encoder(input))
    
    def generate_embeddings_generic(
            self,
            input: list[str],
            embedding_config: EmbeddingModelConfig,
            input_type: Literal['query', 'document'] = 'document',
            rerank_documents: None | list[str] = None
        ) -> list[list[float]]:
        hash = embedding_config.__hash__()

        if hash not in self.cached_models:
            if embedding_config.get_custom_generator is None:
                raise Exception("Custom generator not found")
            self.cached_models[hash] = embedding_config.get_custom_generator()

        generator = self.cached_models[hash]
        return list(generator(input, embedding_config))
        
    def generate_embeddings_openai_api(
            self,
            input: list[str],
            embedding_config: EmbeddingModelConfig,
            input_type: Literal['query', 'document'] = 'document',
            rerank_documents: None | list[str] = None
        ) -> list[list[float]]:

        hash = embedding_config.__hash__()

        if hash not in self.cached_models:      
            self.cached_models[hash] = OpenAI(
                base_url=embedding_config.args['base_url'],
                api_key=embedding_config.args['api_key'],
            )

        openai: OpenAI = self.cached_models[hash]
        
        if rerank_documents is not None:
            raise Exception("OpenAI API does not support reranking")
        
        res = openai.embeddings.create(
            input=input,
            model=embedding_config.model,
            dimensions=embedding_config.vector_size or NOT_GIVEN,
            encoding_format='float',
            user='modular-retriever'
        )
        return [row.embedding for row in res.data]
        
    def generate_embeddings(
            self,
            input: list[str],
            embedding_config: EmbeddingModelConfig,
            input_type: Literal['query', 'document'] = 'document',
            rerank_documents: None | list[str] = None
        ) -> list[list[float]] | list[models.SparseVector]:

        if embedding_config.engine == 'fastembed':
            return self.generate_fastembed(input, embedding_config, input_type, rerank_documents)
       
        elif embedding_config.engine == 'transformers':
            return self.generate_transformers(input, embedding_config, input_type, rerank_documents)
        
        elif embedding_config.engine == 'sentence-transformers':
            return self.generate_sentence_transformers(input, embedding_config, input_type, rerank_documents)
      
        elif embedding_config.engine == 'custom':
            return self.generate_embeddings_generic(input, embedding_config, input_type, rerank_documents)
      
        elif embedding_config.engine == 'openai-api':
            return self.generate_embeddings_openai_api(input, embedding_config, input_type, rerank_documents)
      
        else:
            raise Exception(f"Unknown embedding engine: {embedding_config.engine}")

    def get_vector_size(self, embedding_config: EmbeddingModelConfig) -> int:
        if embedding_config.type == 'sparse':
            raise Exception("Sparse embeddings do not have a vector size")
        
        return embedding_config.vector_size

embedding_generator = EmbeddingGenerator()
def EmbeddingGeneratorFactory():
    return embedding_generator