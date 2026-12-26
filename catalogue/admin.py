from django.contrib import admin

from .models import Bookcase, Category, Copy, Room, Shelf, Title


@admin.register(Title)
class TitleAdmin(admin.ModelAdmin):
    list_display = ['name', 'author', 'kind', 'language']
    list_filter = ['kind', 'language']
    search_fields = ['search_text']


@admin.register(Copy)
class CopyAdmin(admin.ModelAdmin):
    list_display = ['title', 'place', 'isbn', 'year', 'publisher']
    list_select_related = ['title', 'shelf__bookcase']
    # Moving is done on the site's own pages, which keep the order of the shelf.
    readonly_fields = ['shelf', 'position', 'away']
    search_fields = ['title__search_text', 'isbn']


admin.site.register([Room, Bookcase, Shelf, Category])
