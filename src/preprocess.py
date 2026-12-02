"""Shared text normalization for documents and user queries."""

import re
from functools import lru_cache

import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize


_REQUIRED_NLTK_DATA = (
    ("tokenizers/punkt", "punkt"),
    # Recent NLTK versions split the Punkt language tables into a separate package.
    ("tokenizers/punkt_tab", "punkt_tab"),
    ("corpora/stopwords", "stopwords"),
    ("corpora/wordnet", "wordnet"),
)


def ensure_nltk_data() -> None:
    """Download required NLTK resources when they are not already installed."""
    for resource_path, package_name in _REQUIRED_NLTK_DATA:
        try:
            nltk.data.find(resource_path)
        except LookupError:
            downloaded = nltk.download(package_name, quiet=True, raise_on_error=False)
            if not downloaded:
                raise RuntimeError(
                    f"Unable to download NLTK resource '{package_name}'. "
                    "Check the network connection and NLTK_DATA configuration."
                )
            try:
                nltk.data.find(resource_path)
            except LookupError as exc:
                raise RuntimeError(
                    f"NLTK resource '{package_name}' was downloaded but is unavailable."
                ) from exc


ensure_nltk_data()
_LEMMATIZER = WordNetLemmatizer()
_STOP_WORDS = set(stopwords.words("english"))


@lru_cache(maxsize=4096)
def clean_text(text: str) -> str:
    """Lowercase, tokenize, remove punctuation/stop words, and lemmatize text."""
    normalized = re.sub(r"[^\w\s]", " ", text.lower())
    tokens = word_tokenize(normalized)
    cleaned_tokens = [
        _LEMMATIZER.lemmatize(token)
        for token in tokens
        if token.isalpha() and token not in _STOP_WORDS
    ]
    return " ".join(cleaned_tokens)
