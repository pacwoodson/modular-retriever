from lib.extract.sources.file_source import FileSource, FileSourceConfig
from lib.utils.benchmark import LogTime

from lib.inference.embedding_generator import EmbeddingGenerator, EmbeddingModelConfig

markdown_source = FileSource(FileSourceConfig(
    root_folder='data/markdown',
    glob_pattern='**/*.md',
    file_extension='md',
))

embedding_configs = {

    # 'fastembed':EmbeddingModelConfig(
    #     type='dense',
    #     model='jinaai/jina-embeddings-v2-base-code',
    #     engine='fastembed',
    #     vector_size=768,
    # ),

    # 'embedding_config_transformers':EmbeddingModelConfig(
    #     type='dense',
    #     model='jinaai/jina-embeddings-v2-base-code',
    #     engine='transformers',
    #     vector_size=768,
    #     args={
    #         'pipeline': 'feature-extraction',
    #     },
    # ),
    # 'embedding_config_sentence_transformers':EmbeddingModelConfig(
    #     type='dense',
    #     model='jinaai/jina-embeddings-v2-base-code',
    #     engine='sentence-transformers',
    #     vector_size=768,
    # ),

    # 'llama_silicon':EmbeddingModelConfig(
    #     type='dense',
    #     model='jinaai/jina-embeddings-v2-base-code',
    #     engine='openai-api',
    #     vector_size=768,
    #     args={
    #         'provider': 'llama.cpp',
    #         'base_url': 'http://localhost:8080/v1',
    #     },
    # ),
    'llama_rtx':EmbeddingModelConfig(
        type='dense',
        model='jinaai/jina-embeddings-v2-base-code',
        engine='openai-api',
        vector_size=768,
        args={
            'provider': 'llama.cpp',
        },
    ),
}

docs, _ = markdown_source.fetch_many(50)

inputs = [doc.content for doc in docs]

generator = EmbeddingGenerator()

with LogTime("Loading models"):
    for name, embedding_config in embedding_configs.items():
        generator.load_model(embedding_config)

while True:
    for name, embedding_config in embedding_configs.items():
        with LogTime(f"Generated embeddings for {name}"):
            generator.generate_embeddings(inputs, embedding_config)