"""From a photo to an approved shelf."""

import shutil
from contextlib import contextmanager

from django.db import transaction
from django.utils import timezone

from . import images, jobs, lookups, services
from .models import MOST_SHELVES, Copy, Photo, ShelfReading, Title

Status = ShelfReading.Status
UNFINISHED = [Status.WAITING, Status.READING, Status.FAILED, Status.READY]


class LayoutError(Exception):
    """The shelves cannot be read as they are marked. The text can be shown to the user."""


@transaction.atomic
def add_photo(bookcase, upload):
    """Store an uploaded photo and find its shelves."""
    photo = Photo.objects.create(bookcase=bookcase, file_name=upload.name[-200:])
    with stored_files(photo, upload):
        photo.layout = images.find_shelves(photo.full)
        photo.save()
    return photo


@contextmanager
def stored_files(photo, upload):
    """Store the files of a new photo. If anything fails inside, they are removed.

    The transaction takes back the row, but not the files.
    """
    _skip_used_numbers(photo)
    photo.folder.mkdir(parents=True)
    try:
        original = photo.folder / 'original'
        with open(original, 'wb') as file:
            for chunk in upload.chunks():
                file.write(chunk)
        images.prepare(original, photo.full, photo.preview)
        yield
    except Exception:
        shutil.rmtree(photo.folder, ignore_errors=True)
        raise


def _skip_used_numbers(photo):
    """Give a new photo the next free number, if there is already a folder with its number.

    After a backup is restored, the folders of later photos are still on the disk. They are left
    alone, because the later catalogue may be taken back into use (D33).
    """
    if photo.folder.exists():
        used = [int(f.name) for f in photo.folder.parent.iterdir() if f.name.isdecimal()]
        # Not photo.delete(), which would also remove the folder.
        type(photo).objects.filter(pk=photo.pk).delete()
        photo.pk = max(used) + 1
        photo.save(force_insert=True)


def suggest_first_shelf(bookcase):
    """The number after the last shelf that was sent to Claude from this bookcase (D16)."""
    readings = ShelfReading.objects.filter(shelf__bookcase=bookcase)
    last = readings.order_by('-photo__created', '-photo_id', '-shelf__number').first()
    count = bookcase.shelves.count()
    if last and last.shelf.number < count:
        return last.shelf.number + 1
    if last:
        empty = bookcase.shelves.filter(copies=None, readings=None).order_by('number').first()
        if empty:
            return empty.number
    return 1


def shelf_states(bookcase):
    """What each shelf already has, by number, so that nothing is replaced without asking."""
    states = {}
    for shelf in bookcase.shelves.order_by('number'):
        items = shelf.copies.count()
        if items:
            states[shelf.number] = f'has {items} item{"" if items == 1 else "s"} already'
        elif shelf.readings.filter(status__in=UNFINISHED).exists():
            states[shelf.number] = 'has a reading that is not saved yet'
        else:
            states[shelf.number] = ''
    return states


def check_layout(layout):
    """Return the layout with the shelves from top to bottom, or raise LayoutError."""
    try:
        left, right = float(layout['left']), float(layout['right'])
        shelves = [
            {'top': float(shelf['top']), 'bottom': float(shelf['bottom'])}
            for shelf in layout['shelves']
        ]
    except (KeyError, TypeError, ValueError):
        raise LayoutError('The marked shelves could not be understood. Mark them again.') from None
    if not shelves:
        raise LayoutError('Mark at least one shelf.')
    if not 0 <= left < right <= 1 or right - left < 0.05:
        raise LayoutError('The left side must be to the left of the right side.')
    for shelf in shelves:
        if not 0 <= shelf['top'] < shelf['bottom'] <= 1 or shelf['bottom'] - shelf['top'] < 0.02:
            raise LayoutError('One of the shelves is too low to read.')
    shelves.sort(key=lambda shelf: shelf['top'] + shelf['bottom'])
    return {'left': left, 'right': right, 'shelves': shelves}


@transaction.atomic
def start_reading(photo, layout, first, replace=(), add=()):
    """Send the marked shelves to Claude.

    `replace` holds the numbers that may be read again, and `add` the numbers of new shelves
    below the last one, which the page has shown as new.
    """
    if photo.readings.exists():
        raise LayoutError('This photo has already been sent to Claude.')
    layout = check_layout(layout)
    states = shelf_states(photo.bookcase)
    numbers = range(first, first + len(layout['shelves']))
    new = set(range(len(states) + 1, numbers[-1] + 1))
    if first < 1 or numbers[-1] > MOST_SHELVES or not new <= set(add) & set(numbers):
        raise LayoutError(
            f'{photo.bookcase} has {len(states)} shelves, but the last one marked would be '
            f'shelf {numbers[-1]}. Remove a frame or change the first one.'
        )
    taken = [number for number in numbers if states.get(number) and number not in replace]
    if taken:
        raise LayoutError(
            f'Shelf {taken[0]} {states[taken[0]]}. Remove it here, or choose to read it again.'
        )
    if new:
        services.set_shelf_count(photo.bookcase, numbers[-1])
    photo.layout = layout
    photo.save()
    readings = []
    for number, marked in zip(numbers, layout['shelves'], strict=True):
        shelf = photo.bookcase.shelves.get(number=number)
        shelf.readings.filter(status__in=UNFINISHED).delete()
        box = [layout['left'], marked['top'], layout['right'], marked['bottom']]
        readings.append(ShelfReading.objects.create(photo=photo, shelf=shelf, box=box))
    jobs.start(readings)
    return readings


def is_interrupted(reading):
    """The server stopped while this shelf was waiting or being read."""
    return reading.status in (Status.WAITING, Status.READING) and not jobs.is_active(reading)


@transaction.atomic
def try_again(reading):
    if reading.status == Status.FAILED or is_interrupted(reading):
        reading.status, reading.error = Status.WAITING, ''
        reading.save()
        jobs.start([reading])


def reasons_to_check(item):
    """Why a book is marked (D11). An empty list means that it is not."""
    if item['status'] == 'unreadable' or not item['title'].strip():
        return ['No title could be read']
    reasons = []
    if item['status'] != 'read':
        reasons.append('Claude was not sure')
    # Magazines, maps and notebooks seldom have an author.
    if item['kind'] == Title.Kind.BOOK and not item['author'].strip():
        reasons.append('No author')
    return reasons


@transaction.atomic
def save_reading(reading, plan):
    """Put the approved list on the shelf, in this order (D19, D20).

    A book that was already in the catalogue keeps its copy, with its title, ISBN and other
    details. Books that were not seen go to the holding shelf.
    """
    ready = ShelfReading.objects.filter(pk=reading.pk, status=Status.READY)
    if not ready.update(status=Status.SAVED, saved=timezone.now()):
        raise LayoutError('This list has already been saved.')
    copies = []
    for copy, line in plan.order():
        if line:
            copy = copy or Copy(title=line.title or _title_for(line.row))
            copy.publisher = copy.publisher or line.row['publisher']
            if not line.settled:
                # For a known book the page does not show the note, which is Claude's description.
                copy.note = line.row['note']
        copies.append(copy)
    services.arrange(reading.shelf, copies, plan.not_seen)
    lookups.request(lookups.not_looked_up().filter(copies__shelf=reading.shelf).distinct())


def _title_for(row):
    name = row['name'].strip()
    data = {'kind': row['kind'], 'author': row['author'].strip(), 'language': ''}
    if not name:
        # Two unknown books are not two copies of the same title.
        return Title.objects.create(name=Title.UNKNOWN, **data)
    return services.find_same_title(name=name, **data) or Title.objects.create(name=name, **data)
