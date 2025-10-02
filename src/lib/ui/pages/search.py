import streamlit as st

from lib.retrieve.retriever import SearchConfig
from lib.ui.utils import get_engine, open_document_view

st.title("Modular Retriever - Search")

search_outcome = None
engine = get_engine()
retriever = engine.retriever
search_strategies = retriever.search_strategies

#@st.cache_resource
def search(query, strategy_key, limit):
    search_config = SearchConfig(limit=limit, strategy=search_strategies[strategy_key])

    return retriever.search(query, search_config)

### UI

query = st.text_input("Query", value="Favorite food of Beluga whale")
query_limit = st.number_input(
    "Limit", 
    step = 1,
    min_value = 0,
    value = 5,
)
search_strategy_key = st.selectbox(
    "Search method",
    search_strategies.keys(),
    key="query_search_strategy_key",
)

with st.spinner("Loading results..."):
    search_outcome = search(query, search_strategy_key, query_limit)

row = st.columns(3)
row[0].metric(label="Search duration", value=f"{search_outcome.duration}s")
#row[0].button("Clear cache", on_click=search_service.clear)
# row[1].subheader("Semantics")
# row[1].write(search_outcome.intent.query_semantics)
# row[2].subheader("Filter")
# row[2].write(search_outcome.intent.filter)

st.divider()

for idx, search_result in enumerate(search_outcome.results):
    row = st.columns([3, 1])
    engine.streamlit_printer.print_search_result(search_result, dest=row[0])

    if row[1].button("View", key=f"query_{search_result.document.id}"):
        open_document_view(search_result.document)

    row[1].metric(label="Similarity", value=f"{round(search_result.max_score*100, 2)}%")

    st.divider()
