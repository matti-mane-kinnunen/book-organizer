"""Comparing and checking text from spines and catalogues."""

import re
import unicodedata

# Letters that Unicode does not split into a base letter and an accent.
PLAIN_LETTERS = str.maketrans({'ł': 'l', 'ø': 'o', 'đ': 'd', 'æ': 'ae', 'œ': 'oe', 'ı': 'i'})

# 'Edited by', 'Toim.', '(Hg.)' and 'editors' are not parts of a name.
NOT_NAME = re.compile(
    r'\([^)]*\)|\b(?:edited by|ed\. by|toim\.|eds?\.|hg\.|editors?\b)', re.IGNORECASE
)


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
    """The parts of an author field, each with the separator that follows it.

    'Allan Janik & Stephen Toulmin' -> [('Allan Janik', ' & '), ('Stephen Toulmin', '')]

    This is the only rule for telling the authors apart (D38). Use author_names() for the names.
    """
    parts = re.split(r'(\s*[,;&/•–]\s*|\s+(?:and|ja|with|och|und)\s+)', author)
    names, separators = parts[::2], [*parts[1::2], '']
    # 'N/A' is not two authors.
    if any(len(name) == 1 for name in names):
        return [(author, '')]
    return list(zip(names, separators, strict=True))


def clean_author(part):
    """'Edited by Irving Howe' -> 'Irving Howe'. Empty if there is no name, as in 'editors'."""
    return ' '.join(NOT_NAME.sub(' ', part).split()).strip(' ,')


def author_names(author):
    """Everyone in an author field: 'Pucher and Buehler, editors' -> ['Pucher', 'Buehler']."""
    names = (clean_author(part) for part, _ in split_authors(author))
    return [name for name in names if normalise(name)]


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


def isbn_forms(text):
    """Both forms of an ISBN, or an empty set if it is not one.

    Barcodes have 13 digits, but Finna gives 10: '9780306406157' and '0306406152'. The digits in
    the middle are the same, and the last one is a check digit. Numbers that begin with 979 have
    no short form.
    """
    try:
        isbn = clean_isbn(text)
    except ValueError:
        return set()
    if isbn.startswith('979') and len(isbn) == 13:
        return {isbn}
    middle = isbn[-10:-1]
    short = sum((10 - i) * int(c) for i, c in enumerate(middle))
    long = sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(f'978{middle}'))
    return {f'{middle}{"0123456789X"[-short % 11]}', f'978{middle}{-long % 10}'}
