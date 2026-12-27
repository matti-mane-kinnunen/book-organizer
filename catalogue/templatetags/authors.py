from django import template
from django.urls import reverse
from django.utils.html import format_html, format_html_join

from ..text import clean_author, split_authors

register = template.Library()


@register.filter
def author_links(author):
    """The author with a link to the author's books. Every one of several authors has a link."""
    return format_html_join(
        '',
        '{}{}',
        (
            (format_html('<a href="{}">{}</a>', _url(name), part) if name else part, separator)
            for part, separator in split_authors(author)
            for name in [clean_author(part)]
        ),
    )


def _url(name):
    return reverse('author', query={'name': name})
