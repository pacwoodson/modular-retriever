
from lib.inference.embedding_generator import EmbeddingGenerator, EmbeddingModelConfig
from lib.utils.paginators import chunker


embedding_config_llama_silicon=EmbeddingModelConfig(
    type='dense',
    model='jinaai/jina-embeddings-v2-base-code',
    engine='openai-api',
    vector_size=768,
    args={
        'provider': 'llama.cpp',
    },
)

generator = EmbeddingGenerator()

exit()