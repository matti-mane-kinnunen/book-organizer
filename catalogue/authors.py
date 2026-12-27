"""The countries of the authors: from Wikidata, or typed in by hand (D30)."""

import logging
import re
import threading
import time
from collections import Counter

from django.db import close_old_connections, connection

from . import sources
from .countries import today
from .matching import same_author
from .models import Author, Lookup, Title
from .text import author_names, normalise

log = logging.getLogger(__name__)
Status = Author.Status

WRITES = re.compile(
    r'writer|author|novelist|poet|playwright|essayist|journalist|histor|philosoph|scholar|critic|'
    r'translator|biograph|professor|university teacher|scientist|economist|sociologist|psycholog|'
    r'psychiatr|neurolog|physicist|linguist|philolog|columnist|editor|cartoonist|comics|'
    r'illustrator|photograph|theolog|researcher|academic|lecturer|logician|anthropolog|publicist'
)
# A little-known person with one of these jobs is probably only a namesake.
NAMESAKE = re.compile(
    r'player|cyclist|athlet|swimmer|driver|racer|wrestler|boxer|skier|cricketer|rower|sprinter|'
    r'gymnast|fighter|thrower|skater|golfer|porn|model\b|actor|actress|singer|musician|pianist|'
    r'composer|painter|sculptor|artist|rapper'
)
# The number of wikis that know the person.
WELL_KNOWN = 30
# Enough to choose the person by the surname alone: Goethe, Shakespeare.
FAMOUS = 100
SUGGESTIONS = 5

_lock = threading.Lock()
_running = False
_problem = ''


# The authors in the catalogue


def keys(author):
    """The keys of everyone in an author field."""
    return {normalise(name) for name in author_names(author)}


def in_catalogue():
    """The authors of the books, as {key: {'name', 'titles', 'full_names'}}.

    'full_names' are from the library records: 'Dostojevski' on the spine is 'Dostojevski, Fjodor'.
    """
    authors = {}
    for title in Title.objects.filter(kind=Title.Kind.BOOK).exclude(author='').select_related('lookup'):
        lookup = getattr(title, 'lookup', None)
        records = lookup.records if lookup and lookup.status == Lookup.Status.FOUND else []
        # 'Platon, 428 eaa.-348 eaa.' has the years of life and no first name.
        full_names = {
            name for record in records for name in record['authors']
            if re.fullmatch(r'[^,\d]+,[^,\d]+', name)
        }  # fmt: skip
        for name in author_names(title.author):
            author = authors.setdefault(normalise(name), {'name': name, 'titles': [], 'full_names': Counter()})
            if author['name'].isupper():
                author['name'] = name
            author['titles'].append(title)
            author['full_names'].update(n for n in full_names if same_author(name, [n]))
    return authors


def not_looked_up(authors):
    return authors.keys() - set(Author.objects.values_list('key', flat=True))


# Looking up


def is_running():
    return _running


def problem():
    """Why the last lookup stopped, or ''."""
    return _problem


def look_up_new():
    """Put the new authors in the queue and start working."""
    authors = in_catalogue()
    Author.objects.bulk_create(
        [Author(key=key, name=authors[key]['name']) for key in sorted(not_looked_up(authors))],
        ignore_conflicts=True,
    )
    start()


def start():
    """Start one worker, unless it is already running."""
    global _running, _problem
    with _lock:
        if _running or not Author.objects.filter(status=Status.WAITING).exists():
            return
        _running, _problem = True, ''
    threading.Thread(target=_work, name='authors', daemon=True).start()


def _work():
    global _running, _problem
    close_old_connections()
    try:
        catalogue = in_catalogue()
        while work_once(catalogue):
            time.sleep(sources.WIKIDATA_PAUSE)
    except sources.SourceError as error:
        _problem = str(error)
    except Exception:
        log.exception('The lookup of the authors stopped')
        _problem = 'The lookup stopped because of an error in the program.'
    finally:
        with _lock:
            _running = False
        connection.close()


def work_once(catalogue):
    """Look up the next authors. Return True if there are more."""
    waiting = Author.objects.filter(status=Status.WAITING).order_by('pk')
    batch = list(waiting[: sources.WIKIDATA_BATCH])
    if not batch:
        return False
    _look_up(batch, catalogue)
    return waiting.exists()


def _look_up(batch, catalogue):
    """Look up these authors. If one of them stops the program, only that one is left out (D34)."""
    try:
        _ask_wikidata(batch, catalogue)
    except sources.SourceError:
        raise
    except Exception:
        if len(batch) == 1:
            log.exception('Looking up %s failed', batch[0].name)
            _save(batch[0], status=Status.MISSING)
            return
        middle = len(batch) // 2
        for half in (batch[:middle], batch[middle:]):
            time.sleep(sources.WIKIDATA_PAUSE)
            _look_up(half, catalogue)


def _ask_wikidata(batch, catalogue):
    searches = {author.pk: _searches(author.name, catalogue.get(author.key)) for author in batch}
    names = {name for full, short in searches.values() for name in full | short}
    people = _search(sorted(names))
    for author in batch:
        full, short = (
            list({p['id']: p for p in people if p['name'] in names}.values())
            for names in searches[author.pk]
        )
        status, suggestions = choose(full)
        if short and status != Status.FOUND:
            status, others = choose(short, only_surname=True)
            suggestions = others if status == Status.FOUND else suggestions + others
            status = Status.CHECK if status == Status.MISSING and suggestions else status
        values = {'status': status, 'people': suggestions[:SUGGESTIONS]}
        if status == Status.FOUND:
            values |= {'person': suggestions[0], 'countries': suggestions[0]['countries']}
        _save(author, **values)


def _save(author, **values):
    # Not author.save(): Matti may have typed the country in the meantime.
    Author.objects.filter(pk=author.pk, status=Status.WAITING).update(**values)


def _search(names):
    """Search, and try again in halves if Wikidata does not manage all of the names at once."""
    try:
        return sources.search_wikidata(names)
    except sources.TooBusy:
        raise
    except sources.SourceError:
        if len(names) < 10:
            raise
    time.sleep(sources.WIKIDATA_PAUSE)
    middle = len(names) // 2
    return _search(names[:middle]) + _search(names[middle:])


def _searches(name, author):
    """The names to search with: a set of full names, and a set with a surname alone, if it is that."""
    # Wikidata is strict about capitals.
    names = {name.title() if name.isupper() else name}
    full = set()
    if author and author['full_names']:
        surname, _, first = author['full_names'].most_common(1)[0][0].partition(',')
        full = {f'{first.strip()} {surname.strip()}'}
    return (full, names) if len(name.split()) == 1 else (names | full, set())


def choose(people, only_surname=False):
    """Is one of these people the author? Return the status and the people, the likeliest first."""
    found = []
    for person in people:
        work = [*person['work'], person['text']]
        found.append({
            'id': person['id'], 'text': person['text'], 'countries': today(person['countries']),
            'links': person['links'], 'writes': any(WRITES.search(job) for job in work),
            'namesake': any(NAMESAKE.search(job) for job in work),
        })  # fmt: skip
    found.sort(key=lambda p: (not p['writes'], -p['links'], not p['countries']))
    suggestions = [person for person in found if person['countries']]
    if not suggestions:
        return Status.MISSING, []
    # The likeliest person can be one whose country Wikidata does not know, such as Rumi.
    known = found[0]['countries'] or found[0]['links'] < 5
    clear = known and _is_clear(suggestions, only_surname)
    return Status.FOUND if clear else Status.CHECK, suggestions


def _is_clear(people, only_surname):
    best, *others = people
    others = [person for person in others if person['countries'] != best['countries']]
    if only_surname:
        known = best['links'] >= FAMOUS
        return best['writes'] and known and all(best['links'] >= 3 * p['links'] for p in others)
    if not best['writes'] and (best['links'] < WELL_KNOWN and best['namesake'] or others):
        return False
    # Someone who does not write matters only if the writer is hardly known.
    others = [person for person in others if person['writes'] or best['links'] < 5]
    return all(best['links'] + 1 >= 3 * (person['links'] + 1) for person in others)


# Correcting by hand


def choose_person(author, wikidata_id):
    """Take one of the suggestions."""
    person = next((p for p in author.people if p['id'] == wikidata_id), None)
    if not person:
        raise ValueError('This suggestion is not there any more.')
    author.person, author.countries, author.status = person, person['countries'], Status.HAND
    author.save()


def set_countries(author, text):
    """Take the countries that Matti typed: 'finland, Sweden'. Empty if there is none."""
    known = {normalise(country): country for country in known_countries()}
    names = (' '.join(name.split()) for name in text.split(','))
    names = [known.get(normalise(name), name[:1].upper() + name[1:]) for name in names if name]
    author.countries = list(dict.fromkeys(names))
    if not author.person or author.person['countries'] != author.countries:
        author.person = None
    author.status = Status.HAND
    author.save()


def known_countries():
    return sorted({c for countries in Author.objects.values_list('countries', flat=True) for c in countries})
