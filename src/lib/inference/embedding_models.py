import os
from typing import Dict

from dotenv import load_dotenv
load_dotenv()

from lib.inference.embedding_generator import EmbeddingModelConfig

embeddings_models_local: Dict[str, EmbeddingModelConfig] = {
    'jina-code-fe': EmbeddingModelConfig(
        type='dense',
        model='jinaai/jina-embeddings-v2-base-code',
        engine='fastembed',
        vector_size=768,
    ),
    'jina-code-st': EmbeddingModelConfig(
        type='dense',
        model='jinaai/jina-embeddings-v2-base-code',
        engine='sentence-transformers',
        vector_size=1024,
    ),
    'qwen3-0.6B-st': EmbeddingModelConfig(
        type='dense',
        model='Qwen/Qwen3-Embedding-0.6B',
        engine='sentence-transformers',
        vector_size=1024,
    ),
}

remote_server_args = {
    'base_url': os.getenv('EMBEDDINGS_SERVER_BASE_URL'),
    'api_key': os.getenv('EMBEDDINGS_SERVER_API_KEY'), 
}

embeddings_models_remote: Dict[str, EmbeddingModelConfig] = {
    'jina-code': EmbeddingModelConfig(
        type='dense',
        model='jina-code-st',
        engine='openai-api',
        vector_size=1024,
        args=remote_server_args,
    ),
    'qwen3': EmbeddingModelConfig(
        type='dense',
        model='qwen3-0.6B-st',
        engine='openai-api',
        vector_size=1024,
        args=remote_server_args,
    ),
}

# https://novita.ai/models qwen3 embedding
