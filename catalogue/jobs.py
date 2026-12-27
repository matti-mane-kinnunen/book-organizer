"""Reading shelves in the background, inside the web server.

This is enough for one user on one computer. If the server stops, unfinished readings show as
interrupted and can be started again.
"""

import logging
from concurrent.futures import ThreadPoolExecutor

from django.db import close_old_connections, connection, transaction
from django.db.models import F

from . import claude, images
from .models import ShelfReading

log = logging.getLogger(__name__)
Status = ShelfReading.Status

_pool = ThreadPoolExecutor(max_workers=3, thread_name_prefix='reading')
_active = set()


def start(readings):
    """Read these shelves once the current transaction is saved."""
    ids = [reading.pk for reading in readings]

    def submit():
        _active.update(ids)
        for pk in ids:
            _pool.submit(_work, pk)

    transaction.on_commit(submit)


def is_active(reading):
    return reading.pk in _active


def _work(pk):
    close_old_connections()
    try:
        read(pk)
    except Exception:
        log.exception('Reading %s failed', pk)
        _update(pk, status=Status.FAILED, error='Something went wrong. The details are in the log.')
    finally:
        _active.discard(pk)
        connection.close()


def read(pk):
    """Cut out the shelf, have Claude read it and store the answer."""
    # Only one worker gets the reading, so that a shelf is not paid for twice.
    claimed = ShelfReading.objects.filter(pk=pk, status=Status.WAITING)
    if not claimed.update(status=Status.READING, error=''):
        return
    reading = ShelfReading.objects.select_related('photo').get(pk=pk)
    try:
        _, pieces = images.cut_shelf(reading.photo.full, reading.folder, reading.box)
        answer = claude.read_shelf(pieces)
    except images.PhotoError as error:
        _update(pk, status=Status.FAILED, error=str(error)[:500])
        return
    except claude.ReadingError as error:
        _update(pk, status=Status.FAILED, error=str(error)[:500], **_paid(error))
        return
    _update(
        pk,
        status=Status.READY,
        items=answer.items,
        model=answer.model,
        **_paid(answer),
    )


def _paid(answer):
    """The tokens of this answer, added to those of the earlier tries of the same shelf."""
    return {
        'input_tokens': F('input_tokens') + answer.input_tokens,
        'output_tokens': F('output_tokens') + answer.output_tokens,
    }


def _update(pk, **values):
    # The reading may have been removed while Claude was working.
    ShelfReading.objects.filter(pk=pk).update(**values)
