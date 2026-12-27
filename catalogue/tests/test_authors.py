from unittest import mock

from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .. import authors, sources, statistics
from ..countries import today
from ..models import Author, Copy, Lookup, Title
from ..text import clean_author
from .test_lookups import record

Status = Author.Status


def person(name='Ha Jin', *countries, links=10, work=('writer',), text='', pk=None):
    return {
        'name': name, 'id': pk or f'Q{abs(hash((name, countries, links, tuple(work))))}', 'links': links,
        'text': text, 'countries': list(countries), 'work': list(work),
    }  # fmt: skip


class RuleTests(SimpleTestCase):
    def test_today(self):
        for old, new in [
            (['Kingdom of Saxony', 'Switzerland'], ['Germany', 'Switzerland']),
            (['Russian Empire'], ['Russia']),
            (['Russian Empire', 'Grand Duchy of Finland'], ['Finland']),
            (['Russian Empire', 'United States'], ['Russia', 'United States']),
            (['Cisleithania', 'Czechoslovakia'], ['Czech Republic']),
            (['United Kingdom of Great Britain and Ireland', 'Ireland'], ['Ireland']),
            (['Tang dynasty'], ['China']),
            (['Kingdom of Egypt'], ['Egypt']),
            (['statelessness'], []),
            (['Peru'], ['Peru']),
        ]:
            with self.subTest(old):
                self.assertEqual(today(old), new)

    def test_clean(self):
        for name, clean in [
            ('Edited by Irving Howe', 'Irving Howe'), ('Juho Saari (toim.)', 'Juho Saari'),
            ('Toim. Timo Mykrä', 'Timo Mykrä'), ('John D. Gartner', 'John D. Gartner'),
            ('Ed McBain', 'Ed McBain'), ('Carreras editor', 'Carreras'), ('(toim.)', ''), ('editors', ''),
            ('H.D.', 'H.D.'),
        ]:  # fmt: skip
            with self.subTest(name):
                self.assertEqual(clean_author(name), clean)

    def test_choose(self):
        writer, footballer = person('x', 'Finland'), person('x', 'Peru', links=80, work=['football player'])
        for people, status in [
            ([], Status.MISSING),
            ([person('x')], Status.MISSING),
            ([writer], Status.FOUND),
            ([writer, footballer], Status.FOUND),
            ([writer, person('x', 'Peru', links=9)], Status.CHECK),
            ([writer, person('x', 'Finland', links=9)], Status.FOUND),
            ([person('x', 'Finland', links=2), footballer], Status.CHECK),
            ([person('x', 'Finland', links=1, work=[])], Status.FOUND),
            ([person('x', 'Finland', links=1, work=['pianist'])], Status.CHECK),
            ([person('x', 'France', links=84, work=['composer'])], Status.FOUND),
            # The likeliest one has no country in Wikidata.
            ([person('x', links=161), writer], Status.CHECK),
            ([person('x', links=0, work=['researcher']), person('x', 'Peru', links=0)], Status.FOUND),
        ]:
            with self.subTest(people):
                self.assertEqual(authors.choose(people)[0], status)

    def test_choose_by_surname(self):
        goethe = person('Goethe', 'Germany', links=250)
        for people, status in [
            ([goethe, person('Goethe', 'Peru', links=3)], Status.FOUND),
            ([goethe, person('Goethe', 'Peru', links=90)], Status.CHECK),
            ([person('Burke', 'Ireland', links=30)], Status.CHECK),
        ]:
            with self.subTest(people):
                self.assertEqual(authors.choose(people, only_surname=True)[0], status)


class CountryTests(TestCase):
    def add(self, author, name='A', records=(), **values):
        title = Title.objects.create(name=name, author=author, **values)
        if records:
            Lookup.objects.create(title=title, status=Lookup.Status.FOUND, records=list(records))
        Copy.objects.create(title=title)
        return title

    def look_up(self, *people):
        """Look up all new authors, with these people as Wikidata's answer. Return the searches."""
        with mock.patch.object(authors, 'start'):
            authors.look_up_new()
        with mock.patch.object(sources, 'search_wikidata', return_value=list(people)) as search:
            while authors.work_once(authors.in_catalogue()):
                pass
        return [call.args[0] for call in search.call_args_list]

    def nationalities(self):
        sections = statistics.collect()['sections']
        section = next(s for s in sections if s['name'] == "Authors' nationalities")
        return {row['label']: row['count'] for row in section['rows']}

    def test_look_up(self):
        self.add('HA JIN')
        self.add('Edited by Ha Jin & Nobody')
        self.add('Magazine', kind='magazine')
        searches = self.look_up(person('Ha Jin', 'China', 'United States'))
        self.assertEqual(searches, [['Ha Jin', 'Nobody']])
        found = {author.key: (author.status, author.countries) for author in Author.objects.all()}
        self.assertEqual(found, {
            'ha jin': (Status.FOUND, ['China', 'United States']), 'nobody': (Status.MISSING, []),
        })  # fmt: skip
        self.assertEqual(self.nationalities(), {'China': 2, 'United States': 2})
        self.assertEqual(self.look_up(), [])
        self.add('New One')
        self.assertEqual(self.look_up(), [['New One']])
        self.assertEqual(self.nationalities()['Not known'], 1)

    def test_full_name_from_the_library(self):
        self.add('Giddens', records=[record('A', 'Giddens, Anthony')])
        self.add('Platon', records=[record('A', 'Platon, 428 eaa.-348 eaa.')])
        searches = self.look_up(
            person('Anthony Giddens', 'United Kingdom', links=5),
            person('Giddens', 'Peru', links=200),
            person('Platon', 'Classical Athens', links=300),
        )
        self.assertEqual(searches, [['Anthony Giddens', 'Giddens', 'Platon']])
        self.assertEqual(Author.objects.get(key='giddens').countries, ['United Kingdom'])
        self.assertEqual(Author.objects.get(key='platon').countries, ['Greece'])

    def test_batches(self):
        for number in range(3):
            self.add(f'Some Author{number}')
        with mock.patch.object(sources, 'WIKIDATA_BATCH', 2):
            self.assertEqual([len(names) for names in self.look_up()], [2, 1])

    def test_a_failed_search_is_tried_in_halves(self):
        def search(names):
            if len(names) > 10:
                raise sources.SourceError('No answer')
            return [person(name, 'Peru') for name in names]

        names = [f'Some Author{number}' for number in range(12)]
        with (
            mock.patch.object(sources, 'search_wikidata', side_effect=search),
            mock.patch.object(sources, 'WIKIDATA_PAUSE', 0),
        ):
            self.assertEqual([p['name'] for p in authors._search(names)], names)

    def test_an_odd_answer_leaves_out_only_its_own_author(self):
        def search(names):
            if 'Some Author3' in names:
                raise KeyError('links')
            return [person(name, 'Peru') for name in names]

        for number in range(5):
            self.add(f'Some Author{number}')
        with mock.patch.object(authors, 'start'):
            authors.look_up_new()
        with (
            mock.patch.object(sources, 'search_wikidata', side_effect=search),
            mock.patch.object(sources, 'WIKIDATA_PAUSE', 0),
            self.assertLogs('catalogue.authors', 'ERROR') as logged,
        ):
            self.assertFalse(authors.work_once(authors.in_catalogue()))
        self.assertEqual(len(logged.output), 1)
        self.assertEqual(Author.objects.get(status=Status.MISSING).name, 'Some Author3')
        self.assertEqual(Author.objects.filter(status=Status.FOUND).count(), 4)

    def test_a_failed_lookup_can_be_continued(self):
        self.add('Ha Jin')
        with mock.patch.object(authors, 'start'):
            authors.look_up_new()
        error = sources.SourceError('No answer from Wikidata.')
        with (
            mock.patch.object(sources, 'search_wikidata', side_effect=error),
            mock.patch.object(authors, 'connection'), mock.patch.object(authors, 'close_old_connections'),
        ):  # fmt: skip
            authors._work()
        self.addCleanup(setattr, authors, '_problem', '')
        response = self.client.get(reverse('countries'))
        self.assertContains(response, 'No answer from Wikidata.')
        self.assertContains(response, 'Continue')

    def test_check_page(self):
        self.add('<b>John</b> Gray', name='<i>Dogs')
        self.add('Nobody <b>', name='B')
        people = [person('<b>John< Gray', c, pk=f'Q{n}', text='<u>text') for n, c in enumerate(['UK', 'Peru'])]
        with mock.patch.object(authors, 'author_names', side_effect=lambda author: [author]):
            people = [p | {'name': '<b>John</b> Gray'} for p in people]
            self.look_up(*people)
            response = self.client.get(reverse('countries'))
        for text in ('UK', 'Peru', 'https://www.wikidata.org/wiki/Q1', 'None of these', '1 not found'):
            self.assertContains(response, text)
        for text in ('<b>John', '<i>Dogs', '<u>text', 'Nobody <b>'):
            self.assertNotContains(response, text)

    def save(self, **data):
        return self.client.post(reverse('country_save'), {'name': 'John Gray', **data}, follow=True)

    def test_choose_a_suggestion(self):
        self.add('John Gray')
        self.look_up(person('John Gray', 'United Kingdom', pk='Q1'), person('John Gray', 'Peru', pk='Q2'))
        author = Author.objects.get()
        self.assertEqual((author.status, author.countries), (Status.CHECK, []))
        self.assertContains(self.save(person='Q9'), 'not there any more')
        self.assertContains(self.save(person='Q2'), 'John Gray: Peru.')
        author.refresh_from_db()
        self.assertEqual((author.status, author.countries, author.person['id']), (Status.HAND, ['Peru'], 'Q2'))

    def test_type_the_countries(self):
        self.add('John Gray')
        self.add('Ha Jin')
        self.look_up(person('Ha Jin', 'United States'))
        response = self.save(countries=' united  states, wales,, United States', on_page='1')
        self.assertRedirects(response, reverse('author', query={'name': 'John Gray'}))
        self.assertContains(response, 'United States, Wales')
        author = Author.objects.get(key='john gray')
        self.assertEqual((author.status, author.countries), (Status.HAND, ['United States', 'Wales']))
        self.assertContains(self.save(none='1', countries='Peru'), 'John Gray: no country.')
        self.assertEqual(self.nationalities(), {'United States': 1, 'Not known': 1})

    def test_author_page(self):
        self.add('John Gray & Ha Jin')
        page = reverse('author', query={'name': 'John Gray'})
        self.assertContains(self.client.get(page), 'Country not known')
        # Typed before the lookup, so the lookup does not touch it.
        self.save(countries='Peru', on_page='1')
        self.assertEqual(self.look_up(), [['Ha Jin']])
        self.assertContains(self.client.get(page), 'Peru')
        self.assertNotContains(self.client.get(reverse('author', query={'name': 'Nobody'})), 'Country')

    def test_corrected_name(self):
        title = self.add('Jon Gray')
        self.look_up()
        title.author = 'John Gray'
        title.save()
        response = self.client.get(reverse('countries'))
        self.assertContains(response, '1 author not looked up yet')
        self.assertNotContains(response, 'Jon Gray')


class WikidataTests(SimpleTestCase):
    def test_search(self):
        def field(value):
            return {'type': 'literal', 'value': value}

        row = {
            'name': field('Ha Jin'), 'person': field('http://www.wikidata.org/entity/Q1'),
            'links': field('20'), 'countries': field('China|United States'), 'work': field(''),
        }  # fmt: skip
        with mock.patch.object(sources, '_get', return_value={'results': {'bindings': [row]}}) as get:
            people = sources.search_wikidata(['Ha Jin', 'a "b" \\'])
        self.assertEqual(people, [{
            'name': 'Ha Jin', 'id': 'Q1', 'links': 20, 'text': '', 'work': [],
            'countries': ['China', 'United States'],
        }])  # fmt: skip
        query = get.call_args.args[2]['query']
        self.assertIn('"Ha Jin"@fi', query)
        self.assertIn(r'"a \"b\" \\"@en', query)
