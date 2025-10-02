from typing import Dict
from lib.engine.engine import Engine

from engines.markdown.engine import markdown_engine

ENGINES: Dict[str, Engine] = {
    'markdown': markdown_engine,
}

DEFAULT_ENGINE = ENGINES['markdown']