import streamlit as st

from lib.ui.utils import set_engine
from engines.engines import DEFAULT_ENGINE

pages = [
    st.Page("lib/ui/pages/search.py", title="Search"),
    st.Page("lib/ui/pages/eval.py", title="Evals"),
    st.Page("lib/ui/pages/documents.py", title="Documents"),
    st.Page("lib/ui/pages/errors.py", title="Errors"),
    st.Page("lib/ui/pages/infos.py", title="Infos"),
]

with st.spinner("Warming up"):
    set_engine(DEFAULT_ENGINE)

pg = st.navigation(pages)
pg.run()

