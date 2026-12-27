from django.core.management.base import BaseCommand

from catalogue import lookups
from catalogue.models import Lookup


class Command(BaseCommand):
    help = 'Add the ISBN and year to books that were looked up before, without asking Finna again.'

    def handle(self, **options):
        found = Lookup.objects.filter(status=Lookup.Status.FOUND).select_related('title')
        copies = [copy for lookup in found for copy in lookups.fill_in_editions(lookup)]
        for copy in copies:
            self.stdout.write(f'{copy}. {copy.publisher}, {copy.year}, ISBN {copy.isbn}')
        self.stdout.write(f'{len(copies)} filled in.')
