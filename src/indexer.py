"""Cached TF-IDF document indexing."""

from typing import Optional

import numpy as np
import streamlit as st
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer


@st.cache_resource(show_spinner="Building the document search index...")
def build_index(
    documents: tuple[tuple[int, str], ...],
) -> tuple[Optional[TfidfVectorizer], Optional[csr_matrix]]:
    """Build and cache a unigram/bigram TF-IDF matrix for cleaned documents."""
    cleaned_contents = [content for _, content in documents]
    if not cleaned_contents or not any(content.strip() for content in cleaned_contents):
        return None, None

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), dtype=np.float64)
    try:
        matrix = vectorizer.fit_transform(cleaned_contents)
    except ValueError as exc:
        if "empty vocabulary" in str(exc).lower():
            return None, None
        raise
    return vectorizer, matrix
