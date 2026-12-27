import json

from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import compare, photos
from .forms import ItemFormSet, PhotoForm, id_list
from .images import PhotoError
from .models import Bookcase, Copy, Photo, ShelfReading

Status = ShelfReading.Status


def photo_add(request):
    if not Bookcase.objects.exists():
        messages.error(request, 'Add a bookcase first, so that the photo has a place.')
        return redirect('bookcase_add')
    initial = {'bookcase': request.GET.get('bookcase')}
    form = PhotoForm(request.POST or None, request.FILES or None, initial=initial)
    if form.is_valid():
        try:
            return redirect(photos.add_photo(form.cleaned_data['bookcase'], form.cleaned_data['photo']))
        except PhotoError as error:
            form.add_error('photo', str(error))
    return render(request, 'catalogue/photo_add.html', {'form': form})


def photo(request, pk):
    """Check the shelves before the photo is sent. Afterwards, follow the readings."""
    photo = get_object_or_404(Photo.objects.select_related('bookcase'), pk=pk)
    readings = list(photo.readings.select_related('shelf__bookcase', 'photo').order_by('shelf__number'))
    if readings:
        for reading in readings:
            reading.interrupted = photos.is_interrupted(reading)
        working = any(
            r.status in (Status.WAITING, Status.READING) and not r.interrupted for r in readings
        )
        return render(request, 'catalogue/photo_status.html', {
            'photo': photo, 'readings': readings, 'working': working,
            'cost': sum(reading.cost for reading in readings),
        })  # fmt: skip
    layout, first = photo.layout, photos.suggest_first_shelf(photo.bookcase)
    if request.method == 'POST':
        try:
            layout = json.loads(request.POST.get('layout', ''))
            first = int(request.POST.get('first', ''))
            replace = {int(number) for number in request.POST.getlist('replace')}
            add = {int(number) for number in request.POST.getlist('add')}
            photos.start_reading(photo, layout, first, replace, add)
            return redirect(photo)
        except ValueError:
            layout = photo.layout
            messages.error(request, 'The marked shelves could not be understood. Mark them again.')
        except photos.LayoutError as error:
            messages.error(request, str(error))
    states = photos.shelf_states(photo.bookcase)
    return render(request, 'catalogue/photo_check.html', {
        'photo': photo, 'states': states, 'first': first,
        'data': {
            'layout': layout, 'states': states, 'bookcase': photo.bookcase.label,
            'estimate': settings.CLAUDE_SHELF_ESTIMATE,
        },
    })  # fmt: skip


def photo_delete(request, pk):
    photo = get_object_or_404(Photo.objects.select_related('bookcase'), pk=pk)
    if photo.readings.filter(status=Status.SAVED).exists():
        messages.error(request, 'Books have been saved from this photo, so it is kept.')
        return redirect(photo)
    if request.method == 'POST':
        photo.delete()
        messages.success(request, 'The photo was removed.')
        return redirect(photo.bookcase)
    return render(request, 'catalogue/confirm.html', {
        'question': f'Remove the photo {photo}?', 'back': photo,
        'detail': 'Its readings that are not saved are removed too.',
    })  # fmt: skip


def photo_image(request, pk):
    return image_response(get_object_or_404(Photo, pk=pk).preview)


def reading(request, pk):
    """Correct and approve Claude's list for one shelf (D11), compared with the catalogue (D20)."""
    reading = get_object_or_404(
        ShelfReading.objects.select_related('photo', 'shelf__bookcase'), pk=pk
    )
    if reading.status == Status.SAVED:
        return redirect(reading.shelf)
    if reading.status != Status.READY:
        return redirect(reading.photo)
    still = set()
    if request.method == 'POST':
        forms = ItemFormSet(request.POST)
        if not forms.is_valid():
            messages.error(request, 'The list could not be saved. Shorten the longest texts.')
            return _reading_page(request, reading, _raw_rows(forms), still)
        rows = [form.cleaned_data for form in forms.ordered_forms if form.cleaned_data]
        shown = set(id_list(request.POST.getlist('shown')))
        still = set(id_list(request.POST.getlist('still')))
        try:
            # The same transaction, so that nothing changes between comparing and saving.
            with transaction.atomic():
                plan = compare.make_plan(reading.shelf, rows, shown, still)
                if not plan.changed:
                    photos.save_reading(reading, plan)
        except photos.LayoutError as error:
            messages.error(request, str(error))
            return redirect(reading.shelf)
        if not plan.changed:
            messages.success(request, _saved_text(reading.shelf, plan))
            return redirect(_next_step(reading))
        for problem in plan.problems:
            messages.error(request, problem)
        if not plan.problems:
            messages.info(request, 'Your corrections changed the comparison. Check it and save again.')
    else:
        rows = [
            {
                'name': item['title'], 'author': item['author'], 'kind': item['kind'],
                'publisher': item['publisher'], 'source': number,
                # Claude's description is the only thing known about an unreadable book.
                'note': item['note'][:300] if photos.reasons_to_check(item) else '',
            }
            for number, item in enumerate(reading.items)
        ]  # fmt: skip
    return _reading_page(request, reading, rows, still)


def _raw_rows(forms):
    fields = ['name', 'author', 'kind', 'publisher', 'note', 'match']
    rows = []
    for form in forms.forms:
        if form['DELETE'].value():
            continue
        row = {field: form[field].value() or '' for field in fields}
        order, source = form['ORDER'].value() or '', form['source'].value() or ''
        row['source'] = int(source) if source.isdecimal() else None
        row['offered'] = id_list((form['offered'].value() or '').split(','))
        rows.append((int(order) if order.isdecimal() else len(forms.forms), row))
    return [row for _, row in sorted(rows, key=lambda pair: pair[0])]


def _reading_page(request, reading, rows, still):
    plan = compare.make_plan(reading.shelf, rows)
    fields = ['name', 'author', 'kind', 'publisher', 'note', 'source']
    forms = ItemFormSet(initial=[
        {field: line.row.get(field) for field in fields}
        | {'offered': ','.join(map(str, sorted(line.offered))), 'ORDER': number}
        for number, line in enumerate(plan.lines, 1)
    ])  # fmt: skip
    for form, line in zip(forms.forms, plan.lines, strict=True):
        form.line = line
        form.reasons = _reasons(reading, line)
    elsewhere = compare.read_elsewhere(reading, plan.not_seen)
    kinds = [line.kind for line in plan.lines]
    return render(request, 'catalogue/reading.html', {
        'reading': reading, 'forms': forms,
        'to_check': sum(bool(form.reasons) for form in forms.forms),
        'known': compare.HERE in kinds or bool(plan.not_seen),
        'not_seen': [(copy, elsewhere.get(copy.pk), copy.pk in still) for copy in plan.not_seen],
        'here': kinds.count(compare.HERE), 'moved': kinds.count(compare.MOVED),
        'new': kinds.count(compare.NEW), 'ask': kinds.count(compare.ASK),
        'unreadable': kinds.count(compare.UNREADABLE),
    })  # fmt: skip


def _reasons(reading, line):
    """Why a line is marked. A book that is already in the catalogue has been checked before."""
    if line.kind == compare.ASK:
        return ['Which book is this?']
    if line.copy:
        return [] if line.sure else ['Is this the same book?']
    if line.title and line.settled:
        return []
    source = line.row.get('source')
    if source is None or source >= len(reading.items):
        return []
    # Judge the text as it is now, but Claude's own doubt only while the text is Claude's.
    item = reading.items[source]
    same = (item['title'].strip(), item['author'].strip()) == (line.name, line.author)
    now = {'title': line.name, 'author': line.author, 'kind': line.row['kind']}
    return photos.reasons_to_check(now | {'status': item['status'] if same else 'read'})


def _saved_text(shelf, plan):
    count = len(plan.lines) + len(plan.still)
    text = f'{count} item{"" if count == 1 else "s"} saved on {shelf}.'
    moved = [line.copy for line in plan.lines if line.kind == compare.MOVED]
    if moved:
        text += f' {len(moved)} moved here.'
    if plan.not_seen:
        text += f' {len(plan.not_seen)} went to the holding shelf.'
    return text


def _next_step(reading):
    """The next shelf of the same photo, or the bookcase when all are done."""
    waiting = reading.photo.readings.exclude(status=Status.SAVED).order_by('shelf__number')
    ready = waiting.filter(status=Status.READY).first()
    if ready:
        return ready
    return reading.photo if waiting.exists() else reading.shelf.bookcase


@require_POST
def reading_retry(request, pk):
    reading = get_object_or_404(ShelfReading.objects.select_related('photo'), pk=pk)
    photos.try_again(reading)
    return redirect(reading.photo)


def reading_image(request, pk):
    return image_response(get_object_or_404(ShelfReading.objects.select_related('photo'), pk=pk).image)


def image_response(path):
    try:
        return FileResponse(open(path, 'rb'), content_type='image/jpeg')
    except FileNotFoundError:
        raise Http404 from None
