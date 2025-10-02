from lib.engine.engine import Engine

from engines.markdown.configs import  markdown_config, get_markdown_source
from engines.markdown.evals import evaluation_set

markdown_engine = Engine(
    configs=markdown_config,
    evaluation_set=evaluation_set,
    get_source=get_markdown_source,
)
