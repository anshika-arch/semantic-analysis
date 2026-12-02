"""Rank documents against a natural-language query."""

import re
from typing import Any, Optional

from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.preprocess import clean_text


def _best_sentence(content: str, query_terms: set[str]) -> str:
    """Return the sentence with the greatest overlap with the query."""
    sentences = [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", content)
        if sentence.strip()
    ]
    if not sentences:
        return content[:280]
    ranked = sorted(
        enumerate(sentences),
        key=lambda item: (
            len(query_terms.intersection(clean_text(item[1]).split())),
            -item[0],
        ),
        reverse=True,
    )
    sentence = ranked[0][1]
    if len(sentence) > 280:
        sentence = sentence[:277].rsplit(" ", 1)[0] + "..."
    return sentence


def search_documents(
    query: str,
    documents: list[dict[str, Any]],
    vectorizer: Optional[TfidfVectorizer],
    document_matrix: Optional[csr_matrix],
    minimum_score: float = 0.0,
    top_n: int = 5,
) -> list[dict[str, Any]]:
    """Return matching documents ranked by cosine similarity."""
    cleaned_query = clean_text(query)
    if not cleaned_query:
        raise ValueError("Enter a query containing at least one searchable word.")
    if not 0 <= minimum_score <= 1:
        raise ValueError("The minimum relevance score must be between 0 and 1.")
    if top_n < 1:
        raise ValueError("The maximum number of results must be at least one.")
    if not documents or vectorizer is None or document_matrix is None:
        return []

    query_vector = vectorizer.transform([cleaned_query])
    scores = cosine_similarity(query_vector, document_matrix).ravel()
    query_terms = cleaned_query.split()
    results: list[dict[str, Any]] = []

    for document, score in zip(documents, scores):
        score_value = float(score)
        if score_value <= 0 or score_value < minimum_score:
            continue
        document_terms = set(clean_text(document["content"]).split())
        matched_terms = [term for term in query_terms if term in document_terms]
        results.append(
            {
                **document,
                "score": score_value,
                "snippet": _best_sentence(document["content"], set(query_terms)),
                "matched_terms": list(dict.fromkeys(matched_terms)),
            }
        )

    results.sort(key=lambda result: result["score"], reverse=True)
    return results[:top_n]
