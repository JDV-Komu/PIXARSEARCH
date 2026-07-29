"""
PixarSearch search engine: query processing, cosine-similarity ranking,
and snippet generation.

This module does not build the TF-IDF index itself. It operates on an
already-built index (documents, vectorizer, tfidf_matrix) produced by
indexer.build_index(). Reusing that same fitted vectorizer for every
query -- via transform(), never fit() or fit_transform() -- is what
keeps queries and documents comparable in the same vector space.
"""

from sklearn.metrics.pairwise import cosine_similarity

from preprocessing import preprocess_text

DEFAULT_TOP_N = 10

# Target size of a generated snippet, in characters. Kept in the
# 150-250 character range so snippets stay readable in the results list.
SNIPPET_TARGET_LENGTH = 200
SNIPPET_HALF_WINDOW = 100


def search(query, documents, vectorizer, tfidf_matrix, top_n=DEFAULT_TOP_N, genre=None, source=None):
    """
    Run a search query against an already-built TF-IDF index.

    Args:
        query: raw user search string.
        documents: list of film dicts, in the same order as the rows
            of tfidf_matrix (as returned by indexer.build_index()).
        vectorizer: the FITTED TfidfVectorizer from indexer.build_index().
        tfidf_matrix: the document-term matrix from indexer.build_index().
        top_n: maximum number of results to return.
        genre: optional filter, e.g. "Musical". A film matches when the
            genre appears anywhere in its genre list, since every film
            carries several genres at once.
        source: optional exact-match filter, e.g. "pixar.com".

    Returns:
        A list of result dicts (highest relevance first), or an empty
        list for an empty/meaningless query or when nothing matches.
    """
    if not query or not query.strip():
        return []

    processed_query = preprocess_text(query)
    if not processed_query:
        # The query was made up entirely of stop words/punctuation, so
        # there is nothing meaningful left to search for.
        return []

    # transform() places the query into the exact vector space the
    # documents were indexed in. Never fit() or fit_transform() here --
    # that would rebuild the vocabulary around this one query and make
    # the comparison meaningless.
    query_vector = vectorizer.transform([processed_query])

    similarity_scores = cosine_similarity(query_vector, tfidf_matrix).flatten()

    query_terms = processed_query.split()

    scored_documents = []
    for doc, score in zip(documents, similarity_scores):
        if score <= 0:
            # Zero similarity means the query and document share no
            # indexed terms at all -- not a relevant result.
            continue
        if genre and genre not in (doc.get("genre") or []):
            continue
        if source and doc.get("source") != source:
            continue
        scored_documents.append((doc, score))

    scored_documents.sort(key=lambda pair: pair[1], reverse=True)
    top_matches = scored_documents[:top_n]

    results = []
    for rank, (doc, score) in enumerate(top_matches, start=1):
        results.append({
            "rank": rank,
            "title": doc.get("title", ""),
            "url": doc.get("url", ""),
            "source": doc.get("source", ""),
            # Film metadata carried straight through to the results page,
            # so a result can be identified at a glance without opening it.
            "genre": doc.get("genre") or [],
            "director": doc.get("director") or [],
            "year": doc.get("year"),
            "runtime": doc.get("runtime"),
            "score": float(score),  # raw cosine similarity, 0-1
            # UI-friendly percentage. This reflects how closely the query
            # matches this document relative to the others, NOT an
            # absolute measure of correctness or confidence.
            "relevance_percent": round(float(score) * 100, 1),
            "snippet": generate_snippet(doc.get("content", ""), query_terms),
        })

    return results


def generate_snippet(content, query_terms, target_length=SNIPPET_TARGET_LENGTH):
    """
    Build a short, plain-text preview of `content`, centered on the
    first occurrence of any word in `query_terms`. Falls back to the
    start of the document when none of the terms are found. Plain text
    only -- HTML highlighting is added in the UI phase.
    """
    if not content:
        return ""

    if len(content) <= target_length:
        return content

    lower_content = content.lower()

    match_index = -1
    match_length = 0
    for term in query_terms:
        if not term:
            continue
        pos = lower_content.find(term)
        if pos != -1 and (match_index == -1 or pos < match_index):
            match_index = pos
            match_length = len(term)

    if match_index == -1:
        snippet = content[:target_length].rstrip()
        return snippet + "..."

    half_window = SNIPPET_HALF_WINDOW
    start = max(0, match_index - half_window)
    end = min(len(content), match_index + match_length + half_window)

    start = _snap_start_to_word_boundary(content, start)
    end = _snap_end_to_word_boundary(content, end)

    snippet = content[start:end].strip()
    if start > 0:
        snippet = "..." + snippet
    if end < len(content):
        snippet = snippet + "..."

    return snippet


def _snap_start_to_word_boundary(content, start, lookahead=15):
    """Nudge `start` forward to the next space, so the snippet doesn't begin mid-word."""
    if start <= 0:
        return 0
    next_space = content.find(" ", start, start + lookahead)
    return next_space + 1 if next_space != -1 else start


def _snap_end_to_word_boundary(content, end, lookback=15):
    """Nudge `end` backward to the previous space, so the snippet doesn't end mid-word."""
    if end >= len(content):
        return len(content)
    prev_space = content.rfind(" ", max(0, end - lookback), end)
    return prev_space if prev_space != -1 else end


# ---------------------------------------------------------------------------
# Command-line demo / smoke test.
#
# Run with:  python search_engine.py
#
# Builds the index once (same as Flask does at startup) and runs it
# against a handful of sample queries so the ranking and snippets can be
# sanity-checked from the command line, independent of the web UI.
# ---------------------------------------------------------------------------

DEMO_QUERIES = [
    "movies about talking toys",
    "underwater adventure with fish",
    "films directed by Pete Docter",
    "movie about a rat who cooks",
    "superhero family",
]


def _print_results(query, results, limit=3):
    print(f"\nQuery: {query!r}")
    if not results:
        print("  (no results)")
        return
    for result in results[:limit]:
        print(
            f"  #{result['rank']} [{result['score']:.4f} | {result['relevance_percent']}%] "
            f"{result['title']} ({result['year']}) - {', '.join(result['genre'])}"
        )
        print(f"      {result['snippet']}")


if __name__ == "__main__":
    from indexer import build_index, DocumentIndexError

    try:
        documents, vectorizer, tfidf_matrix = build_index()
    except DocumentIndexError as exc:
        print(f"ERROR: {exc}")
        raise SystemExit(1)

    print(f"Loaded index: {len(documents)} films, {tfidf_matrix.shape[1]} terms.\n")
    print("=" * 60)
    print("DEMO SEARCH QUERIES")
    print("=" * 60)

    for demo_query in DEMO_QUERIES:
        results = search(demo_query, documents, vectorizer, tfidf_matrix)
        _print_results(demo_query, results)
