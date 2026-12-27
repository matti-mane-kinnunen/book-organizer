import shutil
from pathlib import Path

from django.conf import settings
from django.db import models, transaction
from django.urls import reverse

from .text import normalise


# In one bookcase.
MOST_SHELVES = 30


class Room(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Bookcase(models.Model):
    """A part of a bookcase between two uprights, such as b-1 (D4).

    The label can change. It is not the identity of the bookcase.
    """

    label = models.CharField(max_length=50, unique=True)
    room = models.ForeignKey(
        Room, on_delete=models.PROTECT, null=True, blank=True, related_name='bookcases'
    )
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['label']

    def __str__(self):
        return self.label

    def get_absolute_url(self):
        return reverse('bookcase', args=[self.pk])


class Shelf(models.Model):
    """One board, numbered from the top. The topic is only a note (D4)."""

    bookcase = models.ForeignKey(Bookcase, on_delete=models.CASCADE, related_name='shelves')
    number = models.PositiveSmallIntegerField()
    note = models.CharField('topic', max_length=200, blank=True)

    class Meta:
        ordering = ['bookcase__label', 'number']
        verbose_name_plural = 'shelves'
        constraints = [
            models.UniqueConstraint(fields=['bookcase', 'number'], name='one_shelf_per_number')
        ]

    def __str__(self):
        return f'{self.bookcase.label}, shelf {self.number}'

    def get_absolute_url(self):
        return reverse('shelf', args=[self.pk])


class Category(models.Model):
    """A category from Finna (D17). Finna has three kinds, and all of them are kept."""

    class Kind(models.TextChoices):
        LIBRARY_CLASS = 'class', 'Library class'
        GENRE = 'genre', 'Genre'
        SUBJECT = 'subject', 'Subject'

    kind = models.CharField(max_length=10, choices=Kind)
    code = models.CharField(max_length=20, blank=True)
    name = models.CharField(max_length=200, blank=True)
    search_text = models.CharField(max_length=250, editable=False)

    class Meta:
        ordering = ['kind', 'code', 'name']
        verbose_name_plural = 'categories'
        constraints = [
            models.UniqueConstraint(fields=['kind', 'code', 'name'], name='one_category_each')
        ]

    def __str__(self):
        return f'{self.code} {self.name}'.strip()

    def get_absolute_url(self):
        return reverse('category', args=[self.pk])

    def save(self, **kwargs):
        self.search_text = normalise(f'{self.code} {self.name}')
        super().save(**kwargs)


class Title(models.Model):
    """What a book is. A translation is a separate title (D6)."""

    class Kind(models.TextChoices):
        BOOK = 'book', 'Book'
        MAGAZINE = 'magazine', 'Magazine'
        MAP = 'map', 'Map'
        NOTEBOOK = 'notebook', 'Notebook'

    # The name of a book that could not be read.
    UNKNOWN = 'Unknown book'

    kind = models.CharField(max_length=10, choices=Kind, default=Kind.BOOK)
    author = models.CharField(max_length=300, blank=True)
    name = models.CharField('title', max_length=500)
    language = models.CharField(max_length=50, blank=True)
    categories = models.ManyToManyField(Category, blank=True, related_name='titles')
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    # Filled in by save(). Do not change titles with QuerySet.update().
    search_text = models.TextField(editable=False)
    match_key = models.CharField(max_length=900, editable=False, db_index=True)

    class Meta:
        ordering = ['author', 'name']

    def __str__(self):
        return f'{self.author}: {self.name}' if self.author else self.name

    def get_absolute_url(self):
        return reverse('title', args=[self.pk])

    @staticmethod
    def make_match_key(kind, author, name):
        return '|'.join([kind, normalise(author), normalise(name)])

    def save(self, **kwargs):
        self.search_text = normalise(f'{self.author} {self.name}')
        self.match_key = self.make_match_key(self.kind, self.author, self.name)
        super().save(**kwargs)


class Lookup(models.Model):
    """What Finna and Open Library know about a title (D2, D11)."""

    class Status(models.TextChoices):
        WAITING = 'waiting', 'Waiting'
        FOUND = 'found', 'Found'
        CHECK = 'check', 'To check'
        MISSING = 'missing', 'Not found'
        FAILED = 'failed', 'Failed'
        # Matti looked at it and said that none of the suggestions is right.
        LEFT = 'left', 'Left as it is'

    title = models.OneToOneField(Title, on_delete=models.CASCADE, related_name='lookup')
    status = models.CharField(max_length=10, choices=Status, default=Status.WAITING, db_index=True)
    # Records of this book, or suggestions if the status is 'check'. See sources.py for the form.
    records = models.JSONField(default=list)
    error = models.CharField(max_length=300, blank=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['title__author', 'title__name']

    def __str__(self):
        return f'{self.title}: {self.get_status_display()}'


class Author(models.Model):
    """The countries of an author (D30). The books have only the name of the author."""

    class Status(models.TextChoices):
        WAITING = 'waiting', 'Waiting'
        FOUND = 'found', 'Found'
        CHECK = 'check', 'To check'
        MISSING = 'missing', 'Not found'
        # Matti chose a suggestion or typed the countries, or said that there is none.
        HAND = 'hand', 'By hand'

    # The normalised name. See authors.keys().
    key = models.CharField(max_length=300, unique=True)
    name = models.CharField(max_length=300)
    status = models.CharField(max_length=10, choices=Status, default=Status.WAITING, db_index=True)
    # ['Germany', 'Switzerland']
    countries = models.JSONField(default=list)
    # The person in Wikidata, and the people with the same name. See authors.choose() for the form.
    person = models.JSONField(null=True)
    people = models.JSONField(default=list)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Copy(models.Model):
    """A physical copy: where it is and which edition it is, if known (D1, D6)."""

    class Away(models.TextChoices):
        """Why a copy is on the holding shelf (D19)."""

        NOT_SEEN = 'not_seen', 'Not seen in a new photo'
        REMOVED = 'removed', 'Removed by you'

    title = models.ForeignKey(Title, on_delete=models.CASCADE, related_name='copies')
    # A shelf with books on it cannot be deleted.
    shelf = models.ForeignKey(
        Shelf, on_delete=models.PROTECT, null=True, blank=True, related_name='copies'
    )
    # Only for a copy without a shelf. Empty if it has never had one.
    away = models.CharField(max_length=10, choices=Away, blank=True, editable=False)
    # Counted from the left, then piles from the top. Change it with services.place().
    position = models.PositiveIntegerField(null=True, blank=True, editable=False)
    isbn = models.CharField('ISBN', max_length=13, blank=True)
    year = models.PositiveSmallIntegerField(null=True, blank=True)
    publisher = models.CharField(max_length=200, blank=True)
    note = models.CharField(max_length=300, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['shelf__bookcase__label', 'shelf__number', 'position', 'pk']
        verbose_name_plural = 'copies'

    def __str__(self):
        return str(self.title)

    @property
    def place(self):
        if self.shelf:
            return f'{self.shelf}, no. {self.position}'
        return 'Holding shelf' if self.away else 'No place yet'

    @property
    def previous_places(self):
        """The two shelves where the copy was before, the latest first."""
        return list(self.moves.all())[:2]


class Move(models.Model):
    """A shelf that a copy has left."""

    copy = models.ForeignKey(Copy, on_delete=models.CASCADE, related_name='moves')
    shelf = models.ForeignKey(Shelf, on_delete=models.SET_NULL, null=True, related_name='+')
    # The name of the shelf at that time, in case the shelf is removed.
    name = models.CharField(max_length=100)
    left = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-pk']

    def __str__(self):
        return str(self.shelf) if self.shelf else self.name


class StoredPhoto(models.Model):
    """A photo whose files are in a folder of its own. The files are removed with the row."""

    file_name = models.CharField(max_length=200)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True

    def delete(self, **kwargs):
        folder = self.folder
        result = super().delete(**kwargs)
        transaction.on_commit(lambda: shutil.rmtree(folder, ignore_errors=True))
        return result

    @property
    def full(self):
        return self.folder / 'full.jpg'

    @property
    def preview(self):
        return self.folder / 'preview.jpg'


class Photo(StoredPhoto):
    """A photo of two or three shelves of a bookcase (D15)."""

    bookcase = models.ForeignKey(Bookcase, on_delete=models.CASCADE, related_name='photos')
    # Where the shelves are, as fractions of the photo: {'left', 'right', 'shelves': [{'top', 'bottom'}]}
    layout = models.JSONField(default=dict)

    class Meta:
        ordering = ['-created', '-pk']

    def __str__(self):
        return f'{self.file_name} of {self.bookcase}'

    def get_absolute_url(self):
        return reverse('photo', args=[self.pk])

    @property
    def folder(self):
        return Path(settings.PHOTO_DIR) / str(self.pk)


class ShelfReading(models.Model):
    """What Claude read on one shelf of a photo, before and after Matti's approval (D11)."""

    class Status(models.TextChoices):
        WAITING = 'waiting', 'Waiting'
        READING = 'reading', 'Being read'
        FAILED = 'failed', 'Failed'
        READY = 'ready', 'Ready to check'
        SAVED = 'saved', 'Saved'

    photo = models.ForeignKey(Photo, on_delete=models.CASCADE, related_name='readings')
    shelf = models.ForeignKey(Shelf, on_delete=models.CASCADE, related_name='readings')
    status = models.CharField(max_length=10, choices=Status, default=Status.WAITING)
    # Left, top, right and bottom, as fractions of the photo.
    box = models.JSONField()
    # Claude's original answer. It is not changed when the list is corrected.
    items = models.JSONField(default=list)
    error = models.CharField(max_length=500, blank=True)
    model = models.CharField(max_length=100, blank=True)
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    created = models.DateTimeField(auto_now_add=True)
    saved = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['shelf__number', '-pk']

    def __str__(self):
        return f'Reading of {self.shelf}'

    def get_absolute_url(self):
        return reverse('reading', args=[self.pk])

    @property
    def folder(self):
        return self.photo.folder / f'reading-{self.pk}'

    @property
    def image(self):
        return self.folder / 'shelf.jpg'

    @property
    def cost(self):
        """In dollars, from the token counts and the list prices."""
        return (
            self.input_tokens * settings.CLAUDE_INPUT_PRICE
            + self.output_tokens * settings.CLAUDE_OUTPUT_PRICE
        ) / 1_000_000


class Picture(StoredPhoto):
    """A picture of a room, on which the place of a book is shown (D26)."""

    name = models.CharField(max_length=100)
    bookcases = models.ManyToManyField(Bookcase, through='Outline', related_name='pictures')

    class Meta:
        ordering = ['name', 'pk']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('picture', args=[self.pk])

    @property
    def folder(self):
        return Path(settings.PHOTO_DIR) / 'rooms' / str(self.pk)


class Outline(models.Model):
    """Where a bookcase is on a picture of a room. Positions are fractions of the picture."""

    picture = models.ForeignKey(Picture, on_delete=models.CASCADE, related_name='outlines')
    bookcase = models.ForeignKey(Bookcase, on_delete=models.CASCADE, related_name='outlines')
    # [x, y] of the top left, top right, bottom right and bottom left corner.
    corners = models.JSONField()
    # The lines between the shelves from the top, as fractions of the way from top to bottom.
    lines = models.JSONField()

    class Meta:
        ordering = ['bookcase__label']
        constraints = [
            models.UniqueConstraint(fields=['picture', 'bookcase'], name='one_outline_per_picture')
        ]

    def __str__(self):
        return f'{self.bookcase} on {self.picture}'
