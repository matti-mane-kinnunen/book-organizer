from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, ProtectedError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.defaultfilters import pluralize
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import author_views, authors, lookups, pictures, search_file, services
from . import statistics as numbers
from .forms import BookcaseForm, CopyForm, NewBookForm, ShelfForm, TitleForm
from .models import Bookcase, Category, Copy, Lookup, Picture, Shelf, Title


TO_CHECK = [Lookup.Status.CHECK, Lookup.Status.MISSING, Lookup.Status.FAILED]


def home(request):
    bookcases = list(Bookcase.objects.select_related('room').order_by('room__name', 'label'))
    summaries = services.summaries(bookcases)
    for bookcase in bookcases:
        bookcase.summary = summaries[bookcase.pk]
    return render(request, 'catalogue/home.html', {
        'bookcases': bookcases,
        'pictures': Picture.objects.annotate(marked=Count('outlines')),
        'title_count': Title.objects.count(),
        'copy_count': Copy.objects.count(),
        'holding_count': Copy.objects.filter(shelf=None).count(),
        'new_count': lookups.not_looked_up().count(),
        'check_count': Lookup.objects.filter(status__in=TO_CHECK).count(),
    })  # fmt: skip


def search(request):
    query = request.GET.get('q', '').strip()
    page = Paginator(services.search(query), 100).get_page(request.GET.get('page'))
    best, inside = [], []
    for copy in pictures.add_places(list(page)):
        if copy.inside:
            copy.reasons = services.why_found(copy.title, query)
            inside.append(copy)
        else:
            best.append(copy)
    return render(request, 'catalogue/search.html', {
        'query': query, 'page': page, 'best': best, 'inside': inside,
    })  # fmt: skip


def category(request, pk):
    category = get_object_or_404(Category, pk=pk)
    copies = Copy.objects.filter(title__categories=category).select_related('title', 'shelf__bookcase')
    copies = copies.order_by('title__author', 'title__name', 'pk')
    page = Paginator(copies, 100).get_page(request.GET.get('page'))
    return render(request, 'catalogue/category.html', {'category': category, 'page': page})


def author(request):
    name = request.GET.get('name', '').strip()
    page = Paginator(services.by_author(name), 100).get_page(request.GET.get('page'))
    return render(request, 'catalogue/author.html', {
        'name': name,
        'page': page,
        'author': author_views.on_author_page(name) if page.paginator.count else None,
        'countries': authors.known_countries(),
        # After the last of the author's own books.
        'surname_only': [] if page.has_next() else services.by_surname(name),
    })  # fmt: skip


def statistics(request):
    return render(request, 'catalogue/statistics.html', numbers.collect())


def holding(request):
    """Books that were not seen in a new photo or were removed by hand (D19)."""
    copies = Copy.objects.filter(shelf=None).select_related('title')
    copies = copies.prefetch_related('moves__shelf__bookcase').order_by('-updated', '-pk')
    page = Paginator(copies, 100).get_page(request.GET.get('page'))
    return render(request, 'catalogue/holding.html', {'page': page})


def bookcase(request, pk):
    bookcase = get_object_or_404(Bookcase.objects.select_related('room'), pk=pk)
    return render(request, 'catalogue/bookcase.html', {
        'bookcase': bookcase,
        'summary': services.summaries([bookcase])[bookcase.pk],
        'shelves': bookcase.shelves.annotate(item_count=Count('copies')).order_by('number'),
        'photos': bookcase.photos.prefetch_related('readings__shelf'),
    })  # fmt: skip


def bookcase_edit(request, pk=None):
    bookcase = get_object_or_404(Bookcase, pk=pk) if pk else None
    form = BookcaseForm(request.POST or None, instance=bookcase)
    if form.is_valid():
        return redirect(form.save())
    return _form(request, form, f'Edit {bookcase}' if bookcase else 'Add a bookcase', back=bookcase)


def bookcase_delete(request, pk):
    bookcase = get_object_or_404(Bookcase, pk=pk)
    count = bookcase.photos.count()
    its_photos = f'{count} photo{pluralize(count)}'
    if request.method == 'POST':
        try:
            services.delete_bookcase(bookcase)
        except ProtectedError:
            messages.error(request, f'{bookcase} has books in it. Move them first.')
            return redirect(bookcase)
        with_photos = f' with its {its_photos}' if count else ''
        messages.success(request, f'{bookcase} was removed{with_photos}.')
        return redirect('home')
    question, detail = f'Remove {bookcase} and its shelves?', ''
    if count:
        question = f'Remove {bookcase}, its shelves and its {its_photos}?'
        detail = 'The photos are deleted from the disk. A backup does not bring them back.'
    return _confirm(request, question, bookcase, detail)


def shelf(request, pk):
    shelf = get_object_or_404(Shelf.objects.select_related('bookcase'), pk=pk)
    return render(request, 'catalogue/shelf.html', {
        'shelf': shelf,
        'copies': shelf.copies.select_related('title').order_by('position', 'pk'),
        'reading': shelf.readings.filter(status='saved').order_by('-saved').first(),
        'previous': shelf.bookcase.shelves.filter(number__lt=shelf.number).last(),
        'next': shelf.bookcase.shelves.filter(number__gt=shelf.number).first(),
    })  # fmt: skip


def shelf_edit(request, pk):
    shelf = get_object_or_404(Shelf.objects.select_related('bookcase'), pk=pk)
    form = ShelfForm(request.POST or None, instance=shelf)
    if form.is_valid():
        return redirect(form.save())
    return _form(request, form, f'Topic of {shelf}', back=shelf)


def title(request, pk):
    title = get_object_or_404(Title, pk=pk)
    lookup = Lookup.objects.filter(title=title).first()
    found = lookup and lookup.status == Lookup.Status.FOUND
    return render(request, 'catalogue/title.html', {
        'title': title,
        'copies': pictures.add_places(list(
            title.copies.select_related('shelf__bookcase').prefetch_related('moves__shelf__bookcase')
        )),
        # Genres and subjects are for searching (D18), and shown only with the records (D28).
        'classes': title.categories.filter(kind=Category.Kind.LIBRARY_CLASS),
        'genres': title.categories.filter(kind=Category.Kind.GENRE),
        'subjects': title.categories.filter(kind=Category.Kind.SUBJECT),
        'lookup': lookup,
        'records': lookups.details(lookup) if found else [],
    })  # fmt: skip


def title_edit(request, pk):
    title = get_object_or_404(Title, pk=pk)
    form = TitleForm(request.POST or None, instance=title)
    if form.is_valid():
        title = form.save()
        if {'name', 'author', 'kind'} & set(form.changed_data):
            # What was found for the old title may belong to another book.
            title.categories.clear()
            lookups.request([title])
        return redirect(title)
    # A failed check has already changed the object in memory, so read the name again.
    return _form(request, form, f'Edit {Title.objects.get(pk=pk).name}', back=title)


def book_add(request):
    shelf = Shelf.objects.filter(pk=_number(request.GET.get('shelf'))).first()
    form = NewBookForm(request.POST or None, initial={'shelf': shelf})
    if form.is_valid():
        copy = form.save()
        if not Lookup.objects.filter(title=copy.title).exists():
            lookups.request([copy.title])
        if form.was_known:
            messages.success(request, f'{copy} was already known. This is a new copy of it.')
        else:
            messages.success(request, f'{copy} was added.')
        return redirect(copy.shelf or copy.title)
    return _form(request, form, 'Add a book', back=shelf)


def copy_add(request, title_pk):
    title = get_object_or_404(Title, pk=title_pk)
    form = CopyForm(request.POST or None)
    if form.is_valid():
        form.save(title)
        return redirect(title)
    return _form(request, form, f'Add a copy of {title.name}', back=title)


def copy_edit(request, pk):
    copy = get_object_or_404(Copy.objects.select_related('title', 'shelf__bookcase'), pk=pk)
    old_place = copy.place
    form = CopyForm(request.POST or None, instance=copy)
    if form.is_valid():
        copy = form.save()
        if copy.place != old_place:
            messages.success(request, f'{copy} is now here: {copy.place}.')
        return redirect(copy.title)
    return _form(request, form, f'Move or edit {copy.title.name}', back=copy.title)


def copy_remove(request, pk):
    """Move a copy to the holding shelf (D19)."""
    copy = get_object_or_404(Copy.objects.select_related('title', 'shelf__bookcase'), pk=pk)
    shelf = copy.shelf
    if not shelf:
        return redirect('holding')
    if request.method == 'POST':
        services.place(copy, None)
        messages.success(request, f'{copy} is now on the holding shelf.')
        return redirect(shelf)
    detail = 'It goes to the holding shelf and stays there until you delete it.'
    return _confirm(request, f'Remove {copy} from {shelf}?', copy.title, detail)


def copy_delete(request, pk):
    """Delete a copy for good. It must be on the holding shelf first."""
    copy = get_object_or_404(Copy.objects.select_related('title', 'shelf__bookcase'), pk=pk)
    if copy.shelf:
        messages.error(request, f'{copy} is on {copy.shelf}. Remove it from there first.')
        return redirect(copy.title)
    if request.method == 'POST':
        name = str(copy)
        services.delete_copy(copy)
        messages.success(request, f'{name} was deleted.')
        return redirect('holding')
    only = copy.title.copies.count() == 1
    detail = 'This cannot be undone.'
    if only:
        detail += ' It is the only copy, so the title and what was found about it are deleted too.'
    return _confirm(request, f'Delete {copy} for good?', copy.title, detail, 'Delete')


@require_POST
def back_up(request):
    path = services.back_up()
    messages.success(request, f'The catalogue was backed up to {path}.')
    return redirect('home')


def make_search_file(request):
    """The search as one file, for the other computers at home (D40)."""
    name = f'Books {timezone.localdate()}.html'
    headers = {'Content-Disposition': f'attachment; filename="{name}"'}
    return HttpResponse(search_file.make(), headers=headers)


def _number(text):
    return int(text) if text and text.isascii() and text.isdigit() and len(text) < 19 else None


def _form(request, form, heading, back=None):
    context = {'form': form, 'heading': heading, 'back': back}
    return render(request, 'catalogue/form.html', context)


def _confirm(request, question, back, detail='', button='Remove'):
    context = {'question': question, 'back': back, 'detail': detail, 'button': button}
    return render(request, 'catalogue/confirm.html', context)
