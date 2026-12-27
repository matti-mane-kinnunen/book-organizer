from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from . import authors
from .models import Author
from .text import author_names, normalise

Status = Author.Status
# Suggestions take room, so only the first ones are shown until they are dealt with.
SHOWN = 50


def on_author_page(name):
    """The author whose country can be seen and changed on the page of this name, if any."""
    found = authors.keys(name)
    if len(found) != 1:
        return None
    key = found.pop()
    return Author.objects.filter(key=key).first() or Author(key=key, name=author_names(name)[0])


def country_list(request):
    """How the lookup of the countries is going, and the authors that Matti should look at."""
    catalogue = authors.in_catalogue()
    # An author whose books are gone, or whose name was corrected, is not shown.
    known = [author for author in Author.objects.all() if author.key in catalogue]
    groups = {status: [] for status in Status}
    for author in known:
        author.titles = catalogue[author.key]['titles']
        groups[author.status].append(author)
    for group in groups.values():
        group.sort(key=lambda author: (-len(author.titles), normalise(author.name)))
    return render(request, 'catalogue/countries.html', {
        'running': authors.is_running(),
        'problem': authors.problem(),
        'new': len(authors.not_looked_up(catalogue)),
        'waiting': len(groups[Status.WAITING]),
        'known': sum(bool(author.countries) for author in known),
        'check': groups[Status.CHECK][:SHOWN], 'check_count': len(groups[Status.CHECK]),
        'missing': groups[Status.MISSING][:SHOWN], 'missing_count': len(groups[Status.MISSING]),
        'countries': authors.known_countries(),
    })  # fmt: skip


@require_POST
def country_start(request):
    authors.look_up_new()
    return redirect('countries')


@require_POST
def country_save(request):
    """Take a suggestion or the typed countries, on the list or on the author's own page."""
    name = request.POST.get('name', '')
    on_page = 'on_page' in request.POST
    author = on_author_page(name)
    if not author:
        messages.error(request, 'The country is saved for one author at a time.')
    elif person := request.POST.get('person'):
        try:
            authors.choose_person(author, person)
        except ValueError as error:
            messages.error(request, str(error))
    else:
        text = '' if 'none' in request.POST else request.POST.get('countries', '')
        authors.set_countries(author, text)
    if author and author.pk and not on_page:
        messages.success(request, f'{author}: {", ".join(author.countries) or "no country"}.')
    return redirect(reverse('author', query={'name': name}) if on_page else 'countries')
