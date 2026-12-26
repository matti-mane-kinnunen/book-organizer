from django.core.management.base import BaseCommand

from catalogue import services


class Command(BaseCommand):
    help = 'Copy the catalogue to a new file.'

    def add_arguments(self, parser):
        parser.add_argument('folder', nargs='?', help='where to save it (default: data/backups)')

    def handle(self, folder=None, **options):
        self.stdout.write(f'Saved {services.back_up(folder)}')
