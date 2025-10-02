from typing import Any, cast
import streamlit as st

from lib.ui.utils import get_engine, open_document_view

engine = get_engine()

st.title("Modular Retriever - Errors")

limit = st.number_input(
    "Limit", 
    step = 1,
    min_value = 0,
    value = 5,
    key="limit",
)

row = st.columns(2)
reset_check = row[1].checkbox("Confirm reset")
if row[0].button("Reset errors") and reset_check:
    with st.spinner("Resetting errors..."): 
        engine.transformer.cache.reset_transformation_errors()
        st.success("Errors reset")

st.divider()

with st.spinner("Loading documents..."):
    hits, _ = engine.transformer.cache.get_errored_documents(limit=limit)
    hits = cast(list[dict[str, Any]], hits)

    for hit in hits:
        st.subheader(hit['document_id'])
        st.table(hit[engine.transformer.cache.TRANSFORM_ERROR_MESSAGE_KEY])
        if st.button("View", key=hit['document_id']):
            document = engine.source.fetch_by_id(hit['document_id'])
            open_document_view(document)
        st.divider()

