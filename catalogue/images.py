"""Shelf photos: open them, find the shelves and cut them out.

The work is done by a small Swift program that uses macOS's own image tools. It is the only
part of the system that needs a Mac. To run it elsewhere, replace the three functions.
"""

import hashlib
import json
import os
import subprocess
import threading
from pathlib import Path

from django.conf import settings

SOURCE = Path(__file__).parent / 'mac' / 'shelfphoto.swift'
_compiling = threading.Lock()


class PhotoError(Exception):
    """Something is wrong with the photo or the tool. The text can be shown to the user."""


def prepare(photo, full, preview):
    """Save the photo upright as JPEG, in full size and as a preview."""
    _run('open', photo, full, preview)


def find_shelves(full):
    """Return {'left': 0.1, 'right': 0.9, 'shelves': [{'top': 0.1, 'bottom': 0.4}, ...]}.

    Shelves that are cut off at the top or bottom of the photo are left out (D16).
    """
    return _run('find', full)


def cut_shelf(full, folder, box):
    """Cut out one shelf. Return the whole shelf and the pieces to read, from left to right."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    _run('cut', full, folder, *(f'{value:.5f}' for value in box))
    return folder / 'shelf.jpg', [folder / f'piece-{name}.jpg' for name in 'abc']


def _run(*arguments):
    command = [_program(), *map(str, arguments)]
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        raise PhotoError('Handling the photo took too long.') from None
    if done.returncode:
        raise PhotoError(done.stderr.strip() or 'The photo could not be handled.')
    return json.loads(done.stdout)


def _program():
    """Compile the Swift program on first use, and again when its source changes."""
    version = hashlib.sha256(SOURCE.read_bytes()).hexdigest()[:12]
    program = Path(settings.DATA_DIR) / 'bin' / f'shelfphoto-{version}'
    with _compiling:
        if not program.exists():
            program.parent.mkdir(parents=True, exist_ok=True)
            unfinished = program.with_suffix(f'.{os.getpid()}')
            try:
                done = subprocess.run(
                    ['swiftc', '-O', str(SOURCE), '-o', str(unfinished)],
                    capture_output=True, text=True, timeout=300,
                )  # fmt: skip
            except FileNotFoundError:
                raise PhotoError(
                    "Apple's developer tools are missing. Install them with: xcode-select --install"
                ) from None
            if done.returncode:
                raise PhotoError(f'The photo tool could not be built: {done.stderr[:300]}')
            unfinished.rename(program)
    return str(program)
