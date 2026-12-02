"""Entry point for the AI-powered semantic text analysis and search system."""

from pathlib import Path

import streamlit as st

from src.db import initialize_database


ROOT_DIR = Path(__file__).resolve().parent
DATABASE_PATH = ROOT_DIR / "data" / "semantic_search.db"
SAMPLE_DOCUMENTS_PATH = ROOT_DIR / "data" / "sample_docs.csv"

st.set_page_config(
    page_title="AI Powered Semantic Text Analysis",
    page_icon="🔎",
    layout="wide",
)

initialize_database(DATABASE_PATH, SAMPLE_DOCUMENTS_PATH)

st.title("AI Powered Semantic Text Analysis and Intelligent Search System")
st.write(
    "Search a curated collection of documents using natural-language queries. "
    "Results are ranked with TF-IDF cosine similarity and include relevant "
    "snippets, matching terms, and feedback controls."
)

st.info("Choose **Search**, **Admin**, or **Analytics** from the navigation menu.")
st.subheader("Included capabilities")
st.markdown(
    "- Natural-language search with configurable relevance and result limits\n"
    "- Document management for text, PDF, and Word files\n"
    "- Search history, feedback, and term-frequency analytics"
)
