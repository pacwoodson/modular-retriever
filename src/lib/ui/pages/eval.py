import streamlit as st

from lib.ui.utils import get_engine, open_document_view

engine = get_engine()
retriever = engine.retriever
evaluator = engine.evaluator
search_strategies = retriever.search_strategies

#@st.cache_resource
def run_tests(search_strategy_key, filter_query, limit = None):

    if filter_query == "":
        filter_query = None

    search_strategy = search_strategies[search_strategy_key]

    return evaluator.evaluate_strategy(search_strategy, search_strategy_key, filter_query=filter_query, limit=limit)

st.title("Modular Retriever - Evals")

### UI

search_strategy_key = st.selectbox(
    "Search strategies",
    search_strategies.keys(),
    key="test_search_strategy_key",
)
row = st.columns(2)
filter_query = row[0].text_input("Filter query", value="")
limit = row[1].number_input("Limit", value=None, min_value=1, max_value=None, step=1)

eval_queries_results = []
duration = 0
average_accuracy = 0

with st.spinner("Running tests..."):
    eval_strategy_result = run_tests(search_strategy_key, filter_query, limit)
    eval_queries_results = eval_strategy_result.eval_queries_results
    average_accuracy = eval_strategy_result.average_accuracy
    duration = eval_strategy_result.duration

row = st.columns(3)
row[0].metric(label="Time", value=f"{round(duration, 2)}s")
row[1].metric(label="Average accuracy", value=f"{round(average_accuracy*100, 2)}%")
if st.checkbox("Hide perfect matches", key="show_all_results", value=True):
    eval_queries_results = [x for x in eval_queries_results if x.accuracy < 1]
#row[2].button("Clear cache", on_click=run_tests.clear)

for idx, eval_query_result in enumerate(eval_queries_results):
    row = st.columns([3, 1])
    row[0].subheader(f"{idx+1}. Query")
    row[0].write(eval_query_result.eval_query.query)
    row[1].metric(label="Accuracy", value=f"{round(eval_query_result.accuracy*100, 2)}%")

    # TODO pretty print results (show short name instead of id)
    with st.expander("Results"):
        (expectedCol, resultsCol) = st.columns([1, 1])
        expectedCol.subheader("Expected")
        resultsCol.subheader("Results")

        for expected in eval_query_result.eval_query.expected_results:
            row = expectedCol.columns([3, 1, 2])

            #print_eval_expected_result(expected, dest = row[0])
            row[0].text(expected.id)
            row[1].write(expected.label)
            if row[2].button("View", key=f"expected-{eval_query_result.eval_query.query}-{expected.id}"):
                expected_document_data = retriever.source.fetch_by_id(expected.id)
                open_document_view(expected_document_data)

        for search_result in eval_query_result.search_outcome.results:
            row = resultsCol.columns([3, 1, 2])
            row[0].text(search_result.document.id)
            #print_search_result(search_result, dest = row[0])

            row[1].text(round(search_result.max_score*100, 2))

            if row[2].button("View", key=f"result-{eval_query_result.eval_query.query}-{search_result.document.id}"):
                open_document_view(search_result.document)

            # TODO: show if matches in expected

        # expectedCol.subheader("Semantics")
        # expectedCol.write(eval_query_result.search_outcome.intent.query_semantics)

        # resultsCol.subheader("Filtering")
        # resultsCol.write(eval_query_result.search_outcome.intent.filter)

