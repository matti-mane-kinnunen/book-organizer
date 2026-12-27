from django import template
from django.urls import reverse
from django.utils.html import format_html, format_html_join

from ..text import split_authors

register = template.Library()


@register.filter
def author_links(author):
    """The author with a link to the author's books. Every one of several authors has a link."""
    return format_html_join(
        '',
        '{}{}',
        (
            (format_html('<a href="{}">{}</a>', _url(name), name) if name else '', separator)
            for name, separator in split_authors(author)
        ),
    )


def _url(name):
    return reverse('author', query={'name': name})
