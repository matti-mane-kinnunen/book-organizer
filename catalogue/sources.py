"""Searching Finna and Open Library (D2).

Both are free and need no key. Only titles and authors are sent. Records come back in one form:
{'source', 'url', 'titles', 'authors', 'year', 'isbn', 'languages', 'publishers',
 'classes', 'genres', 'subjects'}
"""

import json
import re
import urllib.error
import urllib.parse
import urllib.request

from .matching import EDITION, SMALL_WORDS, first_author, main_title, title_words
from .text import normalise

FINNA = 'https://api.finna.fi/v1/search'
OPEN_LIBRARY = 'https://openlibrary.org/search.json'
# The names of the library classes. Only the number of the class is sent.
FINTO = 'https://api.finto.fi/rest/v1/ykl/label'
# The countries of the authors (D30). Only the names of the authors are sent.
WIKIDATA = 'https://query.wikidata.org/sparql'
WIKIDATA_BATCH = 40
WIKIDATA_PAUSE = 3
# A name is stored for each language, or once for all of them as 'mul'.
WIKIDATA_LANGUAGES = ('en', 'fi', 'sv', 'de', 'fr', 'mul')
# The hint keeps the order below: first the names, then what is known about the people. Without
# it a search sometimes takes more than a minute, and Wikidata gives up.
# Humans (Q5) with a name, their citizenships (P27) and occupations (P106).
WIKIDATA_QUERY = """
SELECT DISTINCT (STR(?label) AS ?name) ?person ?links (SAMPLE(?description) AS ?text)
  (GROUP_CONCAT(DISTINCT ?country; separator="|") AS ?countries)
  (GROUP_CONCAT(DISTINCT ?occupation; separator="|") AS ?work)
WHERE {
  hint:Query hint:optimizer "None" .
  VALUES ?label { %s }
  ?person rdfs:label|skos:altLabel ?label ; wdt:P31 wd:Q5 ; wikibase:sitelinks ?links .
  OPTIONAL { ?person wdt:P27/rdfs:label ?country FILTER(LANG(?country) = "en") }
  OPTIONAL { ?person wdt:P106/rdfs:label ?occupation FILTER(LANG(?occupation) = "en") }
  OPTIONAL { ?person schema:description ?description FILTER(LANG(?description) = "en") }
}
GROUP BY ?label ?person ?links
"""
# Finna often refuses more books in one request.
FINNA_BATCH = 4
FINNA_LIMIT = 100
# Seconds between requests. Finna gives no limit, but refused quicker ones in a test.
# Open Library asks for at most one request per second.
FINNA_PAUSE = 5
OPEN_LIBRARY_PAUSE = 1.2
FINNA_FIELDS = [
    'id', 'title', 'alternativeTitles', 'nonPresenterAuthors', 'year', 'cleanIsbn', 'languages',
    'publishers', 'classifications', 'genres', 'subjects',
]  # fmt: skip
OPEN_LIBRARY_FIELDS = (
    'key,title,subtitle,author_name,publisher,isbn,language,first_publish_year,edition_count'
)


class SourceError(Exception):
    """A source did not answer. The text can be shown to the user."""


class TooBusy(SourceError):
    """The source asks for a pause."""


class Refused(SourceError):
    """The source could not handle this question. A shorter one may work."""


class Unknown(SourceError):
    """The source does not have this."""


def search_finna(books):
    """Search several (title, author) pairs at once. The records come in one list."""
    parameters = [
        ('lookfor', ' OR '.join(_finna_clause(name, author) for name, author in books)),
        ('type', 'AllFields'),
        ('filter[]', '~format:"0/Book/"'),
        ('limit', FINNA_LIMIT),
        *(('field[]', field) for field in FINNA_FIELDS),
    ]
    data = _get('Finna', FINNA, parameters)
    if len(books) > 1 and data.get('resultCount', 0) > FINNA_LIMIT:
        # A common title would push the other books out of the list.
        raise Refused('Too many results for one request.')
    return [_from_finna(record) for record in data.get('records', [])]


def _finna_clause(name, author):
    words = _search_words(main_title(name))[:6]
    clause = f'title:({" AND ".join(words)})'
    names = [w for w in _search_words(author) if len(w) > 2]
    if names:
        clause += f' AND author:({" OR ".join(names[:8])})'
    return f'({clause})'


def _search_words(text):
    """Words for a search, with their accents: Finna does not find 'Perintö' with 'perinto'."""
    words = re.findall(r'\w+', re.sub(r"['’]", '', EDITION.sub('', text)).lower())
    return [word for word in words if normalise(word) not in SMALL_WORDS] or words


def _from_finna(record):
    # YKL is the class used by Finnish public libraries, such as 84.2. Finna sends an empty
    # list instead of an empty object when there are no classes.
    classes = (record.get('classifications') or {}).get('ykl', [])
    return {
        'source': 'finna',
        'url': f'https://www.finna.fi/Record/{urllib.parse.quote(record["id"])}',
        'titles': [record.get('title', ''), *record.get('alternativeTitles', [])],
        'authors': [a['name'] for a in record.get('nonPresenterAuthors', []) if a.get('name')],
        'year': _year(record.get('year')),
        'isbn': record.get('cleanIsbn') or '',
        'languages': record.get('languages', []),
        'publishers': record.get('publishers', []),
        # Some libraries write the name of a shelf, such as 'Jännitys', among the classes.
        'classes': [code for code in classes if re.fullmatch(r'\d+(\.\d+)*', code)],
        'genres': [_clean(genre) for genre in record.get('genres', [])],
        'subjects': [_clean(' > '.join(parts)) for parts in record.get('subjects', [])],
    }


def search_open_library(name, author):
    parameters = {'title': ' '.join(title_words(main_title(name))), 'limit': 20}
    if author:
        parameters['author'] = first_author(author)
    parameters['fields'] = OPEN_LIBRARY_FIELDS
    data = _get('Open Library', OPEN_LIBRARY, parameters)
    return [_from_open_library(work) for work in data.get('docs', [])]


def _from_open_library(work):
    title, subtitle = work.get('title', ''), work.get('subtitle')
    one_edition = work.get('edition_count') == 1
    return {
        'source': 'openlibrary',
        'url': f'https://openlibrary.org{work["key"]}',
        'titles': [f'{title}: {subtitle}' if subtitle else title],
        'authors': work.get('author_name', []),
        # A work mixes all its editions, so the year and ISBN are known only if there is one.
        'year': _year(work.get('first_publish_year')) if one_edition else None,
        'isbn': '',
        'languages': work.get('language', []) if one_edition else [],
        'publishers': work.get('publisher', [])[:20],
        # Categories come only from Finna (D17).
        'classes': [], 'genres': [], 'subjects': [],
    }  # fmt: skip


def class_name(code):
    """The Finnish name of a library class: '11.9' -> 'Itämainen filosofia'.

    Libraries add endings to the classes, such as 09 for history. They have no names of their own,
    so 62.5309 gets the name of 62.53.
    """
    while code:
        parameters = {'uri': f'http://urn.fi/URN:NBN:fi:au:ykl:{code}', 'lang': 'fi'}
        try:
            return _get('Finto', FINTO, parameters, timeout=5).get('prefLabel', '')
        except Unknown:
            code = code[:-1].rstrip('.')
    return ''


def search_wikidata(names):
    """The people with these names, as [{'name', 'id', 'links', 'text', 'countries', 'work'}, ...].

    'links' is the number of Wikipedias and other wikis that know the person.
    """
    values = ' '.join(
        f'{json.dumps(name, ensure_ascii=False)}@{language}'
        for name in names
        for language in WIKIDATA_LANGUAGES
    )
    answer = _get('Wikidata', WIKIDATA, {'query': WIKIDATA_QUERY % values}, timeout=65, post=True)
    people = []
    for row in answer['results']['bindings']:
        row = {key: field['value'] for key, field in row.items()}
        people.append({
            'name': row['name'], 'id': row['person'].rpartition('/')[2], 'links': int(row['links']),
            'text': row.get('text', ''),
            'countries': [country for country in row['countries'].split('|') if country],
            'work': [work for work in row['work'].split('|') if work],
        })  # fmt: skip
    return people


def _get(source, url, parameters, timeout=30, post=False):
    parameters = urllib.parse.urlencode(parameters)
    request = urllib.request.Request(
        url if post else f'{url}?{parameters}',
        data=parameters.encode() if post else None,
        headers={'User-Agent': 'home-library-lookup/0.1', 'Accept': 'application/json'},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 429:
            raise TooBusy(f'{source} is asking for a pause. Try again in a few minutes.') from error
        if error.code == 404:
            raise Unknown(f'{source} does not have this.') from error
        if error.code in (400, 500):
            raise Refused(f'{source} could not handle this search.') from error
        raise SourceError(f'{source} does not work right now (error {error.code}).') from error
    except (OSError, ValueError) as error:
        raise SourceError(f'No answer from {source}. Check the internet connection.') from error


def _clean(text):
    """Library records end words with punctuation: 'lyriikka.' -> 'lyriikka'."""
    return re.sub(r'\s+', ' ', text).strip(' .,;:')


def _year(value):
    match = re.fullmatch(r'\d{4}', str(value or ''))
    return int(match[0]) if match else None
