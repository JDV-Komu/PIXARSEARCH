"""
Search analytics persistence for PixarSearch, backed by SQLite.

This module only records and reports on searches -- it has no idea how
search or ranking works. app.py calls log_search() after search_engine.py
has already produced results; database.py never runs a search itself.

Every function opens its own short-lived connection. That is simpler to
reason about than sharing one long-lived connection across requests, and
is perfectly fine at the scale of a classroom demo (a handful of search
requests, not a production workload).
"""

import contextlib
import os
import sqlite3
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "analytics.db")


def _connect(path=DB_PATH):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database(path=DB_PATH):
    """Create the data/ folder, database file, and search_logs table if missing."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with contextlib.closing(_connect(path)) as conn:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS search_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query TEXT NOT NULL,
                    searched_at TEXT NOT NULL,
                    result_count INTEGER NOT NULL,
                    top_result TEXT,
                    execution_time_ms REAL NOT NULL
                )
                """
            )


def log_search(query, result_count, top_result, execution_time_ms, path=DB_PATH):
    """
    Record one completed search. Called only for non-empty queries that
    actually reached the search engine -- including zero-result searches.

    top_result should be None when there were no results; it is stored
    as SQL NULL.
    """
    searched_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with contextlib.closing(_connect(path)) as conn:
        with conn:
            conn.execute(
                """
                INSERT INTO search_logs (query, searched_at, result_count, top_result, execution_time_ms)
                VALUES (?, ?, ?, ?, ?)
                """,
                (query, searched_at, result_count, top_result, execution_time_ms),
            )


def get_total_searches(path=DB_PATH):
    with contextlib.closing(_connect(path)) as conn:
        row = conn.execute("SELECT COUNT(*) AS total FROM search_logs").fetchone()
        return row["total"]


def get_zero_result_count(path=DB_PATH):
    with contextlib.closing(_connect(path)) as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS zero_count FROM search_logs WHERE result_count = 0"
        ).fetchone()
        return row["zero_count"]


def get_average_search_time(path=DB_PATH):
    """Average execution_time_ms across all recorded searches, or None if there are none yet."""
    with contextlib.closing(_connect(path)) as conn:
        row = conn.execute("SELECT AVG(execution_time_ms) AS avg_time FROM search_logs").fetchone()
        avg_time = row["avg_time"]
        return round(avg_time, 1) if avg_time is not None else None


def get_most_searched_queries(limit=10, path=DB_PATH):
    """
    Most frequently searched queries, grouped case-insensitively (and
    ignoring leading/trailing spaces) so "Ratatouille", "ratatouille",
    and "RATATOUILLE" count as the same search. MIN(query) picks one
    example of how it was actually typed, just to display something
    readable.
    """
    with contextlib.closing(_connect(path)) as conn:
        rows = conn.execute(
            """
            SELECT MIN(query) AS query, COUNT(*) AS search_count
            FROM search_logs
            GROUP BY LOWER(TRIM(query))
            ORDER BY search_count DESC, query ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_most_frequent_top_results(limit=10, path=DB_PATH):
    """Films that most often appeared as the #1 result. Empty/NULL top results are excluded."""
    with contextlib.closing(_connect(path)) as conn:
        rows = conn.execute(
            """
            SELECT top_result, COUNT(*) AS times_top
            FROM search_logs
            WHERE top_result IS NOT NULL AND TRIM(top_result) != ''
            GROUP BY top_result
            ORDER BY times_top DESC, top_result ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_recent_searches(limit=10, path=DB_PATH):
    """Most recent searches, newest first."""
    with contextlib.closing(_connect(path)) as conn:
        rows = conn.execute(
            """
            SELECT query, searched_at, result_count, top_result, execution_time_ms
            FROM search_logs
            ORDER BY searched_at DESC, id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


if __name__ == "__main__":
    # Read-only inspection of the real database: python database.py
    #
    # This intentionally does NOT insert fake log_search() rows here --
    # doing so against the default data/analytics.db would mix made-up
    # entries into the real search history shown on the /analytics page.
    # To generate real analytics data, perform actual searches through
    # the running Flask app (visit /search?q=...).
    initialize_database()
    print(f"Database file: {DB_PATH}")
    print("Total searches:", get_total_searches())
    print("Zero-result searches:", get_zero_result_count())
    print("Average search time (ms):", get_average_search_time())
    print("Most searched queries:", get_most_searched_queries())
    print("Most frequent top results:", get_most_frequent_top_results())
    print("Recent searches:", get_recent_searches())
