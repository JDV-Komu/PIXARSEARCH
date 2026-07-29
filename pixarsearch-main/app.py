import re
import time

from flask import Flask, redirect, render_template, request, url_for
from markupsafe import Markup, escape

from database import (
    get_average_search_time,
    get_most_frequent_top_results,
    get_most_searched_queries,
    get_recent_searches,
    get_total_searches,
    get_zero_result_count,
    initialize_database,
    log_search,
)
from indexer import DocumentIndexError, build_index
from preprocessing import preprocess_text
from search_engine import search

app = Flask(__name__)

DEFAULT_RESULT_LIMIT = 10

# Build the TF-IDF index once when the app starts, using indexer.build_index()
# and search_engine.search(). The corpus is small (a few dozen films),
# so rebuilding it on every restart is fine and keeps the app simple --
# there is no separate index file to keep in sync with the JSON corpus.
try:
    DOCUMENTS, VECTORIZER, TFIDF_MATRIX = build_index()
    INDEX_ERROR = None
except DocumentIndexError as exc:
    DOCUMENTS, VECTORIZER, TFIDF_MATRIX = [], None, None
    INDEX_ERROR = str(exc)

# Every film carries several genres, so the dropdown is built from the
# flattened set of genres across the whole corpus rather than from one
# field per document.
GENRES = sorted({genre for doc in DOCUMENTS for genre in (doc.get("genre") or []) if genre})
SOURCES = sorted({doc.get("source", "") for doc in DOCUMENTS if doc.get("source")})

# Create data/analytics.db and the search_logs table if they don't exist yet,
# so a fresh clone of the project works without any manual database setup.
initialize_database()


@app.template_filter("highlight")
def highlight_snippet(snippet, terms):
    """
    Wrap query terms in <mark> tags for display in a snippet.

    The snippet is escaped first, so anything in the document text is
    turned into safe HTML entities before any markup is added -- <mark>
    tags are built on top of that escaped text, never inserted into raw
    HTML. This keeps highlighting safe even though it isn't user input.
    """
    escaped = str(escape(snippet or ""))
    clean_terms = sorted({t for t in (terms or []) if t}, key=len, reverse=True)
    if not clean_terms:
        return Markup(escaped)

    pattern = re.compile(r"\b(" + "|".join(re.escape(t) for t in clean_terms) + r")\b", re.IGNORECASE)
    return Markup(pattern.sub(r"<mark>\1</mark>", escaped))


# Shown as clickable chips on the homepage. Deliberately a mix of exact
# titles and descriptive phrases, so the examples demonstrate that the
# engine matches article text and metadata, not just film titles.
EXAMPLE_QUERIES = [
    "Toy Story",
    "movie about a rat who cooks",
    "underwater adventure",
    "Pete Docter",
    "Day of the Dead music",
    "robot love story",
]


@app.route("/")
def home():
    return render_template(
        "index.html",
        examples=EXAMPLE_QUERIES,
        film_count=len(DOCUMENTS),
        index_error=INDEX_ERROR,
    )


@app.route("/search", endpoint="search")
def search_view():
    query = request.args.get("q", "").strip()
    if not query:
        # Don't crash on an empty query -- send the user back to the
        # homepage, which shows a short validation message.
        return redirect(url_for("home", error="empty_query"))

    genre = request.args.get("genre") or None
    source = request.args.get("source") or None

    if INDEX_ERROR:
        return render_template(
            "results.html",
            query=query,
            results=[],
            result_count=0,
            elapsed_ms=None,
            query_terms=[],
            genres=GENRES,
            sources=SOURCES,
            selected_genre=genre,
            selected_source=source,
            index_error=INDEX_ERROR,
        )

    start_time = time.perf_counter()
    results = search(
        query,
        DOCUMENTS,
        VECTORIZER,
        TFIDF_MATRIX,
        top_n=DEFAULT_RESULT_LIMIT,
        genre=genre,
        source=source,
    )
    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 1)

    # Log the search for analytics. This must never be able to break the
    # actual search response -- if SQLite logging fails for any reason
    # (locked file, disk issue, etc.), print it for developers and keep
    # serving the user's results.
    top_result_title = results[0]["title"] if results else None
    try:
        log_search(query, len(results), top_result_title, elapsed_ms)
    except Exception as exc:
        print(f"[analytics] failed to log search {query!r}: {exc}")

    # Same query-cleaning function used internally by the search engine,
    # reused here only to know which words to highlight in the snippets.
    query_terms = preprocess_text(query).split()

    return render_template(
        "results.html",
        query=query,
        results=results,
        result_count=len(results),
        elapsed_ms=elapsed_ms,
        query_terms=query_terms,
        genres=GENRES,
        sources=SOURCES,
        selected_genre=genre,
        selected_source=source,
        index_error=None,
    )


@app.route("/analytics")
def analytics():
    stats = {
        "total_searches": get_total_searches(),
        "zero_result_searches": get_zero_result_count(),
        "average_search_time_ms": get_average_search_time(),
    }
    return render_template(
        "analytics.html",
        stats=stats,
        most_searched_queries=get_most_searched_queries(limit=10),
        most_frequent_top_results=get_most_frequent_top_results(limit=10),
        recent_searches=get_recent_searches(limit=10),
    )


if __name__ == "__main__":
    app.run(debug=True)
