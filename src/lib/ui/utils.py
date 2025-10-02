import streamlit as st

from lib.engine.engine import Engine
from lib.extract.types import Document

## Utils

engine: Engine | None = None
def set_engine(_engine: Engine):
    global engine
    if engine is None:
        engine = _engine

def get_engine():
    global engine
    if engine is None:
        raise ValueError("Engine is not set")
    return engine

@st.dialog("Data view", width="large")
def open_document_view(document: Document):
    get_engine().streamlit_printer.print_document(document)
