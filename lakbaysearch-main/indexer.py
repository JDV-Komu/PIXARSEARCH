"""
TF-IDF indexing for LakbaySearch.

Loads the crawled document corpus (data/documents.json) and builds a
TF-IDF matrix over it using scikit-learn. The fitted TfidfVectorizer
returned here must be reused (via .transform(), never .fit_transform())
when a search query is vectorized in search_engine.py -- fitting a
second time on the query would build a different vocabulary/vector
space and make the comparison meaningless.

It is acceptable to rebuild this index every time the Flask app starts,
since the corpus is small (a few dozen documents).
"""

import json
import os

from sklearn.feature_extraction.text import TfidfVectorizer

from preprocessing import preprocess_text

DOCUMENTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "documents.json")


class DocumentIndexError(Exception):
    """Raised when the document corpus cannot be loaded or indexed."""


def load_documents(path=DOCUMENTS_PATH):
    """Load and validate the document corpus from a JSON file."""
    if not os.path.exists(path):
        raise DocumentIndexError(
            f"Document dataset not found at '{path}'. Run crawler.py first to generate it."
        )

    with open(path, "r", encoding="utf-8") as f:
        try:
            documents = json.load(f)
        except json.JSONDecodeError as exc:
            raise DocumentIndexError(f"Document dataset at '{path}' is not valid JSON: {exc}") from exc

    if not isinstance(documents, list) or len(documents) == 0:
        raise DocumentIndexError(f"Document dataset at '{path}' is empty.")

    return documents


def build_searchable_text(doc):
    """
    Combine a document's fields into one string for indexing.

    The title is included twice so it carries slightly more weight in
    the resulting TF-IDF vector than the heading or content alone:
    title + title + heading + content.
    """
    title = doc.get("title", "")
    heading = doc.get("heading", "")
    content = doc.get("content", "")
    combined = f"{title} {title} {heading} {content}"
    return preprocess_text(combined)


def build_index(path=DOCUMENTS_PATH):
    """
    Load the document corpus and build a TF-IDF index over it.

    Returns:
        documents (list[dict]): the documents actually indexed, in the
            same order as the rows of tfidf_matrix.
        vectorizer (TfidfVectorizer): the FITTED vectorizer. Reuse its
            .transform() method for search queries later -- do not
            call .fit() or .fit_transform() on it again.
        tfidf_matrix (scipy.sparse matrix): one row per document.
    """
    documents = load_documents(path)

    searchable_texts = []
    kept_documents = []
    for doc in documents:
        text = build_searchable_text(doc)
        if not text.strip():
            # Nothing left to index after cleaning -- ignore this document
            # rather than letting it corrupt the matrix with an all-zero row.
            continue
        searchable_texts.append(text)
        kept_documents.append(doc)

    if not searchable_texts:
        raise DocumentIndexError("No documents contained usable text after preprocessing.")

    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(searchable_texts)

    return kept_documents, vectorizer, tfidf_matrix


if __name__ == "__main__":
    try:
        documents, vectorizer, tfidf_matrix = build_index()
    except DocumentIndexError as exc:
        print(f"ERROR: {exc}")
        raise SystemExit(1)

    vocabulary = vectorizer.get_feature_names_out()

    print(f"Indexed documents:   {len(documents)}")
    print(f"TF-IDF matrix shape: {tfidf_matrix.shape[0]} documents x {tfidf_matrix.shape[1]} terms")
    print(f"Vocabulary size:     {len(vocabulary)}")
    print(f"Sample vocabulary terms: {list(vocabulary[:15])}")
