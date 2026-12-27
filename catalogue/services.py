"""Changes to the catalogue that touch more than one row, and questions about it."""

import sqlite3
from collections import defaultdict
from pathlib import Path

from django.conf import settings
from django.db import connection, transaction
from django.db.models import Case, Count, Q, When
from django.utils import timezone

from .models import Copy, Move, Shelf, Title
from .text import author_names, isbn_forms, normalise


@transaction.atomic
def place(copy, shelf, position=None):
    """Put a copy on a shelf (or on none) and keep the numbering 1, 2, 3 on both shelves.

    Without a position the copy goes last. Without a shelf it goes to the holding shelf (D19).
    """
    old_shelf_id = _change_shelf(copy, shelf, Copy.Away.REMOVED)
    if shelf is None:
        copy.save()
    else:
        others = list(shelf.copies.exclude(pk=copy.pk).order_by('position', 'pk'))
        index = len(others) if position is None else min(max(position, 1) - 1, len(others))
        copy.position = index + 1
        copy.save()
        others.insert(index, copy)
        _number(others)
    if old_shelf_id and old_shelf_id != copy.shelf_id:
        renumber(old_shelf_id)


@transaction.atomic
def arrange(shelf, copies, not_seen=()):
    """Make these copies, in this order, the contents of the shelf.

    The ones that were not seen go to the holding shelf.
    """
    left = set()
    for copy in not_seen:
        _change_shelf(copy, None, Copy.Away.NOT_SEEN)
        copy.save()
    for position, copy in enumerate(copies, 1):
        left.add(_change_shelf(copy, shelf))
        copy.position = position
        copy.save()
    for shelf_id in left - {None, shelf.pk}:
        renumber(shelf_id)


def _change_shelf(copy, shelf, away=''):
    """Change the shelf without saving, and remember the old one. Return the id of the old one."""
    old = Shelf.objects.filter(copies=copy.pk).first() if copy.pk else None
    copy.shelf = shelf
    if shelf is None:
        copy.position = None
        copy.away = away if old else copy.away
    else:
        copy.away = ''
    if old and old != shelf:
        Move.objects.create(copy=copy, shelf=old, name=str(old))
    elif copy.pk and shelf and not old:
        last = copy.moves.first()
        if last and last.shelf_id == shelf.pk:
            # Back from the holding shelf to where it was, so it never really moved.
            last.delete()
    return old.pk if old else None


def renumber(shelf_id):
    _number(list(Copy.objects.filter(shelf_id=shelf_id).order_by('position', 'pk')))


def _number(copies):
    for number, copy in enumerate(copies, 1):
        copy.position = number
    Copy.objects.bulk_update(copies, ['position'])


@transaction.atomic
def delete_copy(copy):
    """Delete a copy for good. A title without copies is deleted too."""
    title, shelf_id = copy.title, copy.shelf_id
    copy.delete()
    if shelf_id:
        renumber(shelf_id)
    if not title.copies.exists():
        title.delete()


@transaction.atomic
def delete_bookcase(bookcase):
    """Delete an empty bookcase for good, with its photos and their files (D37)."""
    for photo in bookcase.photos.all():
        # One by one, because the files are deleted by Photo.delete(). They stay if this fails.
        photo.delete()
    bookcase.delete()


@transaction.atomic
def join(title, same):
    """Make the copies of a title copies of another one, and delete the title (D36)."""
    title.copies.update(title=same)
    title.delete()


@transaction.atomic
def set_shelf_count(bookcase, count):
    """Add shelves at the bottom, or remove empty ones from the bottom."""
    extra = bookcase.shelves.filter(number__gt=count)
    used = extra.filter(copies__isnull=False).distinct().order_by('number')
    if used:
        raise ValueError(f'Shelf {used[0].number} has books on it. Move them first.')
    extra.delete()
    existing = set(bookcase.shelves.values_list('number', flat=True))
    Shelf.objects.bulk_create(
        Shelf(bookcase=bookcase, number=n) for n in range(1, count + 1) if n not in existing
    )


def find_same_title(kind, author, name, language, exclude=None):
    """The title that is already in the catalogue, or None.

    A missing language matches any language, but two different languages are two titles (D6).
    """
    same = Title.objects.filter(match_key=Title.make_match_key(kind, author, name))
    if exclude:
        same = same.exclude(pk=exclude.pk)
    wanted = normalise(language)
    for title in same.order_by('pk'):
        if not wanted or not title.language or normalise(title.language) == wanted:
            return title
    return None


def search(query):
    """Copies that match every word of the query, in the title, author, category or edition.

    A copy is `inside` if a word of the query is found only in the middle of a longer word, as
    'sota' in 'talvisota'. These come last (D25), and why_found() tells where the word is.
    """
    words = normalise(query).split()
    if not words:
        return Copy.objects.none()
    titles = best = Title.objects.all()
    for word in words:
        titles = titles.filter(_has('contains', word))
        best = best.filter(_has('startswith', word) | _has('contains', f' {word}'))
    same_isbn = Q(isbn__in=isbn_forms(''.join(words)))
    found = Q(title__in=titles) | same_isbn
    at_start = Q(title__in=best) | same_isbn
    return (
        Copy.objects.filter(found)
        .annotate(inside=Case(When(at_start, then=False), default=True))
        .select_related('title', 'shelf__bookcase')
        .prefetch_related('title__categories')
        .order_by('inside', 'title__author', 'title__name', 'pk')
    )


def _has(lookup, text):
    """The text is in the title, the author or a category."""
    in_category = Title.objects.filter(**{f'categories__search_text__{lookup}': text})
    return Q(**{f'search_text__{lookup}': text}) | Q(pk__in=in_category)


def by_author(name):
    """Copies of the titles that have every word of the name in the author."""
    words = set(normalise(name).split())
    return _by_authors(lambda author: words and words <= set(normalise(author).split()))


def by_surname(name):
    """Copies of the titles that have only the surname of this name as an author (D27).

    'Murakami' for 'Haruki Murakami', and 'Le Guin' for 'Ursula K. Le Guin'.
    """
    full = normalise(name)
    return _by_authors(
        lambda author: any(
            full.endswith(f' {surname}') for surname in map(normalise, author_names(author))
        )
    )


def _by_authors(wanted):
    titles = [pk for pk, author in Title.objects.values_list('pk', 'author') if wanted(author)]
    return (
        Copy.objects.filter(title__in=titles)
        .select_related('title', 'shelf__bookcase')
        .order_by('title__name', 'pk')
    )


def why_found(title, query):
    """Where the words of the query are inside longer words: ['subject: hiukkasfysiikka']."""
    categories = title.categories.all()
    texts = [title.search_text, *(category.search_text for category in categories)]
    reasons = []
    for word in normalise(query).split():
        if any(f' {word}' in f' {text}' for text in texts):
            continue
        places = [
            f'{label}: {part}'
            for label, text in (('title', title.name), ('author', title.author))
            for part in text.split()
            if word in normalise(part)
        ] + [
            f'{category.get_kind_display().lower()}: {category}'
            for category in categories
            if word in category.search_text
        ]
        # One place is enough to explain the word.
        reasons += [place for place in places[:1] if place not in reasons]
    return reasons


def summaries(bookcases):
    """What is in each bookcase (D14), by bookcase id.

    For example '241 books (35, 36, 38, 36, 16, 48, 32), map on shelf 4'.
    """
    shelves = defaultdict(list)
    for bookcase_id, number in Shelf.objects.filter(bookcase__in=bookcases).values_list(
        'bookcase_id', 'number'
    ):
        shelves[bookcase_id].append(number)
    counts = defaultdict(lambda: defaultdict(dict))
    rows = (
        Copy.objects.filter(shelf__bookcase__in=bookcases)
        .order_by()
        .values_list('shelf__bookcase_id', 'title__kind', 'shelf__number')
        .annotate(n=Count('pk'))
    )
    for bookcase_id, kind, number, n in rows:
        counts[bookcase_id][kind][number] = n
    return {b.pk: _summary(sorted(shelves[b.pk]), counts[b.pk]) for b in bookcases}


def _summary(shelf_numbers, counts):
    books = counts.get(Title.Kind.BOOK, {})
    total = sum(books.values())
    parts = [f'{total} book' + ('' if total == 1 else 's')]
    if total:
        parts[0] += ' (' + ', '.join(str(books.get(n, 0)) for n in shelf_numbers) + ')'
    for kind in Title.Kind:
        if kind == Title.Kind.BOOK or not counts.get(kind):
            continue
        n, places = sum(counts[kind].values()), sorted(counts[kind])
        name = kind.label.lower() if n == 1 else f'{n} {kind.label.lower()}s'
        where = 'shelf' if len(places) == 1 else 'shelves'
        parts.append(f'{name} on {where} ' + ', '.join(map(str, places)))
    return ', '.join(parts)


def back_up(folder=None):
    """Copy the whole catalogue to a new file and return its path.

    SQLite's own backup is used, so it is safe while the catalogue is in use.
    """
    if connection.in_atomic_block:
        # SQLite would wait for this connection's own changes, for ever.
        raise RuntimeError('A backup cannot be made inside a transaction.')
    folder = Path(folder or settings.BACKUP_DIR)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = timezone.localtime().strftime('%Y-%m-%d-%H%M%S-%f')
    path = folder / f'catalogue-{stamp}.sqlite3'
    connection.ensure_connection()
    target = sqlite3.connect(path)
    try:
        connection.connection.backup(target)
        if target.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise RuntimeError(f'The backup {path} is damaged.')
    finally:
        target.close()
    return path
