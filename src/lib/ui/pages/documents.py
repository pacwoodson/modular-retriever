import streamlit as st

from lib.ui.utils import get_engine, open_document_view

engine = get_engine()
source = engine.source

st.title("Modular Retriever - Documents")

st.subheader("Stats")

count = source.count()

st.text(f"Total documents: {count}")

id = st.text_input(
    "ID", 
    key="id",
)

limit = st.number_input(
    "Limit", 
    step = 1,
    min_value = 0,
    value = 5,
    key="limit",
)

if '_cursor' not in st.session_state:
    st.session_state['_cursor'] = 0

cursor = st.number_input(
    "Cursor", 
    step = 1,
    min_value = 0,
    value = st.session_state['_cursor'],
    key="cursor",
)


with st.spinner("Loading documents..."):
    if id:
        documents = [source.fetch_by_id(id)]
        next_cursor = 0
    else:
        documents, next_cursor = source.fetch_many(limit, cursor)

row = st.columns(2)

if row[0].button("Prev"):
    st.session_state['_cursor'] = max(0, cursor - limit)
    st.rerun()

if row[1].button("Next"):
    st.session_state['_cursor'] = next_cursor
    st.rerun()

st.divider()


for document in documents:
    st.text(document.id)
    st.table(document.metadata)
    if st.button("View", key=f"view_{document.id}"):
        open_document_view(document)
    st.divider()
