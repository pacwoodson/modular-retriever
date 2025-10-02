
from typing import Any
import streamlit as st

from lib.eval.evaluator import EvalExpectedResult
from lib.extract.types import Document
from lib.retrieve.retriever import SearchResult
from lib.transform.types import TransformConfig

class StreamlitPrinter:
    def __init__(self, engine):
        self.engine = engine

    def print_document_name(self, document: Document, dest: Any = st):
        dest.subheader(document.id)

    def print_document_content(self, content: str, dest: Any = st):
        dest.write(content)

    def print_chunk_content(self, content: str, dest: Any = st):
        dest.write(content)

    def print_document(self, document: Document, dest = st):
        self.print_document_name(document, dest)
        dest.table(document.metadata)

        expander = dest.expander("Content", expanded=False)
        self.print_document_content(document.content, expander)
        
        dest.subheader("Transformation status")
    
        state = self.engine.transformer.cache.get_document_state(document)
        if state is None:
            state = {}
        transform_processed = state.get(self.engine.transformer.cache.TRANSFORM_KEY, [])
        #transform_errors = state.get(self.engine.transformer.cache.TRANSFORM_ERROR_KEY, [])
        transform_errors_message = state.get(self.engine.transformer.cache.TRANSFORM_ERROR_MESSAGE_KEY, {})
        if len(transform_processed) > 0:
            dest.text("Transformations processed:")
            dest.table(transform_processed) 
        if len(transform_errors_message) > 0:
            dest.text("Transformations errors:")
            dest.table(transform_errors_message)

        dest.subheader("Transformations debugger")

        transform_configs = self.engine.configs.transform_configs
        row = dest.columns([3, 1])
        options = row[0].selectbox("Transform config", transform_configs.keys())
        transform_config = transform_configs[options]
        if row[1].button("Transform"):
            self.transform_document(document, transform_config)

    def print_search_result(self, search_result: SearchResult, dest: Any = st):
        self.print_document_name(search_result.document, dest)

        expander = dest.expander("Chunks", expanded=True)
        for point in search_result.points:
            row = expander.columns(2)
            row[0].text(f"Chunk # {point.payload.chunk_selector}")
            row[1].text(f"Score: {round(point.score*100, 2)}%")
            self.print_chunk_content(point.payload.chunk_content, expander)

    def print_eval_expected_result(self, eval_expected_result: EvalExpectedResult, dest = st):
        dest.text(eval_expected_result.id)

    def transform_document(self, document: Document, transform_config: TransformConfig):
        chunks = self.engine.transformer.get_chunks(document, transform_config)
        
        st.subheader("Chunks")
        for chunk in chunks:
            st.subheader(chunk.chunk_selector)
            st.write(chunk.content)
            st.divider()