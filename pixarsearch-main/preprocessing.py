"""
Shared text preprocessing for PixarSearch.

The same preprocess_text() function is used on documents when building
the TF-IDF index (indexer.py) and on the user's query before it is
compared against that index (search_engine.py). Using identical
preprocessing on both sides is what makes the comparison meaningful.
"""

import re

# A small, hardcoded list of common English stop words. These are words
# that appear in almost every document (e.g. "the", "is", "and") and
# carry little meaning for search, so TF-IDF works better without them.
# Kept as a plain Python set instead of pulling in an NLP library like
# nltk, to keep the dependency list minimal and the logic easy to read.
STOPWORDS = frozenset([
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but",
    "by", "can", "could", "did", "do", "does", "doing", "down", "each",
    "few", "for", "from", "further", "had", "has", "have", "having",
    "he", "her", "here", "hers", "herself", "him", "himself", "his",
    "how", "i", "if", "in", "into", "is", "it", "its", "itself", "just",
    "me", "more", "most", "my", "myself", "no", "nor", "not", "of",
    "off", "on", "once", "only", "or", "other", "our", "ours",
    "ourselves", "out", "over", "own", "same", "she", "should", "so",
    "some", "such", "than", "that", "the", "their", "theirs", "them",
    "themselves", "then", "there", "these", "they", "this", "those",
    "through", "to", "too", "under", "until", "up", "very", "was",
    "we", "were", "what", "when", "where", "which", "while", "who",
    "whom", "why", "will", "with", "would", "you", "your", "yours",
    "yourself", "yourselves",
])

# Anything that is not a letter, digit, or whitespace is treated as a
# separator and replaced with a space. This strips punctuation while
# keeping the parts of hyphenated/comma-separated film titles as
# separate, still-searchable words (e.g. "WALL-E" -> "wall e",
# "Monsters, Inc." -> "monsters inc").
#
# Digits are deliberately kept, so release years and numbered sequels
# stay searchable ("Toy Story 3" -> "toy story 3", "2003" -> "2003").
_APOSTROPHE_RE = re.compile(r"[’']")
_NON_ALPHANUMERIC_RE = re.compile(r"[^a-z0-9\s]")
_WHITESPACE_RE = re.compile(r"\s+")


def to_lowercase(text):
    return text.lower()


def remove_punctuation(text):
    # Drop apostrophes outright (e.g. "A Bug's Life" -> "a bugs life")
    # instead of turning them into spaces, so contractions/possessives
    # don't leave a stray one-letter word behind. Every other punctuation
    # character becomes a space so hyphenated/comma-separated titles
    # still split into separate, searchable words.
    text = _APOSTROPHE_RE.sub("", text)
    return _NON_ALPHANUMERIC_RE.sub(" ", text)


def normalize_whitespace(text):
    return _WHITESPACE_RE.sub(" ", text).strip()


def tokenize(text):
    """Split cleaned text into word tokens on whitespace."""
    return text.split()


def remove_stopwords(tokens):
    return [t for t in tokens if t not in STOPWORDS]


def preprocess_text(text):
    """
    Run the full preprocessing pipeline on a piece of text and return a
    cleaned string, ready to be handed to TfidfVectorizer.

    Steps: lowercase -> strip punctuation -> tokenize -> remove stop
    words -> rejoin into a single space-separated string.
    """
    if not text:
        return ""

    text = to_lowercase(text)
    text = remove_punctuation(text)
    text = normalize_whitespace(text)

    tokens = tokenize(text)
    tokens = remove_stopwords(tokens)

    return " ".join(tokens)


if __name__ == "__main__":
    sample = "A Bug's Life is one of Pixar's earliest films, and it was released in 1998!"
    print("Original: ", sample)
    print("Processed:", preprocess_text(sample))
