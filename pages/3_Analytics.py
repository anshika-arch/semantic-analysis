"""Search history and popular search-term analytics."""

from pathlib import Path
from collections import Counter

import pandas as pd
import streamlit as st

from src.db import get_search_history, initialize_database
from src.preprocess import clean_text


ROOT_DIR = Path(__file__).resolve().parents[1]
DATABASE_PATH = ROOT_DIR / "data" / "semantic_search.db"
SAMPLE_DOCUMENTS_PATH = ROOT_DIR / "data" / "sample_docs.csv"

st.set_page_config(page_title="Search analytics", page_icon="📊", layout="wide")
initialize_database(DATABASE_PATH, SAMPLE_DOCUMENTS_PATH)

st.title("Search analytics")
history = get_search_history(DATABASE_PATH, limit=100)

if not history:
    st.info("Search activity will appear here after users run searches.")
else:
    st.subheader("Most searched terms")
    term_counts = Counter(
        term
        for row in history
        for term in clean_text(row["query"]).split()
    )
    if term_counts:
        chart_data = pd.DataFrame(
            term_counts.most_common(10),
            columns=["Term", "Searches"],
        ).set_index("Term")
        st.bar_chart(chart_data)
    else:
        st.info("No searchable terms were found in recent queries.")

    st.subheader("Recent searches")
    history_frame = pd.DataFrame(history)
    history_frame = history_frame.rename(
        columns={"query": "Query", "searched_at": "Searched at"}
    )
    st.dataframe(
        history_frame[["Query", "Searched at"]],
        use_container_width=True,
        hide_index=True,
    )
