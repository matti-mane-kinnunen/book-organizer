"""The numbers on the statistics page. Everything is counted again each time the page is opened.

The unit is a physical book, so two copies of a title are two books. Magazines, maps and
notebooks are only in the last section.
"""

import re
from collections import Counter, defaultdict

from django.urls import reverse

from . import authors as author_countries
from .library_classes import NAMES
from .lookups import PUBLISHER_MARKS, publisher_words
from .models import Author, Copy, Lookup, Title
from .text import normalise, split_authors

Status = Lookup.Status
# An author or a publisher with more books than this is on the list.
FEW = 3
# The decades before this year are together.
OLD = 1950
COMPANY_WORDS = {
    'co', 'forlag', 'inc', 'kirjat', 'kustannusosakeyhtio', 'limited', 'ltd', 'osakeyhtio', 'osuuskunta',
    'publishers', 'verlag',
}  # fmt: skip
# Makes audiobooks and braille books of other publishers' books.
NOT_PUBLISHERS = {'celia'}


def collect():
    copies = list(
        Copy.objects.select_related('title__lookup', 'shelf__bookcase__room').prefetch_related(
            'title__categories'
        )
    )
    books = [copy for copy in copies if copy.title.kind == Title.Kind.BOOK]
    authors = _authors(books)
    return {
        'book_count': len(books),
        'author_count': len(authors),
        'sections': [
            _top_authors(books, authors),
            _nationalities(books, authors),
            _languages(books),
            _categories(books),
            _decades(books),
            _publishers(books),
            _library_info(books),
            _isbn(books),
            _rooms(books),
            _kinds(copies),
        ],
        'several': _several_copies(copies),
    }


# The sections. Each has rows to draw as bars.


def _top_authors(books, authors):
    rows = [
        _row(name, count, url=reverse('author', query={'name': name}))
        for name, count in authors
        if count > FEW
    ]
    note = f'Authors with more than {FEW} books. A book by two authors counts for both.'
    return _section('Authors with most books', rows, books, note)


def _nationalities(books, authors):
    known = {author.key: author.countries for author in Author.objects.all()}
    counts, unknown = Counter(), 0
    for book in books:
        countries = {c for key in author_countries.keys(book.title.author) for c in known.get(key, [])}
        counts.update(countries)
        unknown += not countries
    people = defaultdict(list)
    for name, count in authors:
        for country in {c for key in author_countries.keys(name) for c in known.get(key, [])}:
            people[country].append(_row(name, count, url=reverse('author', query={'name': name})))
    rows = [_row(country, count, rows=people[country]) for country, count in counts.most_common()]
    rows.append(_unknown('Not known', unknown, url=reverse('countries')))
    note = (
        "The authors' citizenships in Wikidata. Old states are counted as today's countries. "
        'An author can have several. Open a country to see its authors.'
    )
    return _section("Authors' nationalities", rows, books, note)


def _languages(books):
    counts = Counter(book.title.language for book in books)
    unknown = counts.pop('', 0)
    rows = [_row(language, count) for language, count in counts.most_common()]
    return _section('Languages', [*rows, _unknown('Not known', unknown)], books)


def _categories(books):
    """Two levels of library classes: 8 for fiction and language, 84 for novels."""
    main, sub, only_main, none = Counter(), defaultdict(Counter), Counter(), 0
    for book in books:
        codes = {c.code for c in book.title.categories.all() if c.kind == 'class'}
        found = defaultdict(set)
        for code in codes:
            if match := re.match(r'(\d)(\d?)', code):
                found[match[1]].add(match[0] if match[2] else '')
        none += not found
        for digit, divisions in found.items():
            main[digit] += 1
            sub[digit].update(divisions - {''})
            only_main[digit] += divisions == {''}
    rows = [
        _row(
            f'{digit} {NAMES[digit]}',
            count,
            rows=[
                *(_row(f'{c} {NAMES.get(c, "")}'.strip(), n) for c, n in sub[digit].most_common()),
                _unknown('Only the main class is known', only_main[digit]),
            ],
        )
        for digit, count in main.most_common()
    ]
    note = 'Finnish library classes. Open a class to see its parts. A book can be in several classes.'
    return _section('Library categories', [*rows, _unknown('No category', none)], books, note)


def _decades(books):
    counts = Counter(_decade(book) for book in books)
    several, unknown = counts.pop('several', 0), counts.pop('', 0)
    old = [_row(f'{decade}s', counts[decade]) for decade in sorted(counts) if decade < OLD]
    rows = [_row(f'Before {OLD}', sum(row['count'] for row in old), rows=old)] if old else []
    # The decades without books are also shown, so that a gap can be seen.
    rows += [_row(f'{decade}s', counts[decade]) for decade in range(OLD, max(counts, default=0) + 1, 10)]
    rows += [_unknown('Editions from several decades', several), _unknown('Not known', unknown)]
    note = (
        'When your edition was published. If its year is not known, the library records are used, '
        'but only if they are all from the same decade.'
    )
    return _section('Publishing decades', rows, books, note)


def _publishers(books):
    spellings, unknown = defaultdict(Counter), 0
    for book in books:
        if name := _publisher(book):
            spellings[_publisher_key(name)][name] += 1
        else:
            unknown += 1
    groups = sorted(
        ((names.most_common(1)[0][0], names.total()) for names in spellings.values()),
        key=lambda group: (-group[1], group[0].casefold()),
    )
    rows = [_row(name, count) for name, count in groups if count > FEW]
    small = [_row(name, count) for name, count in groups if count <= FEW]
    if small:
        label = f'Publishers with 1–{FEW} books ({len(small)})'
        rows.append(_unknown(label, sum(row['count'] for row in small), rows=small))
    note = 'From the spine, or from the library records if they all have the same publisher.'
    return _section('Publishers', [*rows, _unknown('Not known', unknown)], books, note)


def _library_info(books):
    counts = Counter(_status(book) for book in books)
    found = counts.pop(Status.FOUND, 0)
    names = {
        Status.CHECK: 'Suggestions to check', Status.MISSING: 'Not found',
        Status.LEFT: 'None of the suggestions was right', Status.WAITING: 'Waiting for the lookup',
        Status.FAILED: 'The lookup failed', '': 'Not looked up',
    }  # fmt: skip
    links = {Status.CHECK, Status.MISSING, Status.FAILED}
    rows = [
        _row(names[status], count, url=reverse('lookups') if status in links else '')
        for status, count in counts.most_common()
    ]
    rows = [_row('With library info', found), _row('Without', counts.total(), rows=rows)]
    return _section('Library info', rows, books, 'Whether the book was found in Finna or Open Library.')


def _isbn(books):
    count = sum(bool(book.isbn) for book in books)
    return _section('ISBN', [_row('With ISBN', count), _row('Without', len(books) - count)], books)


def _rooms(books):
    names = {None: 'Not on a shelf'}
    counts = Counter()
    for book in books:
        room = book.shelf and book.shelf.bookcase.room
        key = (room.pk if room else 0) if book.shelf else None
        names.setdefault(key, room.name if room else 'No room')
        counts[key] += 1
    return _section('Rooms', [_row(names[key], count) for key, count in counts.most_common()], books)


def _kinds(copies):
    counts = Counter(copy.title.get_kind_display() for copy in copies)
    rows = [_row(f'{kind}s', count) for kind, count in counts.most_common()]
    return _section('Everything on the shelves', rows, copies)


def _several_copies(copies):
    """The titles with more than one copy, as (title, number of copies)."""
    counts = Counter(copy.title_id for copy in copies)
    titles = {copy.title_id: copy.title for copy in copies if counts[copy.title_id] > 1}
    found = [(title, counts[pk]) for pk, title in titles.items()]
    return sorted(found, key=lambda item: (-item[1], normalise(str(item[0]))))


# What is known about one book


def _authors(books):
    """Every author with the number of books, as [('Paul Auster', 17), ...]."""
    spellings = defaultdict(Counter)
    for book in books:
        names = {normalise(name): name for name, _ in split_authors(book.title.author)}
        for key, name in names.items():
            if key:
                spellings[key][name] += 1
    # A book cover can have the name in capitals, so another spelling is better if there is one.
    found = [
        (max(names, key=lambda name: (not name.isupper(), names[name])), names.total())
        for names in spellings.values()
    ]
    return sorted(found, key=lambda author: (-author[1], normalise(author[0])))


def _status(book):
    lookup = getattr(book.title, 'lookup', None)
    return lookup.status if lookup else ''


def _records(book):
    return book.title.lookup.records if _status(book) == Status.FOUND else []


def _decade(book):
    """The decade of the edition, 'several' if the records do not agree, or '' if there is none."""
    if book.year:
        return book.year // 10 * 10
    records = [record for record in _records(book) if record['year']]
    spine = publisher_words(book.publisher)
    same = [r for r in records if spine and any(spine <= publisher_words(p) for p in r['publishers'])]
    decades = {record['year'] // 10 * 10 for record in same or records}
    if len(decades) > 1:
        return 'several'
    return decades.pop() if decades else ''


def _publisher(book):
    """The publisher on the spine, or in the library records if they all have the same one."""
    if publisher_words(book.publisher):
        # 'Faber and Faber (ff)' is 'Faber and Faber', and 'SKS' gets its full name.
        name = re.sub(r'\s*\([^)]*\)', '', book.publisher).strip()
        return PUBLISHER_MARKS.get(normalise(name), name)
    names = {
        _publisher_key(name): name
        for record in _records(book)
        for name in record['publishers']
        if normalise(name) not in NOT_PUBLISHERS and _publisher_key(name)
    }
    return next(iter(names.values())) if len(names) == 1 else ''


def _publisher_key(name):
    # 'SKS Kirjat' is 'SKS', which is a mark.
    short = ' '.join(word for word in normalise(name).split() if word not in COMPANY_WORDS)
    return frozenset(publisher_words(short) or publisher_words(name))


# For the template


def _row(label, count, url='', rows=(), unknown=False):
    return {'label': label, 'count': count, 'url': url, 'rows': rows, 'unknown': unknown}


def _unknown(label, count, rows=(), url=''):
    """A row that is not one language, decade or publisher. It has a number but no bar."""
    return _row(label, count, rows=rows, url=url, unknown=True)


def _section(name, rows, books, note=''):
    """Add the percentages and the lengths of the bars. The longest bar of the section is full."""
    rows = [row for row in rows if row['count'] or not row['unknown']]
    longest = max((row['count'] for row in rows if not row['unknown']), default=0)

    def measure(rows):
        for row in rows:
            share = row['count'] / len(books) if books else 0
            row['share'] = f'{share:.0%}' if share >= 0.005 or not share else '<1%'
            row['width'] = '' if row['unknown'] or not longest else f'{row["count"] / longest * 100:.1f}'
            row['rows'] = [inner for inner in row['rows'] if inner['count']]
            measure(row['rows'])

    measure(rows)
    return {'name': name, 'note': note, 'rows': rows}
