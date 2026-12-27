from django import forms
from django.db import transaction

from . import services
from .models import MOST_SHELVES, Bookcase, Copy, Room, Shelf, Title
from .text import clean_isbn, normalise


class ShelfField(forms.ModelChoiceField):
    def __init__(self, **kwargs):
        super().__init__(
            queryset=Shelf.objects.select_related('bookcase'),
            required=False,
            empty_label='No place yet',
            **kwargs,
        )


class BookcaseForm(forms.ModelForm):
    # A real list: the suggestions of a text field do not open in every browser.
    room = forms.ModelChoiceField(Room.objects.all(), required=False, empty_label='No room')
    new_room = forms.CharField(
        label='Or a new room', max_length=100, required=False, help_text='Leave empty to use the list.'
    )
    shelf_count = forms.IntegerField(
        label='Number of shelves', min_value=1, max_value=MOST_SHELVES, help_text='Counted from the top.'
    )

    class Meta:
        model = Bookcase
        fields = ['label', 'note']
        labels = {'label': 'Name'}
        help_texts = {'label': 'For example b-1.'}

    field_order = ['label', 'room', 'new_room', 'shelf_count', 'note']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial['room'] = self.instance.room_id
            self.initial['shelf_count'] = self.instance.shelves.count()
        else:
            # Bookcases are usually added one room at a time.
            last = Bookcase.objects.order_by('pk').last()
            self.initial['room'] = last.room_id if last else None
        if not Room.objects.exists():
            del self.fields['room']
            self.fields['new_room'].label, self.fields['new_room'].help_text = 'Room', ''

    def clean(self):
        data = super().clean()
        count = data.get('shelf_count')
        if count and self.instance.pk:
            used = Copy.objects.filter(shelf__bookcase=self.instance, shelf__number__gt=count)
            first = used.order_by('shelf__number').first()
            if first:
                self.add_error(
                    'shelf_count',
                    f'Shelf {first.shelf.number} has books on it. Move them first.',
                )
        return data

    @transaction.atomic
    def save(self):
        self.instance.room = self.cleaned_data.get('room')
        name = self.cleaned_data['new_room']
        if name:
            # 'living room' is the same as 'Living room'.
            same = [room for room in Room.objects.all() if normalise(room.name) == normalise(name)]
            self.instance.room = same[0] if same else Room.objects.create(name=name)
        bookcase = super().save()
        services.set_shelf_count(bookcase, self.cleaned_data['shelf_count'])
        return bookcase


class ShelfForm(forms.ModelForm):
    class Meta:
        model = Shelf
        fields = ['note']


class TitleForm(forms.ModelForm):
    class Meta:
        model = Title
        fields = ['name', 'author', 'language', 'kind']

    def clean(self):
        data = super().clean()
        if data.get('name') and data.get('kind'):
            same = services.find_same_title(
                data['kind'], data['author'], data['name'], data['language'], self.instance
            )
            if same:
                raise forms.ValidationError(
                    'The catalogue already has this title as another entry. '
                    'Add a copy to that one and remove this one.'
                )
        return data


class CopyForm(forms.ModelForm):
    shelf = ShelfField()
    position = forms.IntegerField(
        min_value=1, required=False, help_text='From the left. Leave empty to put it last.'
    )

    class Meta:
        model = Copy
        fields = ['isbn', 'year', 'publisher', 'note']

    field_order = ['shelf', 'position', 'isbn', 'year', 'publisher', 'note']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Room for the hyphens. They are removed before saving.
        self.fields['isbn'].max_length = 30
        self.fields['isbn'].validators = []
        self.fields['isbn'].widget.attrs['maxlength'] = 30
        self.fields['year'].min_value = 1000
        if self.instance.pk:
            self.initial['shelf'] = self.instance.shelf_id
            self.initial['position'] = self.instance.position

    def clean_isbn(self):
        text = self.cleaned_data['isbn']
        if not text:
            return ''
        try:
            return clean_isbn(text)
        except ValueError as error:
            raise forms.ValidationError(str(error)) from None

    def clean_year(self):
        year = self.cleaned_data['year']
        if year is not None and not 1000 <= year <= 2100:
            raise forms.ValidationError('Give the year with four digits.')
        return year

    @transaction.atomic
    def save(self, title=None):
        if title:
            self.instance.title = title
        shelf, position = self.cleaned_data['shelf'], self.cleaned_data['position']
        # The old number means nothing on another shelf, so the copy goes last there.
        moved = shelf and self.instance.pk and shelf.pk != self.instance.shelf_id
        if moved and 'position' not in self.changed_data:
            position = None
        services.place(self.instance, shelf, position)
        return self.instance


class NewBookForm(CopyForm):
    """A title and its first copy on one page."""

    kind = forms.ChoiceField(choices=Title.Kind)
    name = forms.CharField(label='Title', max_length=500)
    author = forms.CharField(max_length=300, required=False)
    language = forms.CharField(max_length=50, required=False)

    field_order = [
        'name', 'author', 'shelf', 'position', 'kind', 'language',
        'isbn', 'year', 'publisher', 'note',
    ]  # fmt: skip

    @transaction.atomic
    def save(self):
        data = {k: self.cleaned_data[k] for k in ('kind', 'author', 'name', 'language')}
        title = services.find_same_title(**data)
        self.was_known = title is not None
        return super().save(title or Title.objects.create(**data))


class PhotoForm(forms.Form):
    bookcase = forms.ModelChoiceField(queryset=Bookcase.objects.all(), empty_label=None)
    photo = forms.FileField(
        help_text='Two or three shelves, 1x lens, phone level with the shelves, both sides visible.',
        widget=forms.ClearableFileInput(attrs={'accept': '.heic,.heif,.jpg,.jpeg,.png'}),
    )

    def clean_photo(self):
        photo = self.cleaned_data['photo']
        if photo.size > 60 * 1024 * 1024:
            raise forms.ValidationError('This file is too large for a photo.')
        return photo


class PictureForm(PhotoForm):
    """A picture of a room."""

    bookcase = None
    name = forms.CharField(max_length=100, help_text='For example Living room.')

    field_order = ['name', 'photo']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['photo'].help_text = 'A picture where the bookcases can be seen as well as possible.'


class ItemForm(forms.Form):
    """One item in Claude's list, as Matti corrects it."""

    name = forms.CharField(label='Title', max_length=500, required=False)
    author = forms.CharField(max_length=300, required=False)
    kind = forms.ChoiceField(choices=Title.Kind)
    publisher = forms.CharField(max_length=200, required=False)
    note = forms.CharField(max_length=300, required=False)
    # The number of the item in Claude's list. Items that Matti adds have none.
    source = forms.IntegerField(required=False, widget=forms.HiddenInput)
    # Which book this is, see compare.Line.
    match = forms.RegexField(r'^(new|(copy|title)-\d{1,18})$', required=False)
    offered = forms.CharField(required=False, widget=forms.HiddenInput)

    def clean_offered(self):
        return id_list(self.cleaned_data['offered'].split(','))


def id_list(texts):
    return [int(text) for text in texts if text.isascii() and text.isdigit() and len(text) < 19]


ItemFormSet = forms.formset_factory(
    ItemForm, extra=0, can_order=True, can_delete=True, max_num=500, absolute_max=500
)
