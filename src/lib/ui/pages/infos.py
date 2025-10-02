import streamlit as st

from lib.ui.utils import get_engine

engine = get_engine()

st.title("Modular Retriver - Infos")

st.subheader("Engine")

st.text(engine.configs.document_type)

st.subheader("Stats")

with st.spinner("Loading stats..."):
    stats = engine.transformer.cache.get_index_stats()
    st.table(stats)

if st.button("Ingest"):
    with st.spinner("Ingesting..."):
        engine.ingester.ingest_source()
    st.success("Ingested")