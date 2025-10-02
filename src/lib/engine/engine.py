from typing import Callable, Optional

from lib.extract.source import Source
from lib.ui.printers import StreamlitPrinter
from lib.transform.chunker import ChunkerBase
from lib.transform.embedder import Embedder
from lib.transform.semantic import SemanticBase

from lib.transform.transformer import  Transformer
from lib.extract.ingester import  Ingester
from lib.eval.evaluator import  EvalSet, Evaluator
from lib.transform.preparer import TransformPreparer
from lib.vector_db.qdrant_repository import QdrantVectorRepository

from lib.retrieve.retriever import  Retriever
from lib.engine.types import EngineConfig

class Engine:
    configs: EngineConfig
    vector_repository: QdrantVectorRepository
    evaluation_set: EvalSet
    streamlit_printer: StreamlitPrinter
    loaded: bool = False
    
    _source: Optional[Source] = None
    _chunker: Optional[ChunkerBase] = None
    _semantic: Optional[SemanticBase] = None
    _transformer: Optional[Transformer] = None

    _preparer: Optional[TransformPreparer] = None
    _ingester: Optional[Ingester] = None
    _retriever: Optional[Retriever] = None
    _evaluator: Optional[Evaluator] = None

    # Processors
    def __init__(
        self, 
        configs: EngineConfig, 
        evaluation_set: EvalSet = EvalSet(eval_queries=[]),
        streamlit_printer: type[StreamlitPrinter] = StreamlitPrinter,
        get_chunker: Callable[[], ChunkerBase] = ChunkerBase,
        get_semantic: Callable[[], SemanticBase] = SemanticBase,
        get_source: Callable[[], Source] = Source,
     ):
        self.configs = configs
        self.vector_repository = QdrantVectorRepository(configs.document_type)
        self.streamlit_printer = streamlit_printer(self)
        self.get_chunker = get_chunker
        self.get_semantic = get_semantic
        self.get_source = get_source
        self.evaluation_set = evaluation_set

    @property
    def source(self) -> Source:
        if self._source is None:
            self._source = self.get_source()

        return self._source
    @property
    def chunker(self) -> ChunkerBase:
        if self._chunker is None:
            self._chunker = self.get_chunker()

        return self._chunker
    
    @property
    def semantic(self) -> SemanticBase:
        if self._semantic is None:
            self._semantic = self.get_semantic()

        return self._semantic
    
    @property
    def transformer(self) -> Transformer:
        if self._transformer is None:
            self._transformer = Transformer(
                document_type=self.configs.document_type,
                transform_configs=self.configs.transform_configs,
                embedder=Embedder(self.configs.embeddings_configs),
                chunker=self.chunker,
                semantic=self.semantic,
                vector_repository=self.vector_repository,
            )

        return self._transformer

    @property
    def ingester(self) -> Ingester:
        if self._ingester is None:
            self._ingester = Ingester(self.configs.document_type, self.configs.ingester_config, self.transformer, self.source)
        
        return self._ingester
    
    @property
    def preparer(self) -> TransformPreparer:
        if self._preparer is None:
            self._preparer = TransformPreparer(
                ingester=self.ingester,
            )

        return self._preparer

    @property
    def retriever(self) -> Retriever:
        if self._retriever is None:
            self._retriever = Retriever(
                search_strategies=self.configs.search_strategies,
                vector_repository=self.vector_repository,
                transformer=self.transformer,
                source=self.source,
            )

        return self._retriever

    @property
    def evaluator(self) -> Evaluator:
        if self._evaluator is None:
            self._evaluator = Evaluator(self.evaluation_set, self.retriever)

        return self._evaluator

