"""Is a book in a library catalogue the same as the one on the spine?

The rules are strict. A wrong match would give a book wrong categories without anyone noticing,
but a missed one only asks Matti to look (D11).
"""

import re
from difflib import SequenceMatcher

from .text import normalise

# Words that spines and catalogues leave out, or write differently ('&' and 'and').
SMALL_WORDS = {'a', 'an', 'the', 'and', 'ja', 'och', 'und', 'et', 'y', 'i', 'der', 'die', 'das', 'den'}
# Words in an author field that are not names.
NOT_NAMES = {'and', 'ja', 'with', 'von', 'van', 'der', 'editor', 'editors', 'toim', 'edited'}
EDITION = re.compile(r',?\s*\b(\d+(st|nd|rd|th)|first|second|third|fourth|revised) edition\b', re.I)


def title_words(text):
    words = normalise(EDITION.sub('', text)).split()
    return [word for word in words if word not in SMALL_WORDS] or words


def main_title(text):
    """The title without its subtitle: 'Carlos : portrait of a terrorist' -> 'Carlos'.

    Finna separates them with ' : ' or ' / ', and spines with ': '.
    """
    return re.split(r' : |: | / | = | – ', text.strip())[0].strip('() ') or text


def same_title(spine, record):
    full, other = title_words(spine), title_words(record)
    main, other_main = title_words(main_title(spine)), title_words(main_title(record))
    # The subtitle is often missing from one of them.
    return full == other or full == other_main or main == other or main == other_main


def similar_title(spine, record):
    main, other = title_words(main_title(spine)), title_words(main_title(record))
    if _alike(' '.join(main), ' '.join(other), 0.8):
        return True
    full, whole = set(title_words(spine)), set(title_words(record))
    return (len(main) > 1 and set(main) <= whole) or (len(other) > 1 and set(other) <= full)


def same_author(spine, authors):
    """True if the surname of any of the record's authors is on the spine."""
    words = _names(spine)
    for author in authors:
        surname, comma, _ = author.partition(',')
        names = [word for word in normalise(surname).split() if word in _names(surname)]
        # Without a comma the last name counts, as in 'Jonathan Franzen' and 'Lin Jutang'.
        if names and all(_among(name, words) for name in (names if comma else names[-1:])):
            return True
    return False


def split_authors(spine):
    """'Burke and Pavelka' -> ['Burke', 'Pavelka']."""
    return re.split(r'\s*[,&•/–]\s*|\s+(?:and|ja|with|och|und)\s+', spine.strip())


def first_author(spine):
    """Open Library does not find two authors at once."""
    return split_authors(spine)[0]


def _names(text):
    return {word for word in normalise(text).split() if len(word) > 1 and word not in NOT_NAMES}


def _among(name, words):
    # Brodsky and Brodski, Lukjanenko and Lukyanenko.
    return any(_alike(name, word, 0.8) for word in words)


def _alike(a, b, limit):
    return a == b or SequenceMatcher(None, a, b).ratio() >= limit


def sort_records(name, author, records):
    """Return the records of this book, and the ones that might be it."""
    same, maybe = [], []
    for record in records:
        title = any(same_title(name, text) for text in record['titles'])
        by_author = bool(author) and same_author(author, record['authors'])
        if title and by_author:
            same.append(record)
        elif title or (by_author and any(similar_title(name, t) for t in record['titles'])):
            maybe.append(record)
    return same, maybe
