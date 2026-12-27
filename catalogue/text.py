"""Comparing and checking text from spines and catalogues."""

import re
import unicodedata

# Letters that Unicode does not split into a base letter and an accent.
PLAIN_LETTERS = str.maketrans({'ł': 'l', 'ø': 'o', 'đ': 'd', 'æ': 'ae', 'œ': 'oe', 'ı': 'i'})


def normalise(text):
    """Lower case, without accents or punctuation: 'SYVÄRIN  takana!' -> 'syvarin takana'.

    SQLite compares only a-z without regard to case, so 'Ä' and 'ä' would not match.
    """
    decomposed = unicodedata.normalize('NFKD', text.casefold())
    plain = ''.join(c for c in decomposed if not unicodedata.combining(c))
    # An apostrophe joins (china's -> chinas), other punctuation separates.
    plain = re.sub(r"['’‘`´]", '', plain.translate(PLAIN_LETTERS))
    return ' '.join(re.sub(r'[^\w]+', ' ', plain).split())


def split_authors(author):
    """The names in an author field, each with the separator that follows it.

    'Allan Janik & Stephen Toulmin' -> [('Allan Janik', ' & '), ('Stephen Toulmin', '')]
    """
    parts = re.split(r'(\s*[,;&/]\s*|\s+(?:and|ja)\s+)', author)
    names, separators = parts[::2], [*parts[1::2], '']
    # 'N/A' is not two authors.
    if any(len(name) == 1 for name in names):
        return [(author, '')]
    return list(zip(names, separators, strict=True))


def clean_isbn(text):
    """Return the ISBN without spaces and hyphens, or raise ValueError if it is wrong."""
    isbn = re.sub(r'[\s\-‐–]', '', text).upper()
    if re.fullmatch(r'[0-9]{9}[0-9X]', isbn):
        total = sum((10 - i) * (10 if c == 'X' else int(c)) for i, c in enumerate(isbn))
        if total % 11 == 0:
            return isbn
    elif re.fullmatch(r'97[89][0-9]{10}', isbn):
        if sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(isbn)) % 10 == 0:
            return isbn
    raise ValueError('This is not a valid ISBN. Check the digits.')
