from typing import Dict

from lib.inference.embedding_generator import EmbeddingModelConfig
from lib.engine.engine import EngineConfig
from lib.extract.sources.file_source import FileSource, FileSourceConfig
from lib.transform.chunker import ChunkerConfig
from lib.transform.transformer import TransformConfig, Transformer
from lib.retrieve.retriever import SearchStrategy
from lib.extract.ingester import IngesterConfig

# Embeddings configs

embeddings_configs: Dict[str, EmbeddingModelConfig] = {
    'jina-3': EmbeddingModelConfig(
        type='dense',
        model='jinaai/jina-embeddings-v3',
        engine='fastembed',
        vector_size=1024,
    ),
    'bge-small': EmbeddingModelConfig(
        type='dense',
        model='BAAI/bge-small-en-v1.5',
        engine='fastembed',
        vector_size=384,
    ),
}

# Transform configs

transform_configs: Dict[str, TransformConfig] = {
    'lines-bge-small': TransformConfig(
        chunker_config=ChunkerConfig(
            chunk_type='lines',
        ),
        semantic_type='raw',
        embedding_model='bge-small',
    ),
    'lines-jina-3': TransformConfig(
        chunker_config=ChunkerConfig(
            chunk_type='lines',
        ),
        semantic_type='raw',
        embedding_model='jina-3',
    ),
}

# Search strategies

search_strategies = {
    'raw-bge-3': SearchStrategy(
        transforms_configs_names = ['lines-bge-small'],
    ),
    'raw-jina-3': SearchStrategy(
        transforms_configs_names = ['lines-jina-3'],
    ),
}

# Ingester config

ingester_config = IngesterConfig(
    batch_size=10,
    parallel_size=1,
    #transform_configs=[transform_configs[0]],
)

# Source config

markdown_source_config = FileSourceConfig(
    root_folder='data/markdown/',
    glob_pattern='**/*.md',
    file_extension='md',
)
get_markdown_source = lambda: FileSource(markdown_source_config)

## Engine config

markdown_config = EngineConfig(
    document_type='markdown',
    transform_configs=transform_configs,
    search_strategies=search_strategies,
    embeddings_configs=embeddings_configs,
    ingester_config=ingester_config,
)
