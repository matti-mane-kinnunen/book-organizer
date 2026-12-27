import io
import json
import urllib.error
from unittest import mock

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .. import lookups, matching, services, sources
from ..models import Bookcase, Category, Copy, Lookup, Title

Status = Lookup.Status


def record(title='', *authors, **values):
    return {
        'source': 'finna', 'url': 'https://www.finna.fi/Record/1', 'titles': [title],
        'authors': list(authors), 'year': None, 'isbn': '', 'languages': [], 'publishers': [],
        'classes': [], 'genres': [], 'subjects': [],
    } | values  # fmt: skip


class MatchingTests(SimpleTestCase):
    def test_same_title(self):
        for spine, other in [
            ('Aja kovempaa! Maantiepyöräilijän käsikirja', 'Aja kovempaa! : maantiepyöräilijän käsikirja'),
            ('Infinite Jest', 'Infinite jest : a novel'),
            ('Donner-ryhmä & muita novelleja', 'Donner-ryhmä ja muita novelleja'),
            ('The Goldfinch', 'Goldfinch'),
            ('Bicycling Science, Third Edition', 'Bicycling science'),
            ('(Sateisten päivien jälkeen)', 'Sateisten päivien jälkeen / runoja'),
            ('1913', '1913'),
        ]:  # fmt: skip
            with self.subTest(spine):
                self.assertTrue(matching.same_title(spine, other))
        for spine, other in [
            ('Freedom', 'Freedom from fear'), ('Kotiruoka', 'Kansan kotiruoka'),
            ('Taisteluni 6', 'Taisteluni'), ('Lang', 'Langat'),
        ]:  # fmt: skip
            with self.subTest(spine):
                self.assertFalse(matching.same_title(spine, other))

    def test_same_author(self):
        for spine, author in [
            ('Jonathan Franzen', 'Franzen, Jonathan'), ('Lin Jutang', 'Lin Jutang'),
            ('Lin Jutang', 'Lin, Yutang'), ('Sergei Lukjanenko', 'Lukyanenko, Sergei'),
            ('Veikkanen • Kotiranta • Hagqvist', 'Kotiranta, Kalle'), ('Mayes', 'Mayes, Frances'),
            ('Karl Ove Knausgård', 'Knausgard, Karl Ove'),
        ]:  # fmt: skip
            with self.subTest(author):
                self.assertTrue(matching.same_author(spine, [author]))
        for spine, author in [
            ('David Millar', 'Browne, David'), ('David Millar', 'David Browne'), ('Edmund de Waal', 'De Botton, Alain'),
            ('Burke and Pavelka', 'And, Metin'), ('', 'Mayes, Frances'),
        ]:  # fmt: skip
            with self.subTest(author):
                self.assertFalse(matching.same_author(spine, [author]))

    def test_first_author(self):
        for spine, first in [
            ('Burke and Pavelka', 'Burke'), ('Steve Ignorant with Steve Pottinger', 'Steve Ignorant'),
            ('Veikkanen • Kotiranta', 'Veikkanen'), ('Edmund de Waal', 'Edmund de Waal'), ('', ''),
        ]:  # fmt: skip
            with self.subTest(spine):
                self.assertEqual(matching.first_author(spine), first)

    def test_sort_records(self):
        right, wrong_author, near, other = (
            record('Lang : romaani', 'Westö, Kjell'), record('Lang', 'Nieminen, Pertti'),
            record('Langg', 'Westö, Kjell'), record('Leijat Helsingin yllä', 'Westö, Kjell'),
        )  # fmt: skip
        self.assertEqual(
            matching.sort_records('Lang', 'Kjell Westö', [right, wrong_author, near, other]),
            ([right], [wrong_author, near]),
        )
        # Without an author on the spine, the title alone is not enough.
        self.assertEqual(matching.sort_records('Lang', '', [right, other]), ([], [right]))


class SourceTests(SimpleTestCase):
    def ask(self, answer, function, *arguments):
        with mock.patch('urllib.request.urlopen') as urlopen:
            if isinstance(answer, Exception):
                urlopen.side_effect = answer
            else:
                urlopen.return_value.__enter__.return_value = io.StringIO(json.dumps(answer))
            result = function(*arguments)
        self.url = urlopen.call_args[0][0].full_url
        return result

    def test_finna_question_keeps_accents_and_leaves_out_operators(self):
        clause = sources._finna_clause('Perintö OR (not) "ilo"* : romaani', 'Jyrki Vainonen')
        self.assertEqual(
            clause, '(title:(perintö AND or AND not AND ilo) AND author:(jyrki OR vainonen))'
        )
        self.assertEqual(sources._finna_clause("It's All About the Bike", ''), '(title:(its AND all AND about AND bike))')

    def test_finna_record(self):
        answer = {'resultCount': 1, 'records': [{
            'id': 'x.1 2', 'title': 'Lang', 'nonPresenterAuthors': [{'name': 'Westö, Kjell'}],
            'year': '2002', 'cleanIsbn': '9511', 'classifications': {'ykl': ['84.2', 'Romaanit']},
            'genres': ['romaanit.'], 'subjects': [['Helsinki', '1990-luku']],
        }]}  # fmt: skip
        found = self.ask(answer, sources.search_finna, [('Lang', 'Kjell Westö')])[0]
        self.assertEqual(found, record(
            'Lang', 'Westö, Kjell', url='https://www.finna.fi/Record/x.1%202', year=2002,
            isbn='9511', classes=['84.2'], genres=['romaanit'],
            subjects=['Helsinki > 1990-luku'],
        ))  # fmt: skip
        # Finna writes an empty object as a list.
        answer = {'records': [{'id': '1', 'classifications': []}]}
        self.assertEqual(self.ask(answer, sources.search_finna, [('A', '')])[0]['classes'], [])

    def test_too_many_results(self):
        answer = {'resultCount': 101, 'records': []}
        with self.assertRaises(sources.Refused):
            self.ask(answer, sources.search_finna, [('A', ''), ('B', '')])
        self.assertEqual(self.ask(answer, sources.search_finna, [('A', '')]), [])

    def test_open_library(self):
        work = {'key': '/works/1', 'title': 'Output', 'subtitle': 'an anthology', 'edition_count': 1,
                'author_name': ['Nick Montfort'], 'first_publish_year': 2024}  # fmt: skip
        found = self.ask({'docs': [work]}, sources.search_open_library, 'Output', 'Montfort')
        self.assertEqual((found[0]['titles'], found[0]['year']), (['Output: an anthology'], 2024))

    def test_class_name_comes_from_the_main_class_if_needed(self):
        names = {'62.53': 'Polkupyörät', '50': 'Luonnontieteet'}

        def finto(source, url, parameters, timeout):
            code = parameters['uri'].rpartition(':')[2]
            if code not in names:
                raise sources.Unknown
            return {'prefLabel': names[code]}

        with mock.patch.object(sources, '_get', side_effect=finto):
            found = [sources.class_name(code) for code in ('62.53', '62.5309', '50.01', '9')]
        self.assertEqual(found, ['Polkupyörät', 'Polkupyörät', 'Luonnontieteet', ''])

    def test_errors_become_readable(self):
        def failure(code):
            return urllib.error.HTTPError('', code, '', {}, None)

        for answer, error in [
            (failure(500), sources.Refused), (failure(404), sources.Unknown), (failure(429), sources.TooBusy),
            (failure(503), sources.SourceError), (OSError(), sources.SourceError),
        ]:  # fmt: skip
            with self.subTest(error), self.assertRaises(error):
                self.ask(answer, sources.search_open_library, 'A', '')


class LookupTestCase(TestCase):
    """Without internet, waiting or a background thread."""

    def setUp(self):
        self.finna = self.enterContext(mock.patch.object(sources, 'search_finna', return_value=[]))
        self.open_library = self.enterContext(
            mock.patch.object(sources, 'search_open_library', return_value=[])
        )
        self.finto = self.enterContext(
            mock.patch.object(sources, 'class_name', side_effect={'84.2': 'Romaanit', '85': ''}.get)
        )
        self.enterContext(mock.patch('time.sleep'))
        self.started = self.enterContext(mock.patch.object(lookups, 'start'))

    def look_up(self, name, author='', **copy):
        title = Title.objects.create(name=name, author=author)
        Copy.objects.create(title=title, **copy)
        lookups.request([title])
        self.assertTrue(lookups.work_once())
        title.refresh_from_db()
        return title


class LookupTests(LookupTestCase):
    def test_found(self):
        self.finna.return_value = [
            record('Lang : romaani', 'Westö, Kjell', languages=['fin'], classes=['84.2'],
                   genres=['romaanit'], subjects=['Helsinki']),
            record('Lang', 'Westö, Kjell', languages=['fin'], classes=['84.2', '85']),
            record('Lang', 'Nieminen, Pertti', genres=['runot']),
        ]  # fmt: skip
        title = self.look_up('Lang', 'Westö')
        self.assertEqual((title.lookup.status, len(title.lookup.records)), (Status.FOUND, 2))
        self.assertEqual((title.name, title.author, title.language), ('Lang', 'Westö', 'Finnish'))
        self.assertEqual({str(c) for c in title.categories.all()}, {'84.2 Romaanit', '85', 'romaanit', 'Helsinki'})
        self.open_library.assert_not_called()

    def test_book_page_shows_everything_that_is_stored(self):
        title = Title.objects.create(name='Lang', author='Kjell Westö')
        address = reverse('title', args=[title.pk])
        self.assertNotContains(self.client.get(address), 'Library catalogue info')
        Category.objects.create(kind='class', code='84.2', name='Kertomakirjallisuus')
        genre = Category.objects.create(kind='genre', name='romaanit')
        title.categories.add(genre)
        lookup = Lookup.objects.create(title=title, status=Status.FOUND, records=[
            record('Lang : romaani', 'Westö, Kjell', year=2002, isbn='9511182571', languages=['fin'],
                   publishers=['Otava'], classes=['84.2', '99'], genres=['romaanit'],
                   subjects=['rakkaus', '<b>rikos</b>']),
            record('Lang', 'Westö, Kjell', source='openlibrary', titles=['Lang', 'Lang 2']),
        ])  # fmt: skip
        first, second = lookups.details(lookup)
        self.assertEqual(first['rows'], [
            ('Author', 'Westö, Kjell'), ('Publisher', 'Otava'), ('Year', '2002'),
            ('ISBN', '9511182571'), ('Language', 'Finnish'),
            ('Library class', '84.2 Kertomakirjallisuus; 99'), ('Genre', 'romaanit'),
            ('Subject', 'rakkaus; <b>rikos</b>'),
        ])  # fmt: skip
        self.assertEqual((second['source'], second['rows']),
                         ('Open Library', [('Other title', 'Lang 2'), ('Author', 'Westö, Kjell')]))  # fmt: skip
        response = self.client.get(address)
        for text in ('Library catalogue info', '2 records', '9511182571', '<dt>Genres</dt>'):
            self.assertContains(response, text)
        self.assertNotContains(response, '<b>rikos</b>')
        # Suggestions may be other books, so they are only on the lookup page.
        Lookup.objects.update(status=Status.CHECK)
        self.assertNotContains(self.client.get(address), 'Library catalogue info')

    def test_open_library_is_asked_next(self):
        self.finna.return_value = [record('Secrets', 'Other, Ann')]
        self.open_library.return_value = [record('Secrets', 'Nuruddin Farah', source='openlibrary')]
        title = self.look_up('Secrets', 'Nuruddin Farah')
        self.assertEqual(title.lookup.status, Status.FOUND)
        self.assertEqual(title.lookup.records[0]['source'], 'openlibrary')

    def test_well_supported_categories(self):
        records = [record('A', 'Bee', classes=['84.2'])] * 4
        records += [record('A', 'Bee', classes=['84.2', '84.5'])] * 2 + [record('A', 'Bee', classes=['1'])]
        self.finna.return_value = records + [record('A', 'Bee', classes=['84.5'])]
        self.finto.side_effect = sources.SourceError
        codes = {category.code for category in self.look_up('A', 'Bee').categories.all()}
        self.assertEqual(codes, {'84.2', '84.5'})

    def test_class_names_are_asked_once(self):
        self.finna.return_value = [record('A', 'Bee', classes=['84.2'])]
        self.look_up('A', 'Bee')
        self.finto.assert_called_once()
        lookups.request(Title.objects.all())
        lookups.work_once()
        self.finto.assert_called_once()

    def test_missing(self):
        self.assertEqual(self.look_up('A', 'B').lookup.status, Status.MISSING)

    def test_edition_only_when_the_publisher_has_one(self):
        def edition(isbn, year, publisher='WSOY'):
            return record('A', 'Bee, C', isbn=isbn, year=year, publishers=[publisher])

        one, two = edition('9780306406157', 1999), edition('0306406152', 2001)
        other = edition('0306406152', 2001, 'Otava')
        for records, publisher, expected in [
            ([one, one, other], 'WSOY', ('9780306406157', 1999)),
            ([one, two], 'WSOY', ('', None)),
            ([one], '', ('', None)),
            ([edition('123', 1999)], 'WSOY', ('', None)),
        ]:
            with self.subTest(records):
                Title.objects.all().delete()
                self.finna.return_value = records
                copy = self.look_up('A', 'Bee', publisher=publisher).copies.get()
                self.assertEqual((copy.isbn, copy.year), expected)

    def test_marks_of_publishers(self):
        for spine, other, same in [
            ('ff', 'Faber & Faber Ltd', True), ('Faber and Faber (ff)', 'Faber & Faber', True),
            ('SKS', 'Suomalaisen Kirjallisuuden Seura', True), ('W&N', 'Weidenfeld & Nicolson', True),
            ('Velo Press', 'VeloPress', True), ('VeloPress', 'Velo Press', True),
            ('P', 'Kustannusliike Parkko', False), ('ff', 'Picador', False), ('(ff)', 'Faber', False),
        ]:  # fmt: skip
            with self.subTest(spine):
                words = lookups.publisher_words(spine)
                self.assertEqual(bool(words) and words <= lookups.publisher_words(other), same)

    def test_editions_of_books_that_are_already_here(self):
        records = [record('A', isbn='9780306406157', year=1999, publishers=['Faber & Faber'])]
        for name, publisher, year in [
            ('A', 'ff', None), ('B, 2nd Edition', 'ff', None), ('C', 'ff', 2001), ('D', 'P', None),
        ]:  # fmt: skip
            title = Title.objects.create(name=name)
            Copy.objects.create(title=title, publisher=publisher, year=year)
            Lookup.objects.create(title=title, status=Status.FOUND, records=records)
        for count in (1, 0):
            out = io.StringIO()
            call_command('fill_in_editions', stdout=out)
            self.assertIn(f'{count} filled in.', out.getvalue())
        self.assertEqual(
            list(Copy.objects.order_by('title__name').values_list('isbn', 'year')),
            [('9780306406157', 1999), ('', None), ('', 2001), ('', None)],
        )

    def test_refused_batch_is_split(self):
        titles = [Title.objects.create(name=name, author='Bee') for name in 'GHIJ']

        def answer(books):
            if len(books) > 1 or books[0][0] == 'G':
                raise sources.Refused
            return [record(books[0][0], 'Bee')]

        self.finna.side_effect = answer
        lookups.request(titles)
        lookups.work_once()
        found = Lookup.objects.order_by('title__name').values_list('status', flat=True)
        self.assertEqual(list(found), [Status.MISSING] + [Status.FOUND] * 3)

    def test_source_does_not_work(self):
        titles = [Title.objects.create(name=name) for name in 'ABCDE']
        lookups.request(titles)
        self.finna.side_effect = sources.SourceError('No answer')
        self.assertFalse(lookups.work_once())
        self.assertEqual(Lookup.objects.filter(status=Status.FAILED).count(), 4)
        self.assertEqual(Lookup.objects.filter(status=Status.WAITING).count(), 1)
        self.finna.side_effect = None
        self.client.post(reverse('lookup_start'))
        self.assertEqual(Lookup.objects.filter(status=Status.WAITING).count(), 5)

    def test_an_odd_record_leaves_out_only_its_own_book(self):
        titles = [Title.objects.create(name=name, author='Bee') for name in 'ABCDE']

        def answer(books):
            records = [record(name, 'Bee') for name, _ in books]
            for odd in records:
                if odd['titles'] == ['C']:
                    del odd['classes']
            return records

        self.finna.side_effect = answer
        lookups.request(titles)
        with self.assertLogs('catalogue.lookups', 'ERROR') as logged:
            self.assertTrue(lookups.work_once())
        self.assertEqual(len(logged.output), 1)
        self.assertTrue(lookups.work_once())
        found = dict(Lookup.objects.values_list('title__name', 'status'))
        self.assertEqual(found, dict.fromkeys('ABDE', Status.FOUND) | {'C': Status.FAILED})
        page = self.client.get(reverse('lookups'))
        self.assertContains(page, '1 failed')
        self.assertContains(page, titles[2].get_absolute_url())
        self.assertContains(page, 'could not be understood')

    def test_book_changed_during_the_lookup(self):
        title = Title.objects.create(name='A', author='B')
        lookups.request([title])

        def answer(books):
            Title.objects.filter(pk=title.pk).update(name='C')
            return [record('A', 'B')]

        self.finna.side_effect = answer
        lookups.work_once()
        self.assertEqual(Lookup.objects.get().status, Status.WAITING)

    def test_only_books_are_looked_up(self):
        titles = [Title.objects.create(name='A', kind='magazine'), Title.objects.create(name=Title.UNKNOWN)]
        lookups.request(titles)
        self.assertFalse(Lookup.objects.exists() or lookups.not_looked_up().exists())


class LookupPageTests(LookupTestCase):
    def setUp(self):
        super().setUp()
        self.finna.return_value = [
            record('Kotiruoka : reseptejä', 'Isotalo, Kaisa', genres=['keittokirjat']),
            record('Kotiruoka : reseptejä', 'Isotalo, Kaisa', year=1994),
            record('Kotiruoka', 'Reinilä, Edit'),
        ]
        self.title = self.look_up('Kotiruoka')
        self.page = reverse('lookup_choose', args=[self.title.lookup.pk])

    def test_choose(self):
        self.assertContains(self.client.get(reverse('home')), '1 book to check')
        response = self.client.get(reverse('lookups'))
        self.assertContains(response, 'Kaisa Isotalo', count=1)
        response = self.client.post(self.page, {'choice': 0}, follow=True)
        self.assertContains(response, 'was filled in')
        self.title.refresh_from_db()
        self.assertEqual((self.title.name, self.title.author), ('Kotiruoka', 'Kaisa Isotalo'))
        self.assertEqual(self.title.categories.get().name, 'keittokirjat')
        # The form of an old page cannot change the choice.
        self.assertContains(self.client.post(self.page, {'choice': 0}, follow=True), 'nothing was saved')

    def test_publisher_on_the_spine_comes_first(self):
        records = [record('A', 'Common, C')] * 3 + [record('A', 'Rare, R', publishers=['Valitut Palat'])]
        self.finna.return_value = records
        title = self.look_up('A', publisher='Valitut palat')
        found = lookups.suggestions(title.lookup)
        self.assertEqual([group['author'] for group in found], ['R Rare', 'C Common'])
        response = self.client.get(reverse('lookups'))
        self.assertContains(response, 'Valitut palat on the spine')

    def test_choose_and_rename(self):
        self.client.post(self.page, {'choice': 0, 'rename': 'on'})
        self.title.refresh_from_db()
        self.assertEqual(self.title.name, 'Kotiruoka: reseptejä')

    def test_a_book_that_is_already_here_becomes_a_copy_of_it(self):
        bookcase = Bookcase.objects.create(label='d-1')
        services.set_shelf_count(bookcase, 2)
        first, second = bookcase.shelves.all()
        same = Title.objects.create(name='Kotiruoka', author='Kaisa Isotalo')
        Copy.objects.create(title=same, shelf=first, position=1)
        moved = self.title.copies.get()
        services.place(Copy.objects.create(title=Title.objects.create(name='Muu')), second)
        services.place(moved, second)
        response = self.client.post(self.page, {'choice': 0}, follow=True)
        self.assertContains(response, 'You already had Kaisa Isotalo: Kotiruoka')
        self.assertContains(response, 'You have 2 copies')
        self.assertFalse(Title.objects.filter(pk=self.title.pk).exists())
        moved.refresh_from_db()
        self.assertEqual((moved.title, moved.shelf, moved.position), (same, second, 2))
        self.assertEqual(same.copies.count(), 2)
        # The page is old now, for example after a double click.
        self.assertContains(self.client.post(self.page, {'choice': 0}, follow=True), 'nothing was saved')

    def test_rename_does_not_make_two_entries(self):
        # They can be two volumes of a set, so they are not joined either.
        Title.objects.create(name='Kotiruoka: reseptejä', author='Kaisa Isotalo')
        response = self.client.post(self.page, {'choice': 0, 'rename': 'on'}, follow=True)
        self.assertContains(response, 'You already have Kaisa Isotalo: Kotiruoka: reseptejä')
        self.title.refresh_from_db()
        self.assertEqual((self.title.name, self.title.author), ('Kotiruoka', ''))
        self.assertEqual(Lookup.objects.get().status, Status.CHECK)

    def test_joining_fills_in_a_book_that_was_not_found(self):
        same = Title.objects.create(name='Kotiruoka', author='Kaisa Isotalo')
        Lookup.objects.create(title=same, status=Status.MISSING)
        self.client.post(self.page, {'choice': 0})
        self.assertEqual(Title.objects.get(), same)
        self.assertEqual(Lookup.objects.get().status, Status.FOUND)
        self.assertEqual(same.categories.get().name, 'keittokirjat')

    def test_joining_keeps_what_was_found_before(self):
        same = Title.objects.create(name='Kotiruoka', author='Kaisa Isotalo')
        Lookup.objects.create(title=same, status=Status.FOUND, records=[record('Kotiruoka')])
        self.client.post(self.page, {'choice': 0})
        self.assertEqual(Lookup.objects.get().records, [record('Kotiruoka')])
        self.assertFalse(same.categories.exists())

    def test_a_translation_is_not_joined(self):
        Title.objects.create(name='Kotiruoka', author='Kaisa Isotalo', language='Swedish')
        Title.objects.filter(pk=self.title.pk).update(language='Finnish')
        self.client.post(self.page, {'choice': 0})
        self.assertEqual(Title.objects.count(), 2)

    def test_none_of_these(self):
        self.client.post(self.page, {'choice': 'none'})
        self.assertEqual(Lookup.objects.get().status, Status.LEFT)
        self.assertNotContains(self.client.get(reverse('home')), 'to check')

    def test_none_of_these_on_an_old_page(self):
        self.client.post(self.page, {'choice': 0})
        response = self.client.post(self.page, {'choice': 'none'}, follow=True)
        self.assertContains(response, 'nothing was saved')
        lookup = Lookup.objects.get()
        self.assertEqual((lookup.status, len(lookup.records)), (Status.FOUND, 2))

    def test_a_book_not_found_is_right(self):
        Lookup.objects.update(status=Status.MISSING, records=[])
        self.assertContains(self.client.get(reverse('lookups')), 'value="right"')
        self.client.post(self.page, {'choice': 'right'})
        self.assertEqual(Lookup.objects.get().status, Status.LEFT)

    def test_nonsense(self):
        for choice in ('', 'x', '99'):
            self.assertEqual(self.client.post(self.page, {'choice': choice}).status_code, 302)
        self.assertEqual(Lookup.objects.get().status, Status.CHECK)

    def test_correcting_a_title_looks_it_up_again(self):
        self.client.post(self.page, {'choice': 0})
        page = reverse('title_edit', args=[self.title.pk])
        data = {'name': 'Kotiruoka', 'author': 'Kaisa Isotalo', 'kind': 'book', 'language': 'Finnish'}
        self.client.post(page, data)
        self.assertEqual(Lookup.objects.get().status, Status.FOUND)
        self.client.post(page, data | {'name': 'Muu'})
        self.assertEqual(Lookup.objects.get().status, Status.WAITING)
        self.assertFalse(self.title.categories.exists())

    def test_saved_books_are_queued(self):
        bookcase = Bookcase.objects.create(label='d-1')
        services.set_shelf_count(bookcase, 1)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse('book_add'), {'name': 'B', 'kind': 'book', 'shelf': bookcase.shelves.get().pk})
        self.assertEqual(Title.objects.get(name='B').lookup.status, Status.WAITING)
        self.started.assert_called()

    def test_title_page(self):
        self.client.post(self.page, {'choice': 0})
        response = self.client.get(self.title.get_absolute_url())
        self.assertContains(response, 'https://www.finna.fi/Record/1')

    def test_only_the_class_is_shown(self):
        category = Category.objects.create(kind='class', code='68.2', name='Ruoanvalmistus')
        other = Title.objects.create(name='68 ways, 2 pans')
        Copy.objects.create(title=other)
        self.client.post(self.page, {'choice': 0})
        self.title.categories.add(category)
        response = self.client.get(self.title.get_absolute_url())
        self.assertContains(response, '68.2 Ruoanvalmistus')
        # The genre is only in the section that is closed at first (D28).
        before, inside = response.content.decode().split('<details')
        self.assertNotIn('keittokirjat', before)
        self.assertIn('keittokirjat', inside)
        # A genre is hidden, but finds the book.
        self.assertContains(self.client.get(reverse('search'), {'q': 'keittokirjat'}), 'Kotiruoka')
        response = self.client.get(category.get_absolute_url())
        self.assertContains(response, '1 book.')
        self.assertContains(response, 'Kotiruoka')
        self.assertNotContains(response, 'ways')
