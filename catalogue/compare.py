"""What a list read from a photo means for the catalogue (D19, D20).

Each line of the list is a book that is still here, one that has moved here, or a new one. The
books of the shelf that are on no line were not seen. Claude does not write every title the same
way twice, so titles are also compared loosely.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from . import matching, services
from .models import Copy, ShelfReading, Title
from .text import normalise

HERE, MOVED, ASK, NEW, UNREADABLE = 'here', 'moved', 'ask', 'new', 'unreadable'
# How many books are suggested when Matti has to choose.
MOST = 4


@dataclass
class Line:
    """One item of the list. `row` has the text, and what Matti chose for it, if anything.

    The choice is 'copy-5' (this copy), 'title-5' (another copy of this title), 'new' (none of
    the suggested ones) or ''.
    """

    row: dict
    kind: str = NEW
    copy: Copy | None = None
    title: Title | None = None
    # False if the titles differ so much that Matti should look.
    sure: bool = True
    candidates: list = field(default_factory=list)
    settled: bool = False

    @property
    def name(self):
        return self.row['name'].strip()

    @property
    def author(self):
        return self.row['author'].strip()

    @property
    def choice(self):
        return self.row.get('match', '')

    @property
    def rejected(self):
        """Copies that were suggested, but Matti said that this is another book."""
        return set(self.row.get('offered', ())) if self.choice == 'new' else set()

    @property
    def offered(self):
        """What must not be suggested again if Matti turns it down."""
        now = [self.copy] if self.copy else self.candidates if self.kind == ASK else []
        return {copy.pk for copy in now} | set(self.row.get('offered', ()))


@dataclass
class Plan:
    lines: list
    not_seen: list
    # Books that are still here although they are on no line.
    still: list
    # Why the plan cannot be saved as it is.
    problems: list
    # True if it has something that Matti has not seen on the page.
    changed: bool

    def order(self):
        """The copies of the shelf, or None for a new one, with their lines."""
        order = [(line.copy, line) for line in self.lines]
        # From the last one, so that neighbours that both stay keep their order.
        for copy, neighbour in reversed(self.still):
            index = next((i for i, (c, _) in enumerate(order) if c and c.pk == neighbour), -1)
            order.insert(index + 1, (copy, None))
        return order


def make_plan(shelf, rows, shown=None, still=()):
    """Compare the rows with the catalogue.

    `shown` has the ids of the books that the page showed as not seen, and `still` the ones that
    Matti says are on the shelf. Without `shown` the plan is for showing the page.
    """
    lines = [Line(row) for row in rows]
    copies = list(Copy.objects.select_related('title', 'shelf__bookcase').order_by('position', 'pk'))
    here = [copy for copy in copies if copy.shelf_id == shelf.pk]
    # The holding shelf comes first: a book there is certainly not anywhere else.
    away = [copy for copy in copies if copy.shelf_id != shelf.pk]
    away.sort(key=lambda copy: copy.shelf_id is not None)
    free = {copy.pk: copy for copy in here + away}
    problems = []

    def settle(line, copy, sure=True):
        line.copy, line.sure = free.pop(copy.pk), sure
        line.kind = HERE if copy.shelf_id == shelf.pk else MOVED
        line.settled = True

    for line in lines:
        _apply_choice(line, free, settle, problems)
    readable = [line for line in lines if not line.settled and line.name]
    for line in readable:
        _settle_same(line, [c for c in here if c.pk in free], settle, _same_here)
    for line in readable:
        _settle_same(line, [c for c in away if c.pk in free], settle, _same_elsewhere)
    _settle_alike(readable, here, free, settle)
    _settle_unknown(lines, here, free, settle)
    index = _index(copy for copy in away if copy.pk in free)
    for line in readable:
        if not line.settled:
            line.candidates = _suggest(line, index)
            line.kind = ASK if line.candidates else NEW
            if line.kind == NEW:
                line.title = services.find_same_title(line.row['kind'], line.author, line.name, '')

    not_seen = [copy for copy in here if copy.pk in free]
    for line in lines:
        if not line.settled and not line.name:
            line.kind = UNREADABLE
            # Sorting keeps the order of the shelf among the others.
            line.candidates = sorted(
                not_seen, key=lambda copy: _authors(line.author, copy.title.author) is not True
            )
    if shown is None:
        return Plan(lines, not_seen, [], problems, True)

    changed = any(copy.pk not in shown for copy in not_seen)
    for line in lines:
        if line.kind == ASK and not line.choice:
            problems.append(f'Choose which book “{line.name}” is.')
        changed |= line.kind == ASK or (line.kind in (HERE, MOVED) and line.choice != _value(line))
    stays = [(copy, _left_neighbour(copy, here, free)) for copy in not_seen if copy.pk in still]
    not_seen = [copy for copy in not_seen if copy.pk not in still]
    return Plan(lines, not_seen, stays, problems, changed or bool(problems))


def _value(line):
    return f'copy-{line.copy.pk}'


def _apply_choice(line, free, settle, problems):
    kind, _, number = line.choice.partition('-')
    if not number.isdecimal():
        return
    if kind == 'copy':
        copy = free.get(int(number))
        if copy:
            settle(line, copy)
        else:
            problems.append(f'“{line.name or "The unreadable one"}” was given a book that is taken.')
            line.row['match'] = ''
    elif kind == 'title':
        line.title = Title.objects.filter(pk=number).first()
        line.settled = line.title is not None


def _settle_same(line, copies, settle, same):
    copy = next((c for c in copies if c.pk not in line.rejected and same(line, c.title)), None)
    if copy and not line.settled:
        settle(line, copy)


def _same_here(line, title):
    return _same_words(line, title) and _authors(line.author, title.author) is not False


def _same_elsewhere(line, title):
    """Strict, because the book is moved without asking (D20)."""
    key = Title.make_match_key(line.row['kind'], line.author, line.name)
    return key == title.match_key or (
        _same_words(line, title) and _authors(line.author, title.author) is True
    )


def _same_words(line, title):
    return matching.title_words(line.name) == matching.title_words(title.name)


def _settle_alike(lines, here, free, settle):
    """Give the most alike pairs of line and book to each other first."""
    pairs = []
    for number, line in enumerate(lines):
        if not line.settled:
            for copy in here:
                if copy.pk in free and copy.pk not in line.rejected:
                    pairs.append((_likeness(line, copy.title, here=True), number, copy))
    pairs = [pair for pair in pairs if pair[0]]
    pairs.sort(key=lambda pair: (-pair[0], pair[1], pair[2].position or 0))
    for likeness, number, copy in pairs:
        if not lines[number].settled and copy.pk in free:
            settle(lines[number], copy, sure=likeness >= 0.8)


def _settle_unknown(lines, here, free, settle):
    """Books that could not be read last time either. They cannot be told apart, so take them in order."""
    unknown = [copy for copy in here if copy.title.name == Title.UNKNOWN and copy.pk in free]
    for line in lines:
        if not line.settled and not line.name:
            copy = next((copy for copy in unknown if copy.pk not in line.rejected), None)
            if copy:
                unknown.remove(copy)
                settle(line, copy)


def _index(copies):
    """Copies by the beginnings of the words in their titles, so that each line is compared with few."""
    index = defaultdict(list)
    for copy in copies:
        if copy.title.name != Title.UNKNOWN:
            for start in _starts(copy.title.name):
                index[start].append(copy)
    return index


def _starts(name):
    return {word[:4] for word in matching.title_words(name)}


def _suggest(line, index):
    near = {copy.pk: copy for start in _starts(line.name) for copy in index.get(start, ())}
    scored = [(_likeness(line, c.title), c) for c in near.values() if c.pk not in line.rejected]
    scored = sorted((pair for pair in scored if pair[0]), key=lambda pair: (-pair[0], pair[1].pk))
    return [copy for _, copy in scored[:MOST]]


def _likeness(line, title, here=False):
    """From 0 (another book) to 1. Only books of the same shelf may have another author."""
    if title.name == Title.UNKNOWN:
        return 0
    authors = _authors(line.author, title.author)
    words, other = matching.title_words(line.name), matching.title_words(title.name)
    if authors is False:
        # One of the authors may have been misread, or be an editor.
        return 0.5 if here and words == other and len(words) > 1 else 0
    if matching.same_title(line.name, title.name):
        return (1 if authors else 0.9) - (0 if words == other else 0.05)
    ratio = SequenceMatcher(None, ' '.join(words), ' '.join(other)).ratio()
    part = authors and (set(words) <= set(other) or set(other) <= set(words))
    if part or matching.similar_title(line.name, title.name):
        return max(ratio, 0.5)
    return 0


def _authors(one, two):
    """True if the authors are the same, False if they are not, None if one is missing."""
    if not one or not two:
        return None
    if normalise(one) == normalise(two):
        return True
    return matching.same_author(one, matching.split_authors(two)) or matching.same_author(
        two, matching.split_authors(one)
    )


def _left_neighbour(copy, here, free):
    """The nearest book to the left that is on the new list, or None."""
    before = here[: here.index(copy)]
    return next((c.pk for c in reversed(before) if c.pk not in free), None)


def read_elsewhere(reading, copies):
    """Where else these books were read in lists that are not saved yet, by copy id."""
    found = {}
    others = ShelfReading.objects.filter(status=ShelfReading.Status.READY).exclude(pk=reading.pk)
    for other in others.select_related('shelf__bookcase'):
        for item in other.items:
            line = Line({'name': item['title'], 'author': item['author'], 'kind': item['kind']})
            for copy in copies:
                if line.name and _same_elsewhere(line, copy.title):
                    found.setdefault(copy.pk, other.shelf)
    return found
