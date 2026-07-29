"""
LakbaySearch web crawler.

Fetches a fixed, hand-curated list of Philippine tourism pages from
Wikipedia, extracts clean article text with BeautifulSoup4, and saves
the results to data/documents.json.

This is intentionally a small, controlled crawler (not a recursive
spider): it only visits the URLs listed in SEED_URLS below and does
not follow links. That keeps the crawl predictable, fast, and easy to
explain, which matters more than coverage for a classroom project.
"""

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
    "LakbaySearch-Student-Crawler/1.0 "
    "(Educational Philippine tourism search engine project; "
    "small controlled crawl, not for commercial use)"
)

REQUEST_TIMEOUT_SECONDS = 10
DELAY_BETWEEN_REQUESTS_SECONDS = 1.5

# Skip saving a page if it has fewer than this many words of body text.
MIN_CONTENT_WORDS = 40

# Keep documents to a reasonable size for a classroom search index.
MAX_CONTENT_CHARS = 4000

# File extensions that are never HTML pages; skip them outright.
BLOCKED_EXTENSIONS = (
    ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".zip",
    ".doc", ".docx", ".ppt", ".pptx", ".mp3", ".mp4", ".svg",
)

DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "documents.json")

# ---------------------------------------------------------------------------
# Seed URLs
#
# A controlled, manually curated list of Philippine tourism pages.
# Category is assigned manually per URL (simplest, most reliable approach
# for a small fixed corpus). All sources are Wikipedia articles, which
# share the same page structure and are explicitly allowed for general
# crawlers under https://en.wikipedia.org/robots.txt (only Special: pages
# and a few internal paths are disallowed).
# ---------------------------------------------------------------------------

WIKI = "https://en.wikipedia.org/wiki/"

SEED_URLS = [
    # Beaches
    {"url": WIKI + "Boracay", "category": "Beaches"},
    {"url": WIKI + "Panglao,_Bohol", "category": "Beaches"},
    {"url": WIKI + "El_Nido,_Palawan", "category": "Beaches"},
    {"url": WIKI + "Siargao", "category": "Beaches"},
    {"url": WIKI + "Pagudpud", "category": "Beaches"},
    {"url": WIKI + "Camotes_Islands", "category": "Beaches"},
    {"url": WIKI + "Puerto_Galera", "category": "Beaches"},
    {"url": WIKI + "Moalboal", "category": "Beaches"},

    # Mountains
    {"url": WIKI + "Mount_Apo", "category": "Mountains"},
    {"url": WIKI + "Mount_Pulag", "category": "Mountains"},
    {"url": WIKI + "Mayon_Volcano", "category": "Mountains"},
    {"url": WIKI + "Mount_Pinatubo", "category": "Mountains"},
    {"url": WIKI + "Mount_Banahaw", "category": "Mountains"},
    {"url": WIKI + "Taal_Volcano", "category": "Mountains"},

    # Historical Sites
    {"url": WIKI + "Intramuros", "category": "Historical Sites"},
    {"url": WIKI + "Vigan", "category": "Historical Sites"},
    {"url": WIKI + "Fort_Santiago", "category": "Historical Sites"},
    {"url": WIKI + "Corregidor", "category": "Historical Sites"},
    {"url": WIKI + "San_Agustin_Church_(Manila)", "category": "Historical Sites"},
    {"url": WIKI + "Paoay_Church", "category": "Historical Sites"},
    {"url": WIKI + "Barasoain_Church", "category": "Historical Sites"},

    # Cities
    {"url": WIKI + "Manila", "category": "Cities"},
    {"url": WIKI + "Cebu_City", "category": "Cities"},
    {"url": WIKI + "Davao_City", "category": "Cities"},
    {"url": WIKI + "Baguio", "category": "Cities"},
    {"url": WIKI + "Iloilo_City", "category": "Cities"},
    {"url": WIKI + "Zamboanga_City", "category": "Cities"},
    {"url": WIKI + "Tagaytay", "category": "Cities"},

    # Nature
    {"url": WIKI + "Chocolate_Hills", "category": "Nature"},
    {"url": WIKI + "Banaue_Rice_Terraces", "category": "Nature"},
    {"url": WIKI + "Hinatuan_Enchanted_River", "category": "Nature"},
    {"url": WIKI + "Puerto_Princesa_Subterranean_River_National_Park", "category": "Nature"},
    {"url": WIKI + "Tubbataha_Reefs_Natural_Park", "category": "Nature"},
    {"url": WIKI + "Kawasan_Falls", "category": "Nature"},
    {"url": WIKI + "Coron,_Palawan", "category": "Nature"},

    # Cultural Attractions
    {"url": WIKI + "Sinulog", "category": "Cultural Attractions"},
    {"url": WIKI + "Ati-Atihan_Festival", "category": "Cultural Attractions"},
    {"url": WIKI + "Kadayawan", "category": "Cultural Attractions"},
    {"url": WIKI + "Pahiyas_Festival", "category": "Cultural Attractions"},
    {"url": WIKI + "Moriones_Festival", "category": "Cultural Attractions"},
    {"url": WIKI + "Panagbenga", "category": "Cultural Attractions"},

    # Other (provinces / regions, broader overview pages)
    {"url": WIKI + "Palawan", "category": "Other"},
    {"url": WIKI + "Bohol", "category": "Other"},
    {"url": WIKI + "Batanes", "category": "Other"},
    {"url": WIKI + "Siquijor", "category": "Other"},
    {"url": WIKI + "Bicol_Region", "category": "Other"},
    {"url": WIKI + "Ilocos_Region", "category": "Other"},
]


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


def extract_article(html):
    """
    Parse a Wikipedia-style article page and return (title, heading, content).

    Works for any MediaWiki page (Wikipedia, Wikivoyage, ...) since they all
    render the article body inside <div class="mw-parser-output"> and the
    page title inside <h1 id="firstHeading">.
    """
    soup = BeautifulSoup(html, "html.parser")

    # Required behavior: remove scripts and styles before extracting text.
    for tag in soup(["script", "style"]):
        tag.decompose()

    # Remove inline citation markers like [1], [2] so they don't pollute content.
    for sup in soup.find_all("sup", class_="reference"):
        sup.decompose()

    title_tag = soup.find("h1", id="firstHeading")
    if title_tag:
        title = clean_text(title_tag.get_text())
    elif soup.title:
        title = clean_text(soup.title.get_text()).replace(" - Wikipedia", "")
    else:
        title = ""

    # Heading is kept as its own field (per the required document schema);
    # for these MediaWiki pages it matches the page title.
    heading = title

    # Current Wikipedia skins (Vector 2022) can emit more than one element
    # with the "mw-parser-output" class (e.g. a near-empty duplicate used
    # for page metadata), and wrap real paragraphs inside <section> tags
    # rather than making them direct children. Pick whichever matching div
    # actually has the most text, and search paragraphs recursively.
    candidate_divs = soup.find_all("div", class_="mw-parser-output")
    content_div = max(candidate_divs, key=lambda d: len(d.get_text())) if candidate_divs else None

    paragraphs = []
    if content_div:
        for p in content_div.find_all("p"):
            text = clean_text(p.get_text())
            if text:
                paragraphs.append(text)

    content = clean_text(" ".join(paragraphs))
    if len(content) > MAX_CONTENT_CHARS:
        content = content[:MAX_CONTENT_CHARS].rsplit(" ", 1)[0] + "..."

    return title, heading, content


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
        category = seed["category"]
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

        title, heading, content = extract_article(response.text)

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
            "heading": heading,
            "content": content,
            "source": urlparse(url).netloc,
            "category": category,
        })
        print(f"  OK ({word_count} words) [{category}]")
        next_id += 1

        time.sleep(DELAY_BETWEEN_REQUESTS_SECONDS)

    return documents, skipped


def save_documents(documents, path=DATA_PATH):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(documents, f, ensure_ascii=False, indent=2)


def print_summary(documents, skipped):
    print("\n" + "=" * 60)
    print("CRAWL SUMMARY")
    print("=" * 60)
    print(f"Seed URLs attempted: {len(SEED_URLS)}")
    print(f"Documents saved:     {len(documents)}")
    print(f"URLs skipped:        {len(skipped)}")

    if documents:
        categories = {}
        for doc in documents:
            categories[doc["category"]] = categories.get(doc["category"], 0) + 1
        print("\nCategory distribution:")
        for category, count in sorted(categories.items()):
            print(f"  {category:20s} {count}")

    if skipped:
        print("\nSkipped URLs:")
        for url, reason in skipped:
            print(f"  {url} -> {reason}")

    print(f"\nSaved to: {DATA_PATH}")
    print("=" * 60)


def main():
    documents, skipped = crawl()
    save_documents(documents)
    print_summary(documents, skipped)


if __name__ == "__main__":
    main()
