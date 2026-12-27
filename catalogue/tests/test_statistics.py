from django.test import TestCase
from django.urls import reverse

from .. import statistics
from ..models import Bookcase, Category, Copy, Lookup, Room, Title
from .test_lookups import record

Status = Lookup.Status


class StatisticsTests(TestCase):
    def add(self, name='A', copies=1, publisher='', year=None, isbn='', records=(), codes=(), **title):
        title = Title.objects.create(name=name, **title)
        if records:
            Lookup.objects.create(title=title, status=Status.FOUND, records=list(records))
        for code in codes:
            title.categories.add(Category.objects.get_or_create(kind='class', code=code)[0])
        for _ in range(copies):
            Copy.objects.create(title=title, publisher=publisher, year=year, isbn=isbn)
        return title

    def rows(self, name):
        """The rows of a section as {label: count}, with the rows inside them as {label: {...}}."""
        section = next(s for s in statistics.collect()['sections'] if s['name'] == name)
        self.inside = {
            row['label']: {inner['label']: inner['count'] for inner in row['rows']}
            for row in section['rows']
        }
        return {row['label']: row['count'] for row in section['rows']}

    def test_empty_catalogue(self):
        response = self.client.get(reverse('statistics'))
        self.assertContains(response, '0 books by 0 authors')

    def test_page(self):
        self.assertContains(self.client.get(reverse('home')), f'href="{reverse("statistics")}"')
        self.add('<b>x</b>', copies=5, author='Ha Jin & <i>y', publisher='<u>z</u>', codes=['84.2'])
        response = self.client.get(reverse('statistics'))
        for text in ('5 books by 2 authors', '/authors/?name=Ha+Jin', '5 copies', 'width: 100.0%'):
            self.assertContains(response, text)
        for text in ('<b>x', '<i>y', '<u>z'):
            self.assertNotContains(response, text)

    def test_authors(self):
        self.add('A', copies=3, author='SVEN LINDQVIST')
        self.add('B', author='Sven Lindqvist')
        self.add('C', copies=3, author='Few Books')
        self.add('D', copies=9, author='Magazine', kind='magazine')
        self.assertEqual(self.rows('Authors with most books'), {'Sven Lindqvist': 4})

    def test_languages(self):
        self.add('A', copies=2, language='Finnish')
        self.add('B')
        self.assertEqual(self.rows('Languages'), {'Finnish': 2, 'Not known': 1})

    def test_categories(self):
        self.add('A', codes=['84.2', '84.5', '86'])
        self.add('B', codes=['8', '11.9'])
        self.add('C')
        fiction = '8 Kaunokirjallisuus. Kirjallisuustiede. Kielitiede'
        philosophy = '1 Filosofia. Psykologia. Rajatieto. Tiedeoppi'
        self.assertEqual(
            self.rows('Library categories'), {fiction: 2, philosophy: 1, 'No category': 1}
        )
        self.assertEqual(self.inside[fiction], {
            '84 Kertomakirjallisuus': 1, '86 Kirjallisuustiede': 1, 'Only the main class is known': 1,
        })  # fmt: skip

    def test_decades(self):
        def edition(year, publisher='Otava'):
            return record('A', year=year, publishers=[publisher])

        self.add('own year', year=1987, records=[edition(2001)])
        self.add('one decade', records=[edition(1991), edition(1999)])
        self.add('several', records=[edition(1991), edition(2005)])
        self.add('same publisher', publisher='WSOY', records=[edition(1991), edition(2005, 'WSOY')])
        self.add('no year', records=[edition(None)])
        self.add('old', year=1899)
        rows = self.rows('Publishing decades')
        self.assertEqual({label: count for label, count in rows.items() if count}, {
            'Before 1950': 1, '1980s': 1, '1990s': 1, '2000s': 1,
            'Editions from several decades': 1, 'Not known': 1,
        })  # fmt: skip
        self.assertEqual((rows['1950s'], self.inside['Before 1950']), (0, {'1890s': 1}))

    def test_publishers(self):
        def published(*publishers):
            return [record('A', publishers=[publisher]) for publisher in publishers]

        self.add('A', copies=2, publisher='Faber and Faber (ff)')
        self.add('B', copies=2, publisher='ff')
        self.add('C', records=published('Faber & Faber', 'Celia'))
        self.add('D', records=published('Otava', 'Kustannusosakeyhtiö Otava'))
        self.add('E', records=published('Otava', 'WSOY'))
        rows = self.rows('Publishers')
        small = 'Publishers with 1–3 books (1)'
        self.assertEqual(list(rows.values()), [5, 1, 1])
        self.assertEqual(self.inside[small].popitem()[1], 1)
        self.assertEqual(rows['Not known'], 1)

    def test_names_of_one_publisher(self):
        for one, other in [
            ('SKS', 'SKS Kirjat'), ('SKS', 'Suomalaisen Kirjallisuuden Seura'),
            ('Poesia', 'Osuuskunta Poesia'), ('into', 'Into'),
        ]:  # fmt: skip
            with self.subTest(other):
                self.assertEqual(statistics._publisher_key(one), statistics._publisher_key(other))
        self.assertNotEqual(statistics._publisher_key('Into'), statistics._publisher_key('Teos'))

    def test_library_info_and_isbn(self):
        self.add('A', copies=2, records=[record('A')], isbn='9780306406157')
        Lookup.objects.create(title=self.add('B'), status=Status.MISSING)
        self.add('C')
        self.assertEqual(self.rows('Library info'), {'With library info': 2, 'Without': 2})
        self.assertEqual(self.inside['Without'], {'Not found': 1, 'Not looked up': 1})
        self.assertEqual(self.rows('ISBN'), {'With ISBN': 2, 'Without': 2})

    def test_rooms_and_kinds(self):
        bookcase = Bookcase.objects.create(label='a-1', room=Room.objects.create(name='Study'))
        shelf = bookcase.shelves.create(number=1)
        Copy.objects.create(title=self.add('A'), shelf=shelf)
        self.add('B', kind='magazine')
        self.assertEqual(self.rows('Rooms'), {'Study': 1, 'Not on a shelf': 1})
        self.assertEqual(self.rows('Everything on the shelves'), {'Books': 2, 'Magazines': 1})
