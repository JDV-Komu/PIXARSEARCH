"""
PixarSearch web crawler.

Fetches a fixed, hand-curated list of Pixar feature-film pages from
pixar.com, extracts clean page text with BeautifulSoup4, and saves the
results to data/pixar_documents.json.

This is intentionally a small, controlled crawler (not a recursive
spider): it only visits the URLs listed in SEED_URLS below and does
not follow links. That keeps the crawl predictable, fast, and easy to
explain, which matters more than coverage for a classroom project.

IMPORTANT: the corpus shipped with this project is a richer, manually
extended version of what this crawler produces. pixar.com film pages
carry a short marketing synopsis plus character and setting blurbs,
which is real, usable text but much shorter than the shipped documents.
Re-crawling therefore *replaces* the shipped corpus with thinner
content, so the crawler refuses to overwrite an existing file unless
--force is passed. See README section 9.
"""

import argparse
import json
import os
import time
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Descriptive User-Agent identifying this as a small student project.
USER_AGENT = (
    "PixarSearch-Student-Crawler/1.0 "
    "(Educational Pixar film search engine project; "
    "small controlled crawl, not for commercial use)"
)

REQUEST_TIMEOUT_SECONDS = 10
DELAY_BETWEEN_REQUESTS_SECONDS = 1.5

# Skip saving a page if it has fewer than this many words of body text.
MIN_CONTENT_WORDS = 40

# Keep documents to a reasonable size for a classroom search index.
MAX_CONTENT_CHARS = 6000

# File extensions that are never HTML pages; skip them outright.
BLOCKED_EXTENSIONS = (
    ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".zip",
    ".doc", ".docx", ".ppt", ".pptx", ".mp3", ".mp4", ".svg",
)

DATA_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "data", "pixar_documents.json"
)

# ---------------------------------------------------------------------------
# Seed URLs
#
# A controlled, manually curated list of Pixar feature films, one page
# per film on the official studio site. Every seed also carries its
# film metadata -- genre, release year, director(s), and runtime --
# because that information is not reliably present as machine-readable
# text on the pages themselves. Assigning it by hand per URL is the
# simplest, most reliable approach for a small fixed corpus, and it is
# what makes genre filtering possible later.
#
# pixar.com/robots.txt permits crawling of these film pages; only a few
# internal Squarespace paths (/config, /api, search endpoints) are
# disallowed, and none of those are visited here.
# ---------------------------------------------------------------------------

PIXAR = "https://www.pixar.com/"

SEED_URLS = [
    # 1990s
    {"url": PIXAR + "toy-story",
     "genre": ["Animation", "Adventure", "Comedy", "Family"],
     "year": 1995, "director": ["John Lasseter"], "runtime": 81},
    {"url": PIXAR + "a-bugs-life",
     "genre": ["Animation", "Adventure", "Comedy", "Family"],
     "year": 1998, "director": ["John Lasseter", "Andrew Stanton"], "runtime": 95},
    {"url": PIXAR + "toy-story-2",
     "genre": ["Animation", "Adventure", "Comedy", "Family"],
     "year": 1999, "director": ["John Lasseter"], "runtime": 92},

    # 2000s
    {"url": PIXAR + "monsters-inc",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Fantasy"],
     "year": 2001, "director": ["Pete Docter"], "runtime": 92},
    {"url": PIXAR + "finding-nemo",
     "genre": ["Animation", "Adventure", "Comedy", "Family"],
     "year": 2003, "director": ["Andrew Stanton"], "runtime": 100},
    {"url": PIXAR + "the-incredibles",
     "genre": ["Animation", "Action", "Adventure", "Family", "Superhero"],
     "year": 2004, "director": ["Brad Bird"], "runtime": 115},
    {"url": PIXAR + "cars",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Sports"],
     "year": 2006, "director": ["John Lasseter"], "runtime": 117},
    {"url": PIXAR + "ratatouille",
     "genre": ["Animation", "Adventure", "Comedy", "Family"],
     "year": 2007, "director": ["Brad Bird"], "runtime": 111},
    {"url": PIXAR + "wall-e",
     "genre": ["Animation", "Adventure", "Family", "Science Fiction", "Romance"],
     "year": 2008, "director": ["Andrew Stanton"], "runtime": 98},
    # Note: Up's page really does live at /upfilm on pixar.com, not /up.
    {"url": PIXAR + "upfilm",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Drama"],
     "year": 2009, "director": ["Pete Docter"], "runtime": 96},

    # 2010s
    {"url": PIXAR + "toy-story-3",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Drama"],
     "year": 2010, "director": ["Lee Unkrich"], "runtime": 103},
    {"url": PIXAR + "cars-2",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Action"],
     "year": 2011, "director": ["John Lasseter"], "runtime": 106},
    {"url": PIXAR + "brave",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Fantasy"],
     "year": 2012, "director": ["Mark Andrews", "Brenda Chapman"], "runtime": 93},
    {"url": PIXAR + "monsters-university",
     "genre": ["Animation", "Adventure", "Comedy", "Family"],
     "year": 2013, "director": ["Dan Scanlon"], "runtime": 104},
    {"url": PIXAR + "inside-out",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Drama"],
     "year": 2015, "director": ["Pete Docter"], "runtime": 95},
    {"url": PIXAR + "the-good-dinosaur",
     "genre": ["Animation", "Adventure", "Family", "Drama", "Western"],
     "year": 2015, "director": ["Peter Sohn"], "runtime": 93},
    {"url": PIXAR + "finding-dory",
     "genre": ["Animation", "Adventure", "Comedy", "Family"],
     "year": 2016, "director": ["Andrew Stanton"], "runtime": 97},
    {"url": PIXAR + "cars-3",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Sports"],
     "year": 2017, "director": ["Brian Fee"], "runtime": 102},
    {"url": PIXAR + "coco",
     "genre": ["Animation", "Adventure", "Family", "Fantasy", "Musical"],
     "year": 2017, "director": ["Lee Unkrich"], "runtime": 105},
    {"url": PIXAR + "incredibles-2",
     "genre": ["Animation", "Action", "Adventure", "Family", "Superhero"],
     "year": 2018, "director": ["Brad Bird"], "runtime": 118},
    {"url": PIXAR + "toy-story-4",
     "genre": ["Animation", "Adventure", "Comedy", "Family"],
     "year": 2019, "director": ["Josh Cooley"], "runtime": 100},

    # 2020s
    {"url": PIXAR + "onward",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Fantasy"],
     "year": 2020, "director": ["Dan Scanlon"], "runtime": 102},
    {"url": PIXAR + "soul",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Fantasy", "Drama"],
     "year": 2020, "director": ["Pete Docter"], "runtime": 100},
    {"url": PIXAR + "luca",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Fantasy"],
     "year": 2021, "director": ["Enrico Casarosa"], "runtime": 95},
    {"url": PIXAR + "turning-red",
     "genre": ["Animation", "Comedy", "Family", "Fantasy"],
     "year": 2022, "director": ["Domee Shi"], "runtime": 100},
    {"url": PIXAR + "lightyear",
     "genre": ["Animation", "Action", "Adventure", "Family", "Science Fiction"],
     "year": 2022, "director": ["Angus MacLane"], "runtime": 105},
    {"url": PIXAR + "elemental",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Fantasy", "Romance"],
     "year": 2023, "director": ["Peter Sohn"], "runtime": 101},
    {"url": PIXAR + "inside-out-2",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Drama"],
     "year": 2024, "director": ["Kelsey Mann"], "runtime": 96},
    {"url": PIXAR + "elio",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Science Fiction"],
     "year": 2025, "director": ["Madeline Sharafian", "Domee Shi", "Adrian Molina"], "runtime": 98},
    {"url": PIXAR + "hoppers",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Science Fiction"],
     "year": 2026, "director": ["Daniel Chong"], "runtime": 104},
    {"url": PIXAR + "toy-story-5",
     "genre": ["Animation", "Adventure", "Comedy", "Family", "Drama"],
     "year": 2026, "director": ["Andrew Stanton", "Kenna Harris"], "runtime": 102},
]

# Boilerplate that appears on every pixar.com page (navigation, footer,
# cookie/legal links). Dropping these keeps the corpus from being full
# of terms that carry no information about any particular film.
BOILERPLATE_PHRASES = (
    "sign up for the latest",
    "terms of use",
    "privacy policy",
    "your us state privacy rights",
    "children's online privacy policy",
    "interest-based ads",
    "do not sell",
    "cookies settings",
    "all rights reserved",
)

# Section labels and video captions that carry no film-specific meaning.
# Matched against the whole block, not as substrings, so a sentence that
# happens to contain "trailer" is still kept.
BOILERPLATE_LABELS = (
    "trailer", "trailers", "trailers & clips", "clip", "clips",
    "teaser", "teaser trailer", "official trailer",
    "watch", "menu", "shop", "more",
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def clean_text(text):
    """Collapse all whitespace (newlines, tabs, repeated spaces) to single spaces."""
    return " ".join(text.split())


def is_probably_non_html(url):
    """Skip obvious non-HTML resources (PDFs, images, archives, etc.)."""
    path = urlparse(url).path.lower()
    return path.endswith(BLOCKED_EXTENSIONS)


def is_boilerplate(text):
    """True for site-wide navigation/footer text that is not about the film."""
    lowered = text.lower()

    if any(phrase in lowered for phrase in BOILERPLATE_PHRASES):
        return True

    # Strip surrounding quotes/punctuation before comparing, since these
    # labels are often rendered as “Official Trailer 2” or "Teaser".
    label = lowered.strip(" “”\"'-–—0123456789")
    if label in BOILERPLATE_LABELS:
        return True

    # Pixar's section headers are letter-spaced with real spaces
    # ("T H E  C H A R A C T E R S"), which would otherwise enter the
    # corpus as a run of meaningless one-letter tokens.
    letters = text.replace(" ", "")
    return len(letters) > 3 and all(len(word) == 1 for word in text.split())


def extract_article(html):
    """
    Parse a pixar.com film page and return (title, content).

    pixar.com is a Squarespace site: the film title is in <title> (as
    "Toy Story - Pixar Animation Studios") and the real text lives
    inside <main> as a mix of headings and paragraphs -- the synopsis
    first, then per-character and setting blurbs. Everything outside
    <main> is site chrome and is ignored.
    """
    soup = BeautifulSoup(html, "html.parser")

    # Required behavior: remove scripts and styles before extracting text.
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    if soup.title:
        # The em dash separator is a literal character on these pages.
        title = clean_text(soup.title.get_text())
        for suffix in (" — Pixar Animation Studios", " - Pixar Animation Studios"):
            if title.endswith(suffix):
                title = title[: -len(suffix)]
                break
    else:
        title = ""

    # Fall back to the whole body if the page has no <main>, so a layout
    # change degrades to "noisier text" rather than "no text at all".
    content_root = soup.find("main") or soup.body

    blocks = []
    if content_root:
        for element in content_root.find_all(["h1", "h2", "h3", "p", "li"]):
            text = clean_text(element.get_text())
            # Single words and stray labels are almost always UI chrome
            # ("Watch", "Menu"); character names are kept because their
            # description paragraph follows immediately after.
            if not text or is_boilerplate(text):
                continue
            blocks.append(text)

    # The same blurb is sometimes rendered twice (once per breakpoint) in
    # responsive Squarespace layouts, so drop repeats while keeping order.
    seen_blocks = set()
    unique_blocks = []
    for block in blocks:
        if block not in seen_blocks:
            seen_blocks.add(block)
            unique_blocks.append(block)

    content = clean_text(" ".join(unique_blocks))
    if len(content) > MAX_CONTENT_CHARS:
        content = content[:MAX_CONTENT_CHARS].rsplit(" ", 1)[0] + "..."

    return title, content


# ---------------------------------------------------------------------------
# Crawl
# ---------------------------------------------------------------------------

def crawl():
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    documents = []
    seen_urls = set()
    skipped = []  # list of (url, reason)
    next_id = 1

    total = len(SEED_URLS)
    for i, seed in enumerate(SEED_URLS, start=1):
        url = seed["url"]
        genre = seed["genre"]
        print(f"[{i}/{total}] Fetching: {url}")

        if url in seen_urls:
            print("  SKIPPED (duplicate URL)")
            skipped.append((url, "duplicate URL"))
            continue
        seen_urls.add(url)

        if is_probably_non_html(url):
            print("  SKIPPED (non-HTML resource)")
            skipped.append((url, "non-HTML resource"))
            continue

        try:
            response = session.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
        except requests.exceptions.RequestException as exc:
            print(f"  SKIPPED (request failed: {exc})")
            skipped.append((url, f"request failed: {exc}"))
            time.sleep(DELAY_BETWEEN_REQUESTS_SECONDS)
            continue

        if response.status_code != 200:
            print(f"  SKIPPED (HTTP {response.status_code})")
            skipped.append((url, f"HTTP {response.status_code}"))
            time.sleep(DELAY_BETWEEN_REQUESTS_SECONDS)
            continue

        content_type = response.headers.get("Content-Type", "")
        if "text/html" not in content_type:
            print(f"  SKIPPED (non-HTML content-type: {content_type})")
            skipped.append((url, f"non-HTML content-type: {content_type}"))
            time.sleep(DELAY_BETWEEN_REQUESTS_SECONDS)
            continue

        title, content = extract_article(response.text)

        word_count = len(content.split())
        if word_count < MIN_CONTENT_WORDS:
            print(f"  SKIPPED (too little useful text: {word_count} words)")
            skipped.append((url, "too little useful text"))
            time.sleep(DELAY_BETWEEN_REQUESTS_SECONDS)
            continue

        documents.append({
            "id": next_id,
            "title": title,
            "url": url,
            "content": content,
            "source": urlparse(url).netloc.replace("www.", ""),
            "year": seed["year"],
            "genre": genre,
            "director": seed["director"],
            "runtime": seed["runtime"],
        })
        print(f"  OK ({word_count} words) [{', '.join(genre)}]")
        next_id += 1

        time.sleep(DELAY_BETWEEN_REQUESTS_SECONDS)

    return documents, skipped


def save_documents(documents, path=DATA_PATH):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(documents, f, ensure_ascii=False, indent=2)


def print_summary(documents, skipped, path=DATA_PATH):
    print("\n" + "=" * 60)
    print("CRAWL SUMMARY")
    print("=" * 60)
    print(f"Seed URLs attempted: {len(SEED_URLS)}")
    print(f"Films saved:         {len(documents)}")
    print(f"URLs skipped:        {len(skipped)}")

    if documents:
        genres = {}
        for doc in documents:
            for genre in doc["genre"]:
                genres[genre] = genres.get(genre, 0) + 1
        print("\nGenre distribution (films carry several genres each):")
        for genre, count in sorted(genres.items()):
            print(f"  {genre:20s} {count}")

    if skipped:
        print("\nSkipped URLs:")
        for url, reason in skipped:
            print(f"  {url} -> {reason}")

    print(f"\nSaved to: {path}")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(description="Crawl pixar.com film pages into a JSON corpus.")
    parser.add_argument(
        "--out",
        default=DATA_PATH,
        help="Where to write the corpus (default: data/pixar_documents.json).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite the output file if it already exists.",
    )
    args = parser.parse_args()

    # The shipped corpus is hand-extended and better than a fresh crawl,
    # so overwriting it has to be a deliberate choice, not an accident.
    if os.path.exists(args.out) and not args.force:
        print(f"ERROR: '{args.out}' already exists.")
        print("Re-crawling replaces it with the shorter text available on pixar.com.")
        print("Pass --force to overwrite it, or --out PATH to write somewhere else.")
        raise SystemExit(1)

    documents, skipped = crawl()
    save_documents(documents, args.out)
    print_summary(documents, skipped, args.out)


if __name__ == "__main__":
    main()
