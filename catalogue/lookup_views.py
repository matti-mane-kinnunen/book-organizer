from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import lookups
from .models import Lookup, Title

Status = Lookup.Status
# Suggestions take room, so only the first ones are shown until they are dealt with.
SHOWN = 50


def lookup_list(request):
    """How the lookup is going, and the books that Matti should look at (D11)."""
    counts = dict(Lookup.objects.order_by().values_list('status').annotate(Count('pk')))
    books = Lookup.objects.select_related('title')
    copies = 'title__copies__shelf__bookcase'
    check = list(books.filter(status=Status.CHECK).prefetch_related(copies)[:SHOWN])
    for lookup in check:
        lookup.suggestions = lookups.suggestions(lookup)
    return render(request, 'catalogue/lookups.html', {
        'running': lookups.is_running(),
        'new': lookups.not_looked_up().count(),
        'waiting': counts.get(Status.WAITING, 0), 'found': counts.get(Status.FOUND, 0),
        'check': check, 'check_count': counts.get(Status.CHECK, 0),
        'missing': books.filter(status=Status.MISSING),
        'failed': books.filter(status=Status.FAILED),
    })  # fmt: skip


@require_POST
def lookup_start(request):
    """Look up the new books, and try the failed and interrupted ones again."""
    lookups.request(lookups.not_looked_up())
    lookups.request(Title.objects.filter(lookup__status=Status.FAILED))
    lookups.start()
    return redirect('lookups')


@require_POST
def lookup_again(request, title_pk):
    title = get_object_or_404(Title, pk=title_pk)
    lookups.request([title])
    return redirect(title)


@require_POST
def lookup_choose(request, pk):
    """Take one of the suggestions, or none of them."""
    lookup = get_object_or_404(Lookup.objects.select_related('title'), pk=pk)
    choice = request.POST.get('choice', '')
    if choice == 'none':
        lookups.leave(lookup)
        messages.success(request, f'{lookup.title} was left as it is.')
    else:
        try:
            lookups.accept(lookup, int(choice), rename='rename' in request.POST)
            messages.success(request, f'{lookup.title} was filled in.')
        except ValueError as error:
            messages.error(request, str(error))
    return redirect('lookups')
