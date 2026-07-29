# PixarSearch: A Pixar Film Web Search and Information Retrieval System

## Quick Start: Clone and Run PixarSearch

This guide is for students who are new to GitHub, Git, Python virtual environments, and Flask.

### Step 1 — Check the Required Software

Make sure you have **Python 3**, **Git**, and **Visual Studio Code** installed.

Open PowerShell or the Visual Studio Code terminal and check:

```powershell
py --version
git --version
```

If both commands display version numbers, you can continue.

### Step 2 — Clone the GitHub Repository

**Cloning** means downloading a copy of the project from GitHub to your computer.

1. Open **Visual Studio Code**.
2. Select **Terminal > New Terminal**.
3. Navigate to the folder where you want to save the project.
4. Run:

```powershell
git clone YOUR_GITHUB_REPOSITORY_URL
```

5. Enter the downloaded project folder:

```powershell
cd pixarsearch
```

If your repository uses a different folder name, use:

```powershell
cd <repository-folder-name>
```

### Step 3 — Open the Project in Visual Studio Code

If needed, run:

```powershell
code .
```

If the project is already open in Visual Studio Code, skip this step.

### Step 4 — Create a Python Virtual Environment

A **virtual environment** keeps the Python packages used by PixarSearch separate from your other Python projects.

Run:

```powershell
py -3 -m venv venv
```

This creates a local `venv` folder.

> The `venv` folder is intentionally not stored in GitHub. Each student creates their own local virtual environment after cloning the repository.

### Step 5 — Activate the Virtual Environment

In Windows PowerShell, run:

```powershell
.\venv\Scripts\Activate.ps1
```

If activation succeeds, the terminal should look similar to:

```text
(venv) PS C:\...\pixarsearch>
```

### Step 6 — If PowerShell Blocks Activation

If you see an error similar to:

```text
running scripts is disabled on this system
```

run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then activate the environment again:

```powershell
.\venv\Scripts\Activate.ps1
```

`-Scope Process` means the temporary policy change applies only to the current PowerShell session.

### Step 7 — Install the Required Python Packages

Once `(venv)` appears in the terminal, run:

```powershell
pip install -r requirements.txt
```

`requirements.txt` contains the packages required by PixarSearch, including Flask, Requests, BeautifulSoup4, scikit-learn, and MarkupSafe.

### Step 8 — Optional: Regenerate the Search Dataset

The project already includes `data/pixar_documents.json`, so **you do not need to run the crawler to use PixarSearch**.

To re-crawl pixar.com:

```powershell
python crawler.py --force
```

This requires internet access. See section 9 before running it — the crawler will not overwrite the shipped dataset unless you pass `--force`, and there is a good reason for that.

### Step 9 — Run PixarSearch

Start the Flask application:

```powershell
python app.py
```

You should see something similar to:

```text
Running on http://127.0.0.1:5000
```

Open:

```text
http://127.0.0.1:5000/
```

### Step 10 — Test the Search Engine

Try:

- `Toy Story`
- `a chef in Paris`
- `films directed by Pete Docter`
- `Day of the Dead music`
- `cars racing`

Results should display ranked films with relevance scores, snippets, genres, directors, release years, runtimes, sources, and highlighted query terms.

### Step 11 — Open Search Analytics

After performing some searches, open:

```text
http://127.0.0.1:5000/analytics
```

The dashboard shows **Total Searches**, **Zero-Result Searches**, **Average Search Time**, **Most Searched Queries**, **Most Frequent Top Result**, and **Recent Searches**.

A fresh copy may initially have little or no analytics data. It will populate as searches are performed.

### Step 12 — Stop the Application

Return to the terminal running Flask and press:

```text
Ctrl + C
```

### Step 13 — Running PixarSearch Again Later

You do **not** need to clone the repository, recreate `venv`, or reinstall the dependencies every time.

Normally, you only need to:

```powershell
.\venv\Scripts\Activate.ps1
python app.py
```

Then open:

```text
http://127.0.0.1:5000/
```

If PowerShell blocks activation in a new terminal session, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

and activate `venv` again.

### Quick Command Summary

For the first setup:

```powershell
git clone YOUR_GITHUB_REPOSITORY_URL
cd pixarsearch
py -3 -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Then open:

```text
http://127.0.0.1:5000/
```

> **Remember:** Replace `YOUR_GITHUB_REPOSITORY_URL` with the actual repository URL before giving this README to students.

### Troubleshooting

| Problem                                      | Solution                                                                                                                          |
| -------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `py is not recognized`                       | Python may be missing or not correctly installed. Install Python 3, reopen the terminal, and try `py --version`.                  |
| `git is not recognized`                      | Git may be missing or unavailable in PATH. Install Git, reopen the terminal, and try `git --version`.                             |
| `running scripts is disabled on this system` | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate `venv` again.                                     |
| `ModuleNotFoundError`                        | Make sure `(venv)` appears in the terminal, then run `pip install -r requirements.txt`.                                           |
| `Import "sklearn..." could not be resolved`  | A Visual Studio Code warning, not a Python error. Select the right interpreter: `Ctrl+Shift+P` > "Python: Select Interpreter" > `.\venv\Scripts\python.exe`. |
| Port 5000 is already in use                  | Stop the other Flask/Python process or close the other PixarSearch terminal before starting another instance.                     |
| No results appear                            | Try another or broader query. PixarSearch searches a small 31-film corpus, so not every query will have a relevant result.        |

---

## 1. Project Overview

PixarSearch is a small, domain-specific search engine focused on the
Pixar Animation Studios feature film catalog. You type a query like
"a chef in Paris" and it returns ranked films, complete with a relevance
score, a highlighted text snippet, the film's genres, director, release
year and runtime, and a link to its page on pixar.com.

It is a student/educational project built to demonstrate — end to end —
how a classical (non-AI, non-semantic) search engine works: collecting
web pages, cleaning their text, building a searchable index, and ranking
results by relevance to a query.

## 2. Project Objectives

PixarSearch demonstrates the complete basic information-retrieval
pipeline:

```
Web Pages
   -> Crawl / Collect
   -> Extract
   -> Clean
   -> Index
   -> Search
   -> Rank
   -> Display Results
   -> Record Analytics
```

Every stage of that pipeline is implemented, testable, and small enough
for a student to read, run, and explain during a project defense.

## 3. Features

- Controlled web crawling of a fixed, hand-curated list of pixar.com
  film pages (not a general-purpose internet crawler)
- A 31-film Pixar corpus, stored as JSON
- Text preprocessing (lowercasing, punctuation stripping, stop-word
  removal), with digits preserved so years and numbered sequels stay
  searchable
- TF-IDF indexing using scikit-learn, over film text **and** metadata
  (genre, director, release year)
- Cosine-similarity ranking between the query and every indexed film
- Dynamic search results rendered by Flask (no hardcoded/placeholder
  data)
- Relevance scores shown as a percentage, plus a bar scaled against the
  top result
- Text snippets generated from each matching film's text
- Query terms highlighted in the snippets
- Genre filtering (Action, Adventure, Animation, Comedy, Drama, Family,
  Fantasy, Musical, Romance, Science Fiction, Sports, Superhero,
  Western) — a film can carry several genres at once, and matches if
  the selected genre appears anywhere in its list
- Clickable genre chips on every result, which re-run the same search
  filtered to that genre
- Source filtering (by originating domain)
- SQLite-backed search analytics (total searches, zero-result searches,
  average search time, most searched queries, most frequent top result,
  recent searches)
- Zero-result handling with a friendly message and suggested searches
- Empty-query handling (redirects back to the homepage instead of
  crashing)
- Responsive, light/dark interface written in plain CSS — no framework
  and no CDN
- **No functional dependency on JavaScript** — every feature works with
  scripting disabled

## 4. Technology Stack

Confirmed against `requirements.txt` and the actual imports in the code:

- **Python 3**
- **Flask** — web framework and routing
- **Requests** — HTTP fetching in `crawler.py`
- **BeautifulSoup4** — HTML parsing
- **scikit-learn** — `TfidfVectorizer` and `cosine_similarity`
- **SQLite** (Python's built-in `sqlite3` module) — search analytics
- **JSON** (Python's built-in `json` module) — film corpus storage
- **HTML5 / CSS3** — hand-written, self-contained stylesheet

No CSS framework, no ORM, no charting library, no JavaScript framework,
and no external search/AI service is used anywhere in the project. Every
interactive element — the search box, the genre and source filters, the
genre chips, pagination-free navigation — is a plain HTML form or link
handled by Flask on the server.

`static/js/script.js` is loaded by `base.html`, but it is deliberately
minimal: no feature of the site depends on it, and every page behaves
identically with JavaScript disabled. It exists as the place to add
client-side enhancements later, not because anything currently needs it.

## 5. Project Structure

```text
pixarsearch/
|
├── app.py                    # Flask app: routes, index build at startup, analytics logging
├── crawler.py                # Fetches the pixar.com film pages and builds the JSON corpus
├── preprocessing.py          # Shared text cleaning: lowercase, punctuation, stop words
├── indexer.py                # Loads the corpus and builds the TF-IDF index
├── search_engine.py          # Query transform, cosine similarity, ranking, snippets
├── database.py               # SQLite analytics: schema, logging, and reporting queries
├── requirements.txt
├── README.md                 # This file
├── SEARCH_EVALUATION.md      # Evaluation of real search results
│
├── data/
│   ├── pixar_documents.json  # The 31-film corpus
│   └── analytics.db          # SQLite database of search analytics (auto-created)
│
├── templates/
│   ├── base.html             # Shared layout (header, brand, nav, footer)
│   ├── index.html            # Homepage: hero search box + example searches
│   ├── results.html          # Ranked results, filters, snippets, highlighting
│   └── analytics.html        # Analytics dashboard
│
└── static/
    ├── css/style.css         # The entire interface, hand-written
    └── js/script.js          # Minimal; no feature depends on it
```

## 6. System Architecture

```text
Web Source (pixar.com)
    |
    v
crawler.py  (Requests + BeautifulSoup4)
    |
    v
data/pixar_documents.json
    |
    v
preprocessing.py  (clean + tokenize)
    |
    v
indexer.py  (TF-IDF Index, built at Flask startup)
    |
    v
User Query  (Flask /search route)
    |
    v
Query Vector  (same fitted vectorizer, .transform())
    |
    v
Cosine Similarity  (search_engine.py)
    |
    v
Ranked Results  (rank, score, snippet, genre, director, year, source)
    |
    v
Flask Web Interface  (results.html)
    |
    +----> SQLite Search Analytics (database.py -> data/analytics.db)
```

## 7. Search Pipeline (Explained)

1. **Crawling** — `crawler.py` fetches a fixed list of 31 pixar.com
   film pages. It does not follow links; it only visits URLs built from
   a hand-written list.
2. **HTML parsing / extraction** — BeautifulSoup4 parses each page,
   removes `<script>`/`<style>` tags, keeps only the text inside
   `<main>`, and drops site-wide boilerplate (footer legal links,
   "Official Trailer" captions, letter-spaced section headers).
3. **Cleaning** — whitespace is normalized, duplicate blocks are
   removed, and the text is saved to `data/pixar_documents.json`
   together with the film's hand-assigned metadata.
4. **Preprocessing** — before indexing (and later, before searching),
   `preprocessing.py` lowercases text, strips punctuation, and removes
   common English stop words (like "the," "and," "of"). Digits are
   deliberately kept.
5. **TF-IDF indexing** — `indexer.py` combines each film's title
   (repeated), its metadata (genre, director, year — also repeated),
   and its content into one string, cleans it, and fits a
   `TfidfVectorizer` over all 31 films.
6. **Query transformation** — when a user searches, the same cleaning
   function is applied to the query, and the _already-fitted_
   vectorizer's `.transform()` turns it into a vector in the same space
   as the films.
7. **Cosine similarity** — `search_engine.py` compares the query vector
   to every film vector and produces a similarity score from 0 to 1
   for each.
8. **Ranking** — films with a score of 0 are dropped, the rest are
   sorted highest-to-lowest, and the top results are returned.
9. **Snippets** — a short excerpt of each matching film is built
   around the first place a query word appears in its text.
10. **Filtering** — results can optionally be narrowed to one genre
    or one source before being returned.
11. **Analytics** — after a search completes, `database.py` logs the
    query, timestamp, result count, top result, and execution time to
    SQLite, so `/analytics` can report on real usage.

## 8. Installation Instructions (Windows PowerShell)

From the project root:

```powershell
py -3 -m venv venv
```

If PowerShell blocks activation with an execution-policy error:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then activate the virtual environment:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

## 9. Running the Crawler

The corpus (`data/pixar_documents.json`) is already included in this
project, so you do **not** need to run the crawler to use PixarSearch.

```powershell
python crawler.py
```

By default this **refuses to run** if the corpus file already exists,
and tells you so. That safeguard is deliberate. The shipped corpus is a
richer, manually extended version of what the crawler produces:
pixar.com film pages carry a marketing synopsis plus character and
setting blurbs — around 1,000 words of genuine, usable text per film —
while the shipped documents run substantially longer and cover
production history, technical achievements, box office, and critical
reception. Re-crawling therefore *replaces* the shipped corpus with
thinner content and will change every search result in
`SEARCH_EVALUATION.md`.

To crawl anyway:

```powershell
python crawler.py --force
```

To crawl into a separate file and compare, without touching the shipped
corpus:

```powershell
python crawler.py --out data/crawled.json
```

The crawl visits all 31 seed URLs with a 1.5-second delay between
requests and a descriptive `User-Agent`. It takes about a minute.

Two things worth knowing if you do run it:

- pixar.com's own page titles read "Monster's Inc." and
  "Monster's University" (their typo, not ours). The crawler reports
  the page faithfully rather than silently correcting it. This does not
  affect search: `preprocessing.py` strips apostrophes, so
  "Monster's Inc." and "Monsters, Inc." both reduce to `monsters inc`.
- Genre, director, release year, and runtime are **not** scraped. They
  are assigned by hand, one entry per seed URL in `SEED_URLS`, because
  they are not reliably present as machine-readable text on the pages.
  This is the same approach the project uses for any metadata a crawler
  cannot dependably extract.

## 10. Dataset

`data/pixar_documents.json` is a JSON array of film objects. Each object
contains exactly these fields:

| Field      | Meaning                                                             |
| ---------- | ------------------------------------------------------------------- |
| `id`       | Sequential integer ID                                               |
| `title`    | Film title                                                          |
| `url`      | Source URL on pixar.com                                             |
| `content`  | Cleaned film text used for indexing and snippets                    |
| `source`   | Originating domain (`pixar.com` for all current films)              |
| `year`     | Release year                                                        |
| `genre`    | **List** of genres — every film carries several                     |
| `director` | **List** of directors — some films have two or three                |
| `runtime`  | Runtime in minutes                                                  |

Note that `genre` and `director` are lists, not single strings. This is
the main structural difference from a one-category-per-document corpus,
and it is why the genre filter tests for membership in a list rather
than for equality.

## 11. Running PixarSearch

Start the Flask app:

```powershell
python app.py
```

Then open:

```
http://127.0.0.1:5000/
```

The TF-IDF index is built once, in memory, when the app starts (this is
fast because the corpus is small). The SQLite analytics database and
table are also created automatically at startup if they don't already
exist.

## 12. Using Search

Example queries you can try:

- `a chef in Paris`
- `films directed by Pete Docter`
- `family of superheroes`
- `Day of the Dead music`
- `cars racing`

You can also search for an exact film title (e.g. `Ratatouille`), a
release year (`1995`), a genre (`superhero`), a director (`Brad Bird`),
or a topic that appears in no title at all (e.g. `a chef in Paris`,
which finds Ratatouille even though neither "chef" nor "Paris" is in
any film's title).

## 13. Search Filters

On the results page, two optional filters are available:

- **Genre** — narrows results to one of the 13 genres (e.g. only
  "Musical"). Because each film carries several genres, a film matches
  if the selected genre appears anywhere in its genre list.
- **Source** — narrows results to one originating domain.

Both filters resubmit the same query as a normal GET request to
`/search` with an added `genre` or `source` parameter, so results stay
bookmarkable/shareable. The genre chips shown beneath each result are
shortcuts for the same thing.

## 14. Search Analytics

Visit:

```
http://127.0.0.1:5000/analytics
```

This page reads real data from `data/analytics.db` (SQLite) and shows:

- **Total Searches** — count of all valid (non-empty) searches performed
- **Zero-Result Searches** — how many of those returned no matches
- **Average Search Time** — mean `execution_time_ms` across all recorded
  searches, in milliseconds
- **Most Searched Queries** — most frequent queries, grouped
  case-insensitively (so "Coco," "coco," and "COCO" count as one query)
- **Most Frequent Top Result** — which films appear as the #1 result
  most often
- **Recent Searches** — the most recent searches (query, date/time,
  result count, top result, execution time), newest first

Analytics are recorded automatically after every real search — empty
queries are never logged, and refreshing the `/analytics` page itself
does not create new records.

## 15. TF-IDF Explanation

**Term Frequency (TF)** measures how often a word appears within one
document. If the page about Cars says "racing" many times, "racing"
gets a high TF score for that film.

**Inverse Document Frequency (IDF)** measures how _rare_ a word is
across the whole corpus. A word that shows up in almost every document
(like "Pixar" or "animation") gets a low IDF, because it doesn't help
tell films apart. A word that only shows up in a few documents (like
"superhero" or "Ratatouille") gets a high IDF.

**TF-IDF** multiplies these together. Common words that appear
everywhere get pulled down in importance, even if they're frequent in
one document, because they aren't useful for distinguishing that film
from the rest. Rare, specific words that show up a lot in one film but
rarely elsewhere get boosted, because they're a strong signal of what
that film is actually about.

## 16. Cosine Similarity Explanation

Every film (and every query) is turned into a vector — a list of
numbers, one per word in the vocabulary, based on that word's TF-IDF
weight. Cosine similarity measures the _angle_ between the query's
vector and each film's vector, producing a score from 0 (no shared
meaningful words) to 1 (identical word-weight pattern). A higher score
generally means more textual overlap with the query, not proof that the
result is correct.

**Important:** values like "16.3% match" shown in the UI are a
user-friendly percentage form of the cosine similarity score. They are
**not** a probability that the result is the right answer — they only
describe how much vocabulary the query and that film share. Because
every film document is several thousand characters long, even a perfect
single-word title match only scores around 16%. The percentages are
meaningful *relative to each other*, which is why the results page also
draws each bar scaled against the top result.

## 17. Difference from Simple Keyword Matching

A simple approach like `SELECT * FROM films WHERE title LIKE '%keyword%'`
can only find films whose _title_ literally contains the search word,
and it can't tell a strong match from a weak one — a film either matches
or it doesn't.

PixarSearch instead represents every film (title, metadata, and full
text) as a TF-IDF vector and ranks all films by similarity to the query
vector. This is why, for example, searching `a chef in Paris` finds
Ratatouille — neither "chef" nor "Paris" appears in any film title, but
both appear in Ratatouille's text, and TF-IDF/cosine similarity is able
to use that. A `LIKE '%chef%'` search against titles alone would have
returned nothing.

The same mechanism is what makes `films directed by Pete Docter` and
`1995` work, because `indexer.py` folds the director and year metadata
into the indexed text rather than treating them as separate database
columns.

## 18. Known Limitations

Documented honestly, based on the actual evaluation in
`SEARCH_EVALUATION.md`:

- The corpus is small — 31 films, all sourced from pixar.com. Search
  quality is limited by what's actually in that corpus.
- TF-IDF does not understand meaning the way a modern semantic/AI search
  system would — it only measures shared vocabulary.
- No stemming or lemmatization is implemented, and this causes a real,
  reproducible failure: searching `teenager` returns **zero** results
  even though two films are about adolescence, because their text uses
  "teenage," "thirteen-year-old," and "adolescents" instead. Likewise
  `adolescence` does not match a document containing only
  "adolescents."
- Sequels can outrank the film they follow. Searching
  `movies about talking toys` ranks Toy Story 5 above the 1995 original,
  because TF-IDF counts word frequency and has no concept of which entry
  in a franchise is canonical.
- No spelling correction — a misspelled title simply won't match.
- No semantic embeddings or machine learning ranking model is used.
- No personalization or user accounts.
- The crawler is intentionally small-scale and controlled (a fixed seed
  list, not a general-purpose internet crawler), so it cannot expand the
  corpus on its own.
- Genre, director, year, and runtime are assigned by hand in
  `SEED_URLS`, not extracted automatically.
- Rankings are based purely on textual similarity, not popularity,
  acclaim, or box office.

These are presented as reasonable, expected tradeoffs for a small
educational information-retrieval project — not as defects to be
ashamed of. Part of the point of the project is being able to explain
_why_ these limitations exist.

## 19. Future Improvements

Realistic next steps, none of which are currently implemented:

- A larger corpus: Pixar short films, and sources beyond pixar.com
- Stemming or lemmatization — the single highest-value fix, since it
  would resolve the one outright failure in the evaluation
- Spelling suggestions for queries with no matches
- Structured filters for release-year ranges and runtime
- Query expansion (e.g. automatically treating "teenager,"
  "adolescent," and "coming of age" as related)
- Semantic/embedding-based search to complement TF-IDF
- Boosting the original entry in a franchise over its sequels
- Result pagination for larger corpora
- Poster or still images alongside each result
- Further ranking improvements informed by ongoing evaluation

## 20. Evaluation Approach

See `SEARCH_EVALUATION.md` for the full evaluation: 12 real queries were
run against the live application, each documented with its actual top
results, relevance scores, and an honest Pass / Partial Pass / Fail
judgment — including one query that fails outright, and an explanation
of exactly why.
