"""Focused tests for document CRUD and relevance search."""

from pathlib import Path

import pytest

from src.db import (
    add_document,
    delete_document,
    get_documents,
    initialize_database,
)
from src.indexer import build_index
from src.preprocess import clean_text
from src.search import search_documents


@pytest.fixture
def search_data(tmp_path: Path) -> tuple[Path, list[dict]]:
    database_path = tmp_path / "test.db"
    sample_path = tmp_path / "samples.csv"
    sample_path.write_text(
        "title,category,content\n"
        '"Seed document",Test,"Database seed content."\n',
        encoding="utf-8",
    )
    initialize_database(database_path, sample_path)
    document_id = add_document(
        database_path,
        "Machine Learning Basics",
        "Machine learning models learn patterns from data. "
        "A model can classify email as spam or not spam.",
        "NLP",
    )
    documents = get_documents(database_path)
    assert any(document["document_id"] == document_id for document in documents)
    return database_path, documents


def _search(query: str, documents: list[dict]) -> list[dict]:
    index_key = tuple(
        (int(document["document_id"]), clean_text(document["content"]))
        for document in documents
    )
    vectorizer, matrix = build_index(index_key)
    return search_documents(query, documents, vectorizer, matrix, minimum_score=0.01)


def test_valid_document_is_indexed(search_data: tuple[Path, list[dict]]) -> None:
    _, documents = search_data
    results = _search("machine learning", documents)
    assert results
    assert results[0]["title"] == "Machine Learning Basics"


def test_relevant_query_ranks_related_document_first(
    search_data: tuple[Path, list[dict]],
) -> None:
    _, documents = search_data
    results = _search("classify email spam", documents)
    assert results[0]["title"] == "Machine Learning Basics"
    assert results[0]["score"] > 0
    assert "classify" in results[0]["matched_terms"]


def test_punctuation_and_capitalization_are_normalized(
    search_data: tuple[Path, list[dict]],
) -> None:
    _, documents = search_data
    results = _search("MACHINE-learning, SPAM!!!", documents)
    assert results[0]["title"] == "Machine Learning Basics"


def test_unrelated_query_has_no_relevant_results(
    search_data: tuple[Path, list[dict]],
) -> None:
    _, documents = search_data
    assert _search("oceanic volcano eruption", documents) == []


def test_document_can_be_deleted(search_data: tuple[Path, list[dict]]) -> None:
    database_path, documents = search_data
    machine_document = next(
        document
        for document in documents
        if document["title"] == "Machine Learning Basics"
    )
    assert delete_document(database_path, machine_document["document_id"])
    remaining = get_documents(database_path)
    assert all(
        document["document_id"] != machine_document["document_id"]
        for document in remaining
    )
    assert not delete_document(database_path, machine_document["document_id"])


def test_empty_query_is_rejected(search_data: tuple[Path, list[dict]]) -> None:
    _, documents = search_data
    index_key = tuple(
        (int(document["document_id"]), clean_text(document["content"]))
        for document in documents
    )
    vectorizer, matrix = build_index(index_key)
    with pytest.raises(ValueError, match="at least one searchable word"):
        search_documents(" !!! ", documents, vectorizer, matrix)
