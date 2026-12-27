"""The search as one file, for computers that do not have the program (D40).

The file has the list of books, the pictures of the rooms and its own search in JavaScript. It is
opened in a browser and needs no internet connection. Notes about books are left out.
"""

from base64 import b64encode
from pathlib import Path

from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.safestring import mark_safe

from . import pictures
from .models import Category, Copy, Title
from .text import isbn_forms

STATIC = Path(__file__).parent / 'static' / 'catalogue'


def make():
    """Return the file as text."""
    return render_to_string('catalogue/search_file.html', {
        'made': timezone.localtime(),
        'data': collect(),
        'style': _read('style.css'),
        'rules': _read('search_rules.js'),
        'script': _read('search_file.js'),
    })  # fmt: skip


def collect():
    """Everything that the search needs, in the form that search_rules.js and search_file.js read."""
    copies = pictures.add_places(list(
        Copy.objects.select_related('title', 'shelf__bookcase__room')
        .prefetch_related('title__categories')
        .order_by('title__author', 'title__name', 'pk')
    ))  # fmt: skip
    images, shelves = {}, {}
    for copy in copies:
        if copy.shelf and copy.shelf_id not in shelves:
            shelves[copy.shelf_id] = _shelf(copy, images)
    return {
        'copies': [_copy(copy) for copy in copies],
        'categories': {
            category.pk: {
                'kind': category.get_kind_display().lower(),
                'name': str(category),
                'text': category.search_text,
            }
            for category in Category.objects.filter(titles__isnull=False).distinct()
        },
        'shelves': shelves,
        'pictures': {pk: image for pk, image in images.items() if image},
    }


def _copy(copy):
    title = copy.title
    return {
        'name': title.name,
        'author': title.author,
        'kind': '' if title.kind == Title.Kind.BOOK else title.get_kind_display(),
        'text': title.search_text,
        'categories': [category.pk for category in title.categories.all()],
        'isbn': sorted(isbn_forms(copy.isbn)),
        'place': copy.place,
        'shelf': copy.shelf_id,
    }


def _shelf(copy, images):
    """Where a shelf is. Its picture is added to the images, or None if the file is missing."""
    bookcase, where = copy.shelf.bookcase, copy.where
    if where:
        picture = where['picture']
        if picture.pk not in images:
            images[picture.pk] = _image(picture)
        where = where | {'picture': picture.pk} if images[picture.pk] else None
    return {
        'name': str(copy.shelf),
        'bookcase': bookcase.label,
        'about': ', '.join(filter(None, [bookcase.room and bookcase.room.name, bookcase.note])),
        'where': where,
    }


def _image(picture):
    try:
        return {'name': picture.name, 'jpeg': b64encode(picture.preview.read_bytes()).decode()}
    except FileNotFoundError:
        # A backup does not have the pictures (D22).
        return None


def _read(name):
    return mark_safe((STATIC / name).read_text(encoding='utf-8'))
