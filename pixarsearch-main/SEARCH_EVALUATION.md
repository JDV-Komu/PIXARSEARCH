# PixarSearch — Search Evaluation

This document evaluates the actual, currently-running PixarSearch search
engine. Every result below was captured by sending real HTTP requests to
the live Flask application (`GET /search?q=...`) against the real
31-film corpus in `data/pixar_documents.json` — nothing here is invented
or predicted in advance. Relevance scores are the `relevance_percent`
values (cosine similarity × 100) actually returned by
`search_engine.py`.

This is a small, educational, keyword/vector-based search engine over a
31-film corpus. It is evaluated here as exactly that — not as a
benchmark against a commercial search engine.

---

## Query 1: "movies about talking toys"

**Search intent:** Find the films about toys that are alive.

**Expected relevant result(s):** The Toy Story films, ideally with the
1995 original ranked highly.

**Top 3 actual results:**
| Rank | Title | Year | Score |
|---|---|---|---|
| 1 | Toy Story 5 | 2026 | 14.1% |
| 2 | Toy Story 3 | 2010 | 11.6% |
| 3 | Toy Story 4 | 2019 | 9.5% |

**Evaluation:** All three results are from the correct franchise, and no
unrelated film appears in the top 3 — the engine has clearly identified
the right subject. The ordering is the interesting part: the original
1995 Toy Story is ranked below its own sequels. This is not a bug. The
later films' documents discuss the franchise as a whole, so words like
"toy," "toys," and "Woody" appear at higher frequency in them, while
the 1995 document spends much of its length on production history,
rendering technology, and box office. TF-IDF has no concept of which
film is the canonical or "most important" answer — it counts words.

**Verdict: Partial Pass.** The correct franchise is retrieved cleanly,
but a human would expect the original film first.

---

## Query 2: "a chef in Paris"

**Search intent:** Find the Pixar film set in a Paris restaurant.

**Expected relevant result(s):** Ratatouille.

**Top 3 actual results:**
| Rank | Title | Year | Score |
|---|---|---|---|
| 1 | Ratatouille | 2007 | 16.3% |
| 2 | Cars 2 | 2011 | 3.0% |
| 3 | Toy Story | 1995 | 2.8% |

**Evaluation:** A strong result. Neither "chef" nor "Paris" appears in
any film title — the match comes entirely from Ratatouille's body text,
and the score gap is dramatic (16.3% versus 3.0%, more than five times
the runner-up). Cars 2 appears only because it also visits European
cities, and Toy Story because of incidental vocabulary overlap; both
are correctly given very low scores.

**Verdict: Pass.**

---

## Query 3: "films directed by Pete Docter"

**Search intent:** Find every film Pete Docter directed.

**Expected relevant result(s):** Monsters, Inc.; Up; Inside Out; Soul.

**Top 3 actual results:**
| Rank | Title | Year | Score |
|---|---|---|---|
| 1 | Up | 2009 | 13.7% |
| 2 | Monsters, Inc. | 2001 | 13.2% |
| 3 | Inside Out | 2015 | 13.0% |

**Evaluation:** The top three are all genuinely Pete Docter films, with
Soul at rank 4. This works because `indexer.py` folds the `director`,
`genre`, and `year` metadata fields into each film's indexed text
(twice, so they are not drowned out by the much longer content field) —
without that, a director's name mentioned once in a 4,000-character
document would be nearly invisible to term frequency.

**Verdict: Pass.**

---

## Query 4: "family of superheroes"

**Search intent:** Find the Incredibles films.

**Expected relevant result(s):** The Incredibles and Incredibles 2.

**Top 3 actual results:**
| Rank | Title | Year | Score |
|---|---|---|---|
| 1 | Incredibles 2 | 2018 | 11.0% |
| 2 | The Incredibles | 2004 | 6.0% |
| 3 | Coco | 2017 | 2.1% |

**Evaluation:** Both Incredibles films occupy the top two positions,
well clear of everything else. "Superhero" is a genre carried by only
those two films out of 31, giving it a very high IDF, which is what
separates them so cleanly. Coco's third-place appearance comes from the
word "family," which is both a genre on every film and a common word in
Coco's text — and its 2.1% score correctly signals a weak match.

**Verdict: Pass.**

---

## Query 5: "Day of the Dead music"

**Search intent:** Find the film built around Día de los Muertos.

**Expected relevant result(s):** Coco.

**Top 3 actual results:**
| Rank | Title | Year | Score |
|---|---|---|---|
| 1 | Coco | 2017 | 13.7% |
| 2 | Soul | 2020 | 4.5% |
| 3 | Onward | 2020 | 3.7% |

**Evaluation:** Coco ranks first by a factor of three. Soul is a
defensible second — it is also a film about music and about an
afterlife — and Onward likewise involves the dead. The engine has no
idea these are thematically related; it is matching on "music" and
"dead," which happens to produce a genuinely sensible ranking here.

**Verdict: Pass.**

---

## Query 6: "Ratatouille" (exact title)

**Search intent:** Find one specific film by name.

**Expected relevant result(s):** Ratatouille.

**Top result:**
| Rank | Title | Year | Score |
|---|---|---|---|
| 1 | Ratatouille | 2007 | 15.8% |

Only one result was returned. Every other film scored exactly 0
similarity, so the ranking function excluded them rather than padding
the list with unrelated titles.

**Evaluation:** Exactly the right behaviour: a unique title matches one
and only one document. Worth noting for a defense is that the score is
only 15.8%, not something near 100%. A single query term can only ever
account for a small share of a 4,000-character document's vector, so
even a perfect, unambiguous match produces a modest cosine similarity.
This is why the percentage must be read as a *relative* ranking signal.

**Verdict: Pass.**

---

## Query 7: "1995" (release year)

**Search intent:** Find films from a particular year.

**Expected relevant result(s):** Toy Story.

**Top 2 actual results:**
| Rank | Title | Year | Score |
|---|---|---|---|
| 1 | Toy Story | 1995 | 19.1% |
| 2 | Lightyear | 2022 | 5.0% |

**Evaluation:** Toy Story ranks first because 1995 is its indexed
release year. Lightyear appears second because its text repeatedly
references 1995 (it is framed as the in-universe film Andy saw that
year) — a false positive by intent, but a correct one by vocabulary,
and it is scored roughly four times lower. `preprocessing.py`
deliberately keeps digits rather than stripping them as punctuation,
which is what makes year queries work at all.

**Verdict: Pass.**

---

## Query 8: "cars racing"

**Search intent:** Find the racing films.

**Expected relevant result(s):** Cars, Cars 2, Cars 3.

**Top 4 actual results:**
| Rank | Title | Year | Score |
|---|---|---|---|
| 1 | Cars 3 | 2017 | 31.1% |
| 2 | Cars | 2006 | 25.4% |
| 3 | Cars 2 | 2011 | 18.4% |
| 4 | Lightyear | 2022 | 2.9% |

**Evaluation:** The strongest scores observed anywhere in this
evaluation. All three Cars films are retrieved, in a tight cluster, an
order of magnitude above the next result. Both query terms are
distinctive and both appear heavily in exactly those three documents.

**Verdict: Pass.**

---

## Query 9: "teenager"

**Search intent:** Find the film about a thirteen-year-old going
through adolescence — Turning Red.

**Expected relevant result(s):** Turning Red, and arguably Inside Out 2.

**Actual result:** Zero results. The no-results page was displayed.

**Evaluation:** This is a genuine failure, and an instructive one. Both
Turning Red and Inside Out 2 are films about adolescence, but neither
document contains the word "teenager". Turning Red uses "teenage,"
"thirteen-year-old," "adolescent," and "adolescence"; Inside Out 2 uses
"thirteen" and "adolescents." TF-IDF matches literal terms, so with no
stemming and no synonym expansion "teenager" is simply not in the
vocabulary and every similarity score is 0.

The follow-up queries make the point sharper still. Searching
`thirteen-year-old` returns Turning Red first (7.9%). Searching
`adolescence` returns Turning Red (4.7%) and Inside Out (4.5%) — but
**not** Inside Out 2, whose text only ever uses the plural
"adolescents." Singular and plural are separate terms in the index, so
a one-character difference is enough to make a relevant film
unreachable.

**Verdict: Fail.** This is the clearest single illustration in this
project of what a purely lexical retrieval model cannot do, and it is
exactly what stemming or lemmatisation would fix.

---

## Query 10: "zxqwvnbplk123456" (nonsense / zero-result query)

**Search intent:** N/A — intentionally meaningless input, used to test
zero-result handling.

**Expected relevant result(s):** None.

**Actual result:** Zero results, and the friendly "No films matched"
page with suggested example searches.

**Evaluation:** The random string shares no vocabulary with any indexed
document, so every cosine similarity is exactly 0, and
`search_engine.py` correctly excludes all zero-score matches rather
than returning arbitrary low-quality results. No error, no empty page.

**Verdict: Pass.**

---

## Query 11: "the and of" (query made entirely of stop words)

**Search intent:** N/A — tests what happens when preprocessing removes
every term in the query.

**Actual result:** Zero results, no error.

**Evaluation:** `preprocess_text()` strips all three words as stop
words, leaving an empty string. `search()` detects this before touching
the vectorizer and returns an empty list, rather than calling
`transform()` on an empty document — which would produce an all-zero
vector and a division warning inside scikit-learn.

**Verdict: Pass.**

---

## Query 12: "adventure" with the Genre filter set to "Musical"

**Search intent:** Test that filtering narrows results correctly.

**Unfiltered top 3:** Up (4.5%), Coco (4.5%), Cars (4.3%) — 10 results.

**Filtered result:**
| Rank | Title | Year | Score |
|---|---|---|---|
| 1 | Coco | 2017 | 4.5% |

**Evaluation:** Coco is the only film in the corpus carrying the
"Musical" genre, so the filter correctly reduces 10 results to 1
while leaving the score unchanged — filtering removes documents, it
does not re-rank or re-score them. Because each film carries several
genres at once, the filter matches when the selected genre appears
anywhere in a film's genre list, not by exact equality.

**Verdict: Pass.**

---

## Evaluation Summary

- **Queries tested:** 12
- **Pass:** 10 (a chef in Paris; films directed by Pete Docter; family
  of superheroes; Day of the Dead music; Ratatouille; 1995; cars
  racing; zxqwvnbplk123456; the and of; genre filter)
- **Partial Pass:** 1 (movies about talking toys)
- **Fail:** 1 (teenager)

### General observations

- The engine performs strongly when the query's key terms are
  distinctive within the corpus (e.g. "Ratatouille," "racing," "Pete
  Docter," "superheroes"). These queries produced clean,
  correctly-ordered, highly relevant results with large score gaps
  between the right answer and everything else.
- The engine performs weakest when the user's vocabulary differs from
  the corpus's vocabulary. Query 9 ("teenager") returns nothing at all
  even though two films are squarely about that subject, purely because
  the documents use a different word.
- Folding the `genre`, `director`, and `year` metadata into the indexed
  text is what makes Queries 3, 4, and 7 work. An index built on title
  and content alone would not answer any of them well.
- Absolute scores are much lower than in a title-only search engine —
  even a perfect single-word title match scores about 16%. Every film
  document is several thousand characters long, so no single query term
  can dominate the vector. The scores remain useful as a *relative*
  signal: in every query above, the score gap between a strong and a
  weak match was large and visible.
- Zero-result handling works correctly in all three ways it can be
  triggered: nonsense input, an all-stop-word query, and a real word
  that is genuinely absent from the corpus.

### Strengths

- Retrieves films based on shared vocabulary anywhere in the article
  body, not just the title (Queries 2, 5, 8).
- Answers metadata questions — director, genre, release year — through
  the same single TF-IDF index, with no special-case code (Queries 3,
  4, 7).
- Ranks distinctive, low-frequency terms very effectively (Query 8).
- Filtering composes correctly with ranking without distorting scores
  (Query 12).
- Handles all three classes of empty result without errors or
  irrelevant fallback content (Queries 9, 10, 11).

### Weaknesses

- No stemming or lemmatisation, so "teenager" does not match "teenage,"
  and "adolescence" does not match "adolescents" — singular and plural
  are entirely separate terms in the index.
- No synonym or query expansion, which is the direct cause of the one
  outright failure.
- No concept of which film in a franchise is canonical, so sequels can
  outrank the original when their text mentions shared terms more often
  (Query 1).
- No spelling correction — a misspelled title returns nothing.
- Rankings reflect textual similarity only, not popularity, acclaim, or
  release order.

### Conclusion

PixarSearch successfully demonstrates the complete classical
information retrieval pipeline — crawling, text preprocessing, TF-IDF
vectorization, cosine-similarity ranking, filtering, and analytics — and
returns results a human would judge genuinely relevant on 10 of 12 test
queries. The one Partial Pass and the one Fail are not implementation
bugs; they are honest, reproducible demonstrations of what
keyword/vector-based retrieval can and cannot do without semantic
understanding. As an educational project this is a successful and
appropriately scoped outcome: it shows both the real value of TF-IDF
over naive title matching (Query 2, where "chef" and "Paris" appear in
no title at all) and its well-documented limitations compared to modern
semantic search (Query 9), which is exactly the kind of comparison a
student should be able to explain in a defense.
