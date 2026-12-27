import json

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from . import pictures
from .forms import PictureForm
from .images import PhotoError
from .models import Bookcase, Copy, Picture
from .photo_views import image_response


def picture_add(request):
    form = PictureForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        try:
            return redirect(pictures.add_picture(form.cleaned_data['name'], form.cleaned_data['photo']))
        except PhotoError as error:
            form.add_error('photo', str(error))
    return render(request, 'catalogue/picture_add.html', {'form': form})


def picture(request, pk):
    """Mark the bookcases and their shelves on a picture of a room."""
    picture = get_object_or_404(Picture, pk=pk)
    marked = {str(o.bookcase_id): {'corners': o.corners, 'lines': o.lines} for o in picture.outlines.all()}
    if request.method == 'POST':
        try:
            sent = json.loads(request.POST.get('outlines', ''))
            pictures.save_outlines(picture, sent)
            messages.success(request, 'The picture was saved.')
            return redirect(picture)
        except ValueError:
            messages.error(request, 'The marked bookcases could not be understood. Mark them again.')
        except pictures.OutlineError as error:
            messages.error(request, str(error))
            marked = sent if isinstance(sent, dict) else marked
    bookcases = Bookcase.objects.select_related('room').prefetch_related('shelves')
    return render(request, 'catalogue/picture.html', {
        'picture': picture,
        'data': {
            'marked': marked,
            'bookcases': [
                {'id': str(b.pk), 'label': b.label, 'shelves': len(b.shelves.all())}
                for b in bookcases.order_by('room__name', 'label')
            ],
        },
    })  # fmt: skip


def picture_image(request, pk):
    return image_response(get_object_or_404(Picture, pk=pk).preview)


def picture_delete(request, pk):
    picture = get_object_or_404(Picture, pk=pk)
    if request.method == 'POST':
        picture.delete()
        messages.success(request, 'The picture was removed.')
        return redirect('home')
    return render(request, 'catalogue/confirm.html', {
        'question': f'Remove the picture {picture}?', 'back': picture, 'button': 'Remove',
        'detail': 'The bookcases marked on it must be marked again on another picture. '
        'Books are not affected.',
    })  # fmt: skip


def copy_where(request, pk):
    """The shelf of a copy, shown large on the picture of the room."""
    copy = get_object_or_404(Copy.objects.select_related('title', 'shelf__bookcase'), pk=pk)
    pictures.add_places([copy])
    if not copy.where:
        return redirect(copy.title)
    return render(request, 'catalogue/where.html', {'copy': copy})
