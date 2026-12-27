"""Looking books up in Finna and Open Library in the background (D2, D11, D17)."""

import logging
import re
import threading
import time
from collections import Counter

from django.db import close_old_connections, connection, transaction

from . import services, sources
from .matching import main_title, sort_records, title_words
from .models import Category, Lookup, Title
from .text import clean_isbn, normalise

log = logging.getLogger(__name__)
Status = Lookup.Status
Kind = Category.Kind

SUGGESTIONS = 6
ODD_RECORD = 'The library data of this book could not be understood. The details are in the log.'
GONE = 'This has changed after you opened the page, so nothing was saved. Look at the book again.'
SOURCES = {'finna': 'Finna', 'openlibrary': 'Open Library'}
_lock = threading.Lock()
_running = False


# Which books are looked up


def request(titles):
    """Put books in the queue, also ones that were looked up before, and start working.

    Magazines, maps and notebooks are not looked up (D13).
    """
    for title in titles:
        if title.kind == Title.Kind.BOOK and title.name != Title.UNKNOWN:
            Lookup.objects.update_or_create(
                title=title, defaults={'status': Status.WAITING, 'records': [], 'error': ''}
            )
        else:
            Lookup.objects.filter(title=title).delete()
    transaction.on_commit(start)


def not_looked_up():
    return Title.objects.filter(kind=Title.Kind.BOOK, lookup=None).exclude(name=Title.UNKNOWN)


# The background work


def is_running():
    return _running


def start():
    """Start one worker, unless it is already running."""
    global _running
    with _lock:
        if _running or not Lookup.objects.filter(status=Status.WAITING).exists():
            return
        _running = True
    threading.Thread(target=_work, name='lookup', daemon=True).start()


def _work():
    global _running
    close_old_connections()
    try:
        while True:
            more = work_once()
            with _lock:
                # Decided under the lock, so that a book added right now is not forgotten.
                if not more or not Lookup.objects.filter(status=Status.WAITING).exists():
                    _running = False
                    return
    except Exception:
        log.exception('The lookup stopped')
        with _lock:
            _running = False
    finally:
        connection.close()


def work_once():
    """Look up the next few books. Return False if the sources do not work."""
    batch = list(_waiting()[: sources.FINNA_BATCH])
    try:
        _look_up(batch)
    except sources.SourceError as error:
        _fail(batch, str(error))
        return False
    return True


def _waiting():
    return Lookup.objects.filter(status=Status.WAITING).select_related('title').order_by('pk')


def _fail(batch, error):
    pks = [lookup.pk for lookup in batch]
    _waiting().filter(pk__in=pks).update(status=Status.FAILED, error=error)


def _look_up(batch):
    """Look up these books. If one of them stops the program, only that one is left out (D34)."""
    try:
        _ask_sources(batch)
    except sources.SourceError:
        raise
    except Exception:
        if len(batch) == 1:
            log.exception('Looking up %s failed', batch[0].title)
            _fail(batch, ODD_RECORD)
            return
        # The ones that were ready before the odd one are not waiting any more.
        for lookup in _waiting().filter(pk__in=[lookup.pk for lookup in batch]):
            _look_up([lookup])


def _ask_sources(batch):
    books = {lookup.pk: (lookup.title.name, lookup.title.author) for lookup in batch}
    found = _search_finna(list(books.values()))
    for lookup in batch:
        name, author = books[lookup.pk]
        same, maybe = sort_records(name, author, found[name, author])
        if not same:
            time.sleep(sources.OPEN_LIBRARY_PAUSE)
            more = sources.search_open_library(name, author)
            same, others = sort_records(name, author, more)
            maybe += others
        _store(lookup, books[lookup.pk], same, maybe)


def _search_finna(books):
    """Return the records for each book. If Finna refuses, ask for fewer books at a time."""
    if not books:
        return {}
    time.sleep(sources.FINNA_PAUSE)
    try:
        records = sources.search_finna(books)
    except sources.Refused:
        if len(books) == 1:
            # Finna cannot search for some short titles, such as G.
            return {books[0]: []}
        half = len(books) // 2
        return _search_finna(books[:half]) | _search_finna(books[half:])
    return {book: records for book in books}


def _store(lookup, looked_up, same, maybe):
    if same:
        learn_class_names(same)
    _save_answer(lookup, looked_up, same, maybe)


@transaction.atomic
def _save_answer(lookup, looked_up, same, maybe):
    lookup = Lookup.objects.select_related('title').filter(pk=lookup.pk).first()
    if not lookup or (lookup.title.name, lookup.title.author) != looked_up:
        # The book was removed or corrected meanwhile. A corrected one is still waiting.
        return
    if same:
        lookup.status, lookup.records = Status.FOUND, same
    elif maybe:
        lookup.status, lookup.records = Status.CHECK, maybe
    else:
        lookup.status, lookup.records = Status.MISSING, []
    lookup.error = ''
    lookup.save()
    if same:
        fill_in(lookup)


# Using the answers


def fill_in(lookup):
    """Add what is missing from the title and its copies. Nothing that was there is replaced."""
    title, records = lookup.title, lookup.records
    languages = {tuple(r['languages']) for r in records if r['languages']}
    if not title.language and len(languages) == 1 and len(only := languages.pop()) == 1:
        title.language = LANGUAGES.get(only[0], only[0])
    if not title.author and records:
        title.author = _author_of(records[0])
    title.save()
    title.categories.set(_categories(records))
    fill_in_editions(lookup)


def fill_in_editions(lookup):
    """Add the ISBN and year to the copies that have neither. Return the copies that got them."""
    filled = []
    for copy in lookup.title.copies.all():
        edition = _edition(copy, lookup.records)
        if edition and not copy.isbn and not copy.year:
            copy.isbn, copy.year = edition
            copy.save()
            filled.append(copy)
    return filled


def _edition(copy, records):
    """The ISBN and year, if the publisher on the spine has only one edition of the book (D1).

    If the title tells which edition it is, the only one in Finna can still be another (D29).
    """
    if EDITION_WORDS & set(normalise(copy.title.name).split()):
        return None
    publisher = publisher_words(copy.publisher)
    if not publisher:
        return None
    editions = [r for r in records if any(publisher <= publisher_words(p) for p in r['publishers'])]
    if len(editions) == 0 or any(r['source'] != 'finna' for r in editions):
        return None
    isbns, years = {r['isbn'] for r in editions}, {r['year'] for r in editions}
    if len(isbns) != 1 or len(years) != 1:
        return None
    try:
        isbn = clean_isbn(isbns.pop())
    except ValueError:
        return None
    return isbn, years.pop()


def publisher_words(text):
    """The words that tell publishers apart. 'ff' and 'Faber and Faber (ff)' are both {'faber'}."""
    name = normalise(re.sub(r'\([^)]*\)', ' ', text))
    name = normalise(PUBLISHER_MARKS.get(name, name))
    return set(name.split()) - COMMON_WORDS


def _categories(records):
    """The categories of the title. The records keep the rest, if the rule changes (D17)."""
    found = []
    for code in _well_supported(record['classes'] for record in records):
        category = Category.objects.filter(kind=Kind.LIBRARY_CLASS, code=code).first()
        found.append(category or Category.objects.create(kind=Kind.LIBRARY_CLASS, code=code[:20]))
    for kind, field in ((Kind.GENRE, 'genres'), (Kind.SUBJECT, 'subjects')):
        for name in _well_supported(record[field] for record in records):
            found.append(Category.objects.get_or_create(kind=kind, code='', name=name[:200])[0])
    return found


def _well_supported(lists):
    """The values that at least half as many records have as the most common one.

    Popular books collect odd classes from single libraries: Puhdistus has eleven.
    """
    counts = Counter(value for values in lists for value in set(values) if value)
    most = max(counts.values(), default=0)
    return [value for value, count in counts.most_common() if count * 2 >= most]


def learn_class_names(records):
    """Ask Finto for the names of new classes. Without an answer only the number is shown.

    This waits for the internet, so it must not be done inside a transaction.
    """
    codes = _well_supported(record['classes'] for record in records)
    known = Category.objects.filter(kind=Kind.LIBRARY_CLASS, code__in=codes).exclude(name='')
    for code in set(codes) - set(known.values_list('code', flat=True)):
        try:
            name = sources.class_name(code)
        except sources.SourceError:
            continue
        if name:
            category, _ = Category.objects.get_or_create(kind=Kind.LIBRARY_CLASS, code=code)
            category.name = name[:200]
            category.save()


def details(lookup):
    """All that is stored about each record, as rows to show: [('Publisher', 'Picador'), ...]."""
    codes = {code for record in lookup.records for code in record.get('classes', [])}
    classes = Category.objects.filter(kind=Kind.LIBRARY_CLASS, code__in=codes)
    names = {category.code: str(category) for category in classes}
    found = []
    for record in lookup.records:
        rows = [
            ('Other title', record['titles'][1:]),
            ('Author', record['authors']),
            ('Publisher', record['publishers']),
            ('Year', [record.get('year')]),
            ('ISBN', [record.get('isbn')]),
            ('Language', [LANGUAGES.get(code, code) for code in record['languages']]),
            ('Library class', [names.get(code, code) for code in record.get('classes', [])]),
            ('Genre', record.get('genres', [])),
            ('Subject', record.get('subjects', [])),
        ]
        rows = [(label, '; '.join(str(v) for v in values if v)) for label, values in rows]
        found.append({
            'title': record['titles'][0],
            'url': record['url'],
            'source': SOURCES[record['source']],
            'rows': [(label, text) for label, text in rows if text],
        })  # fmt: skip
    return found


def _author_of(record):
    """'Lin, Jutang' -> 'Jutang Lin'. The first name in the record is the author."""
    if not record['authors']:
        return ''
    last, _, first = record['authors'][0].partition(',')
    return f'{first.strip()} {last.strip()}'.strip()[:300]


def suggestions(lookup):
    """The records to choose from, one for each title and author.

    The ones from the publisher on the spine come first, and then the most common ones.
    """
    spine = [publisher_words(copy.publisher) for copy in lookup.title.copies.all()]
    groups = {}
    for number, record in enumerate(lookup.records):
        key = (
            ' '.join(title_words(main_title(record['titles'][0]))),
            normalise(record['authors'][0]) if record['authors'] else '',
        )
        group = groups.setdefault(key, {
            'number': number, 'title': record['titles'][0], 'author': _author_of(record),
            'url': record['url'], 'records': [], 'years': set(), 'publishers': [],
        })  # fmt: skip
        group['records'].append(record)
        if record['year']:
            group['years'].add(record['year'])
        for publisher in record['publishers']:
            if publisher not in group['publishers']:
                group['publishers'].append(publisher)
    for group in groups.values():
        words = [publisher_words(publisher) for publisher in group['publishers']]
        group['same_publisher'] = any(s and s <= w for s in spine for w in words)
    found = sorted(groups.values(), key=lambda g: (not g['same_publisher'], -len(g['records'])))
    found = found[:SUGGESTIONS]
    for group in found:
        group['years'] = sorted(group['years'])
        group['publishers'] = group['publishers'][:4]
    return found


def accept(lookup, number, rename=False):
    """Matti chose a suggestion. With `rename`, the title and author come from the catalogue.

    Return the title, which is another one if the catalogue already had the book (D36).
    """
    group = next((g for g in suggestions(lookup) if g['number'] == number), None)
    if not group or lookup.status != Status.CHECK:
        raise ValueError(GONE)
    learn_class_names(group['records'])
    return _save_choice(lookup, group, rename)


@transaction.atomic
def _save_choice(seen, group, rename):
    # Learning the class names can take a while, so the book may have changed.
    lookup = Lookup.objects.select_related('title').filter(pk=seen.pk, status=Status.CHECK).first()
    if not lookup or lookup.records != seen.records:
        raise ValueError(GONE)
    title = lookup.title
    on_spine = normalise(title.name)
    if rename:
        title.name, title.author = _tidy(group['title']), group['author'] or title.author
    lookup.status, lookup.records = Status.FOUND, group['records']
    lookup.save()
    fill_in(lookup)
    same = services.find_same_title(
        title.kind, title.author, title.name, title.language, exclude=title
    )
    if not same:
        return title
    if normalise(title.name) != on_spine:
        # The volumes of a set can all have the same title in Finna.
        raise ValueError(
            f'You already have {same} as another entry, so nothing was saved. '
            'Without the tick, this book keeps the title on its spine.'
        )
    services.join(title, same)
    known = Lookup.objects.filter(title=same).first()
    if known and known.status in (Status.CHECK, Status.MISSING, Status.FAILED):
        # The choice tells what that one is, too.
        known.status, known.records, known.error = Status.FOUND, group['records'], ''
        known.save()
        fill_in(known)
    return same


def _tidy(title):
    """Finna's 'Lang : romaani' -> 'Lang: romaani'."""
    return title.replace(' : ', ': ').replace(' / ', ': ')[:500]


def leave(lookup, seen):
    """Leave the book as it is and do not ask again.

    `seen` is the status on the page. If the book has been found since then, that is kept.
    """
    same = Lookup.objects.filter(pk=lookup.pk, status=seen)
    if not same.update(status=Status.LEFT, records=[]):
        raise ValueError(GONE)


COMMON_WORDS = {'books', 'press', 'kustannus', 'publishing', 'oy', 'and', 'ja'}
EDITION_WORDS = {'edition', 'painos', 'upplaga', 'auflage'}
# Marks and short names on the spines, as normalise() writes them, and the publisher in Finna (D29).
# After an addition, run `manage.py fill_in_editions` for the books that are already here.
PUBLISHER_MARKS = {
    '4th': 'Fourth Estate', 'atp': 'Absolute Truth Press', 'btl': 'Between the Lines',
    'd q': 'Drawn & Quarterly', 'dtv': 'Deutscher Taschenbuch Verlag', 'fb': 'Fantagraphics Books',
    'ff': 'Faber', 'flp': 'Foreign Languages Press', 'fsg': 'Farrar, Straus, Giroux',
    'jm': 'John Murray', 'kiwi': 'Kiepenheuer & Witsch', 'm s': 'McClelland & Stewart',
    'nyrb': 'New York Review Books', 'p': 'Profile Books',
    'sks': 'Suomalaisen Kirjallisuuden Seura', 'sls': 'Svenska litteratursällskapet i Finland',
    'uqp': 'University of Queensland Press', 'vapk': 'Valtion painatuskeskus',
    'velo press': 'VeloPress', 'w n': 'Weidenfeld & Nicolson',
}  # fmt: skip
# The languages of the books in the first trials. Others are shown with their three-letter code.
LANGUAGES = {
    'fin': 'Finnish', 'swe': 'Swedish', 'eng': 'English', 'ger': 'German', 'fre': 'French',
    'spa': 'Spanish', 'cat': 'Catalan', 'ita': 'Italian', 'rus': 'Russian', 'est': 'Estonian',
    'deu': 'German', 'fra': 'French', 'chi': 'Chinese', 'dan': 'Danish', 'nor': 'Norwegian', 'dut': 'Dutch', 'lat': 'Latin',
}  # fmt: skip
