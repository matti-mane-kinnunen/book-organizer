"""Pictures of rooms, on which the shelf of a book is shown (D26)."""

from django.db import transaction

from .models import Bookcase, Outline, Picture
from .photos import stored_files


class OutlineError(Exception):
    """The marked bookcases cannot be saved. The text can be shown to the user."""


@transaction.atomic
def add_picture(name, upload):
    picture = Picture.objects.create(name=name, file_name=upload.name[-200:])
    with stored_files(picture, upload):
        pass
    return picture


def even_lines(count):
    return [number / count for number in range(1, count)]


@transaction.atomic
def save_outlines(picture, marked):
    """Replace the outlines of a picture: {bookcase id: {'corners': [...], 'lines': [...]}}."""
    bookcases = {str(b.pk): b for b in Bookcase.objects.prefetch_related('shelves')}
    try:
        checked = {
            bookcases[pk]: _check(bookcases[pk], outline['corners'], outline['lines'])
            for pk, outline in marked.items()
            # A bookcase that was removed while the page was open.
            if pk in bookcases
        }
    except (AttributeError, KeyError, TypeError, ValueError):
        raise OutlineError('The marked bookcases could not be understood. Mark them again.') from None
    picture.outlines.exclude(bookcase__in=checked).delete()
    for bookcase, outline in checked.items():
        Outline.objects.update_or_create(picture=picture, bookcase=bookcase, defaults=outline)


def _check(bookcase, corners, lines):
    corners = [[float(x), float(y)] for x, y in corners]
    lines = [float(line) for line in lines]
    top_left, top_right, bottom_right, bottom_left = corners
    if (
        not all(0 <= value <= 1 for corner in corners for value in corner)
        or not all(_turn(corners[i - 2], corners[i - 1], corners[i]) > 0 for i in range(4))
        or top_left[1] + top_right[1] >= bottom_left[1] + bottom_right[1]
        or top_left[0] + bottom_left[0] >= top_right[0] + bottom_right[0]
    ):
        raise OutlineError(f'The corners of {bookcase} are not in their places. Mark it again.')
    if len(lines) != len(bookcase.shelves.all()) - 1:
        raise OutlineError(f'The number of shelves in {bookcase} has changed. Check its lines.')
    heights = [0, *lines, 1]
    if not all(upper < lower for upper, lower in zip(heights, heights[1:])):
        raise OutlineError(f'The shelf lines of {bookcase} are not in order. Mark it again.')
    return {'corners': corners, 'lines': lines}


def _turn(a, b, c):
    """More than 0 if the way from a through b to c turns clockwise."""
    return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])


def add_places(copies):
    """Give each copy `where`: its shelf on a picture, or None.

    If the bookcase is on many pictures, the one where it is largest is used.
    """
    wanted = {copy.shelf.bookcase_id for copy in copies if copy.shelf}
    best = {}
    for outline in (
        Outline.objects.filter(bookcase__in=wanted)
        .select_related('picture', 'bookcase')
        .prefetch_related('bookcase__shelves')
        .order_by('pk')
    ):
        known = best.get(outline.bookcase_id)
        if not known or _area(outline.corners) > _area(known.corners):
            best[outline.bookcase_id] = outline
    for copy in copies:
        outline = copy.shelf and best.get(copy.shelf.bookcase_id)
        copy.where = _place(outline, copy.shelf) if outline else None
    return copies


def _place(outline, shelf):
    # The lines are of no use if shelves have been added or removed after marking.
    exact = len(outline.lines) == len(outline.bookcase.shelves.all()) - 1
    heights = [0, *outline.lines, 1]
    upper, lower = (heights[shelf.number - 1], heights[shelf.number]) if exact else (0, 1)
    top_left, top_right, bottom_right, bottom_left = outline.corners
    points = [
        _between(top_left, bottom_left, upper), _between(top_right, bottom_right, upper),
        _between(top_right, bottom_right, lower), _between(top_left, bottom_left, lower),
    ]  # fmt: skip
    left, right = min(x for x, _ in points), max(x for x, _ in points)
    return {
        'picture': outline.picture,
        'exact': exact,
        'points': ' '.join(f'{x:.4f},{y:.4f}' for x, y in points),
        # The name is written above the shelf, but not outside the picture.
        'side': f'left: {left * 100:.2f}%' if left < 0.5 else f'right: {(1 - right) * 100:.2f}%',
        'top': f'{max(min(y for _, y in points) * 100, 8):.2f}%',
    }


def _between(start, end, part):
    return [a + (b - a) * part for a, b in zip(start, end, strict=True)]


def _area(corners):
    pairs = zip(corners, corners[1:] + corners[:1], strict=True)
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in pairs)) / 2
