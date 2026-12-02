"""Natural-language document search page."""

from pathlib import Path
import re
from html import escape

import streamlit as st

from src.db import (
    get_documents,
    initialize_database,
    record_feedback,
    record_search,
)
from src.indexer import build_index
from src.preprocess import clean_text
from src.search import search_documents


ROOT_DIR = Path(__file__).resolve().parents[1]
DATABASE_PATH = ROOT_DIR / "data" / "semantic_search.db"
SAMPLE_DOCUMENTS_PATH = ROOT_DIR / "data" / "sample_docs.csv"

st.set_page_config(page_title="Search documents", page_icon="🔎", layout="wide")
initialize_database(DATABASE_PATH, SAMPLE_DOCUMENTS_PATH)

st.title("Search documents")
st.caption("Ask a question in everyday language to find the most relevant documents.")


def highlight_terms(text: str, terms: list[str]) -> str:
    """Escape source text and mark query terms without interpreting document HTML."""
    safe_text = escape(text)
    for term in sorted(set(terms), key=len, reverse=True):
        if term:
            safe_text = re.sub(
                rf"(?i)\b({re.escape(escape(term))})\b",
                r"<mark>\1</mark>",
                safe_text,
            )
    return safe_text


with st.sidebar:
    st.header("Search settings")
    minimum_relevance = st.slider(
        "Minimum relevance",
        min_value=0,
        max_value=100,
        value=5,
        help="Hide results with a cosine similarity score below this percentage.",
    )
    top_n = st.slider("Maximum results", min_value=1, max_value=20, value=5)

query = st.text_input(
    "Your search",
    placeholder="e.g. How can I prepare for a career in data science?",
)
search_clicked = st.button("Search", type="primary")

documents = get_documents(DATABASE_PATH)
# IDs and cleaned contents form the cache key; edits and deletions produce a new index.
index_key = tuple(
    (int(document["document_id"]), clean_text(document["content"]))
    for document in documents
)
vectorizer, document_matrix = build_index(index_key)

if search_clicked:
    if not query.strip():
        st.warning("Enter a search query before searching.")
    elif not documents:
        st.info("There are no documents to search. Add documents from the Admin page.")
    else:
        try:
            results = search_documents(
                query=query,
                documents=documents,
                vectorizer=vectorizer,
                document_matrix=document_matrix,
                minimum_score=minimum_relevance / 100,
                top_n=top_n,
            )
        except ValueError as exc:
            st.warning(str(exc))
        else:
            search_id = record_search(DATABASE_PATH, query.strip())
            if not results:
                st.info("No relevant results found. Try a different query or lower the threshold.")
            else:
                st.caption(f"Showing {len(results)} result(s)")
                query_terms = clean_text(query).split()
                for rank, result in enumerate(results, start=1):
                    with st.container(border=True):
                        heading, score_column = st.columns([5, 1])
                        heading.subheader(f"{rank}. {result['title']}")
                        score_column.metric("Relevance", f"{result['score']:.0%}")
                        st.caption(f"Category: {result['category']}")
                        snippet = highlight_terms(result["snippet"], query_terms)
                        st.markdown(
                            f"<p>{snippet}</p>",
                            unsafe_allow_html=True,
                        )
                        if result["matched_terms"]:
                            highlighted_terms = ", ".join(
                                f"<mark>{escape(term)}</mark>"
                                for term in result["matched_terms"]
                            )
                            st.markdown(
                                f"**Matched terms:** {highlighted_terms}",
                                unsafe_allow_html=True,
                            )
                        else:
                            st.caption("Matched terms: none")
                        with st.expander("Open full document"):
                            st.write(result["content"])

                        feedback_columns = st.columns([1, 1, 8])
                        if feedback_columns[0].button(
                            "👍 Helpful",
                            key=f"up_{search_id}_{result['document_id']}",
                        ):
                            record_feedback(
                                DATABASE_PATH,
                                search_id,
                                int(result["document_id"]),
                                1,
                            )
                            st.toast("Thanks for your feedback.")
                        if feedback_columns[1].button(
                            "👎 Not helpful",
                            key=f"down_{search_id}_{result['document_id']}",
                        ):
                            record_feedback(
                                DATABASE_PATH,
                                search_id,
                                int(result["document_id"]),
                                -1,
                            )
                            st.toast("Thanks for your feedback.")
