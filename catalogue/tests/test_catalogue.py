import sqlite3
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.db import transaction
from django.test import SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.urls import reverse

from .. import services
from ..models import Bookcase, Category, Copy, Room, Shelf, Title
from ..text import author_names, clean_isbn, isbn_forms, normalise, split_authors


class TextTests(SimpleTestCase):
    def test_normalise(self):
        self.assertEqual(normalise('SYVÄRIN  takana!'), 'syvarin takana')
        self.assertEqual(normalise('Kapuściński'), 'kapuscinski')
        self.assertEqual(normalise("China's / CHINA’S"), 'chinas chinas')
        self.assertEqual(normalise('欧阳应霁'), '欧阳应霁')

    def test_clean_isbn(self):
        self.assertEqual(clean_isbn('978-0-306-40615-7'), '9780306406157')
        self.assertEqual(clean_isbn('0-8044-2957-x'), '080442957X')
        for wrong in ('978-0-306-40615-8', '0306406153', '123', 'abc'):
            with self.subTest(wrong), self.assertRaises(ValueError):
                clean_isbn(wrong)

    def test_isbn_forms(self):
        for short, long in [
            ('0306406152', '9780306406157'),
            ('080442957X', '9780804429573'),
            ('9524711281', '9789524711289'),
        ]:
            with self.subTest(short):
                self.assertEqual(isbn_forms(short), {short, long})
                self.assertEqual(isbn_forms(long), {short, long})
        self.assertEqual(isbn_forms('979-10-90636-07-1'), {'9791090636071'})
        for wrong in ('', '9780306406158', '1234567890123', 'talvisota'):
            self.assertEqual(isbn_forms(wrong), set())

    def test_split_authors(self):
        for author, names in [
            ('Paul Auster', ['Paul Auster']),
            ('Allan Janik & Stephen Toulmin', ['Allan Janik', 'Stephen Toulmin']),
            ('A. Aho, B. Ek ja C. Oja', ['A. Aho', 'B. Ek', 'C. Oja']),
            ('Wong/Liu', ['Wong', 'Liu']),
            ('Seneca; Juhana Torkki', ['Seneca', 'Juhana Torkki']),
            ('Anders Sandberg', ['Anders Sandberg']),
            ('N/A', ['N/A']),
            ('Sperling • McFadden', ['Sperling', 'McFadden']),
            ('Jonathan Spence – Annping Chin', ['Jonathan Spence', 'Annping Chin']),
            ('Steve Ignorant with Steve Pottinger', ['Steve Ignorant', 'Steve Pottinger']),
            ('Andrews-Hanna', ['Andrews-Hanna']),
        ]:
            with self.subTest(author):
                parts = split_authors(author)
                self.assertEqual([name for name, _ in parts], names)
                self.assertEqual(''.join(name + separator for name, separator in parts), author)

    def test_author_names(self):
        for author, names in [
            ('Edited by Irving Howe and Ilana Wiener Howe', ['Irving Howe', 'Ilana Wiener Howe']),
            ('Pucher and Buehler, editors', ['Pucher', 'Buehler']),
            ('Ekkehard Martens/Herbert Schnädelbach (Hg.)', ['Ekkehard Martens', 'Herbert Schnädelbach']),
            ('', []), ('&', []), ('editors', []),
        ]:  # fmt: skip
            with self.subTest(author):
                self.assertEqual(author_names(author), names)


class CatalogueMixin:
    def setUp(self):
        self.bookcase = Bookcase.objects.create(label='b-1')
        services.set_shelf_count(self.bookcase, 3)
        self.one, self.two, self.three = self.bookcase.shelves.order_by('number')

    def add(self, name, shelf=None, position=None, **title):
        copy = Copy(title=Title.objects.create(name=name, **title))
        services.place(copy, shelf, position)
        return copy

    def names(self, shelf):
        rows = shelf.copies.order_by('position').values_list('position', 'title__name')
        self.assertEqual([p for p, _ in rows], list(range(1, len(rows) + 1)))
        return ''.join(name for _, name in rows)


class CatalogueTestCase(CatalogueMixin, TestCase):
    pass


class PlaceTests(CatalogueTestCase):
    def setUp(self):
        super().setUp()
        self.a, self.b, self.c = (self.add(name, self.one) for name in 'ABC')

    def test_new_copy_goes_last_or_to_its_position(self):
        self.add('D', self.one, 2)
        self.add('E', self.one, 99)
        self.assertEqual(self.names(self.one), 'ADBCE')

    def test_move_within_shelf(self):
        services.place(self.a, self.one, 3)
        self.assertEqual(self.names(self.one), 'BCA')
        services.place(self.a, self.one, 1)
        self.assertEqual(self.names(self.one), 'ABC')

    def test_move_to_another_shelf_closes_the_gap(self):
        self.add('X', self.two)
        services.place(self.b, self.two, 1)
        self.assertEqual(self.names(self.one), 'AC')
        self.assertEqual(self.names(self.two), 'BX')

    def test_take_off_the_shelf(self):
        services.place(self.a, None)
        self.a.refresh_from_db()
        self.assertEqual((self.a.shelf, self.a.position), (None, None))
        self.assertEqual(self.names(self.one), 'BC')

    def places(self, copy):
        return [str(move) for move in Copy.objects.get(pk=copy.pk).previous_places]

    def test_two_previous_places_are_shown(self):
        self.assertEqual(self.places(self.a), [])
        services.place(self.a, self.one, 2)
        self.assertEqual(self.places(self.a), [])
        services.place(self.a, self.two)
        services.place(self.a, self.three)
        self.assertEqual(self.places(self.a), ['b-1, shelf 2', 'b-1, shelf 1'])
        services.place(self.a, None)
        self.assertEqual(self.places(self.a), ['b-1, shelf 3', 'b-1, shelf 2'])
        # Back where it was: it never really left.
        services.place(self.a, self.three)
        self.assertEqual(self.places(self.a), ['b-1, shelf 2', 'b-1, shelf 1'])
        self.two.delete()
        self.assertEqual(self.places(self.a), ['b-1, shelf 2', 'b-1, shelf 1'])

    def test_reason_for_the_holding_shelf(self):
        new = self.add('N')
        self.assertEqual((new.away, new.place), ('', 'No place yet'))
        services.arrange(self.one, [self.c, self.a], [self.b])
        self.assertEqual(self.names(self.one), 'CA')
        services.place(self.a, None)
        for copy, away in [(self.a, 'removed'), (self.b, 'not_seen')]:
            copy.refresh_from_db()
            self.assertEqual((copy.away, copy.place), (away, 'Holding shelf'))
        # Saving the edit page of a copy on the holding shelf keeps the reason.
        services.place(self.b, None)
        self.assertEqual(self.b.away, 'not_seen')
        services.place(self.b, self.two)
        self.assertEqual(self.b.away, '')

    def test_delete_copy(self):
        second = Copy(title=self.a.title)
        services.place(second, self.two)
        services.delete_copy(self.a)
        self.assertEqual(self.names(self.one), 'BC')
        self.assertTrue(Title.objects.filter(name='A').exists())
        services.delete_copy(second)
        self.assertFalse(Title.objects.filter(name='A').exists())


class SearchTests(CatalogueTestCase):
    def found(self, query):
        return sorted(copy.title.name for copy in services.search(query))

    def test_search(self):
        porvali = self.add('SYVÄRIN TAKANA', self.one, author='Mikko Porvali')
        self.add('Imperium', author='Ryszard Kapuściński')
        porvali.title.categories.add(
            Category.objects.create(kind='class', code='84.2', name='Jännitys')
        )
        porvali.isbn = '9780306406157'
        porvali.save()
        for query in ('syvärin', 'SYVARIN', 'porvali takana', 'jännitys', '978-0-306-40615-7'):
            with self.subTest(query):
                self.assertEqual(self.found(query), ['SYVÄRIN TAKANA'])
        self.assertEqual(self.found('kapuscinski'), ['Imperium'])
        for query in ('', '  ', '%', 'porvali imperium'):
            with self.subTest(query):
                self.assertEqual(self.found(query), [])

    def test_every_copy_is_found_once(self):
        copy = self.add('Tao', self.one)
        for name in ('tao', 'taolaisuus'):
            copy.title.categories.add(Category.objects.create(kind='subject', name=name))
        services.place(Copy(title=copy.title), self.two)
        self.assertEqual(self.found('tao'), ['Tao', 'Tao'])


class SummaryTests(CatalogueTestCase):
    def test_summary(self):
        def summary():
            return services.summaries([self.bookcase])[self.bookcase.pk]

        self.assertEqual(summary(), '0 books')
        self.add('A', self.one)
        self.assertEqual(summary(), '1 book (1, 0, 0)')
        self.add('B', self.three)
        self.add('M', self.two, kind='map')
        self.add('P', self.two, kind='magazine')
        self.add('Q', self.three, kind='magazine')
        self.assertEqual(
            summary(), '2 books (1, 0, 1), 2 magazines on shelves 2, 3, map on shelf 2'
        )


class BackupTests(CatalogueMixin, TransactionTestCase):
    # Not inside a transaction, because SQLite cannot make a backup there.
    def test_backup_holds_the_catalogue(self):
        self.add('A', self.one)
        with tempfile.TemporaryDirectory() as folder:
            first, second = services.back_up(folder), services.back_up(folder)
            self.assertNotEqual(first, second)
            saved = sqlite3.connect(first)
            self.assertEqual(saved.execute('SELECT name FROM catalogue_title').fetchall(), [('A',)])
            saved.close()
            call_command('backup', folder, stdout=StringIO())
            self.assertEqual(len(list(Path(folder).iterdir())), 3)

    def test_backup_button(self):
        self.assertEqual(self.client.get(reverse('back_up')).status_code, 405)
        with tempfile.TemporaryDirectory() as folder, override_settings(BACKUP_DIR=folder):
            response = self.client.post(reverse('back_up'), follow=True)
            self.assertContains(response, 'was backed up to')
            self.assertEqual(len(list(Path(folder).iterdir())), 1)

    def test_no_backup_inside_a_transaction(self):
        with transaction.atomic(), self.assertRaises(RuntimeError):
            services.back_up()


class PageTests(CatalogueTestCase):
    def post(self, page, /, *args, **data):
        return self.client.post(reverse(page, args=args), data, follow=True)

    def test_every_page_opens(self):
        copy = self.add('A & B', self.one, author='<b>x</b>')
        self.add('Loose')
        pages = [
            reverse('home'), reverse('statistics'), reverse('countries'), reverse('holding'), reverse('author'),
            reverse('author') + '?name=<b>x</b>', reverse('search') + '?q=a', reverse('search'),
            reverse('bookcase_add'), reverse('book_add'), reverse('book_add') + '?shelf=zz',
            reverse('bookcase', args=[self.bookcase.pk]),
            reverse('bookcase_edit', args=[self.bookcase.pk]),
            reverse('bookcase_delete', args=[self.bookcase.pk]),
            reverse('shelf', args=[self.one.pk]), reverse('shelf_edit', args=[self.one.pk]),
            reverse('title', args=[copy.title.pk]), reverse('title_edit', args=[copy.title.pk]),
            reverse('copy_add', args=[copy.title.pk]), reverse('copy_edit', args=[copy.pk]),
            reverse('copy_remove', args=[copy.pk]),
        ]  # fmt: skip
        for page in pages:
            with self.subTest(page):
                response = self.client.get(page)
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, '<b>x</b>')

    def test_letters_inside_a_longer_word_come_last(self):
        zee = self.add('Quantum Field Theory', self.one, author='A. Zee')
        zee.title.categories.add(Category.objects.create(kind='subject', name='hiukkasfysiikka'))
        self.add('ajatus 75', self.one, author='SFY')
        copies = list(services.search('sfy'))
        self.assertEqual([(c.title.name, c.inside) for c in copies],
                         [('ajatus 75', False), ('Quantum Field Theory', True)])  # fmt: skip
        page = self.client.get(reverse('search'), {'q': 'SFY'}).content.decode()
        places = [page.index(text) for text in (
            '2 found', 'ajatus 75', 'Found inside a longer word', 'Quantum', 'subject: hiukkasfysiikka',
        )]  # fmt: skip
        self.assertEqual(places, sorted(places))
        # Every word must start a word for a book to be among the first.
        self.assertEqual([c.inside for c in services.search('zee sfy')], [True])
        self.assertEqual(services.why_found(zee.title, 'zee sfy'), ['subject: hiukkasfysiikka'])
        self.assertEqual([c.inside for c in services.search('zee hiukkas')], [False])
        response = self.client.get(reverse('search'), {'q': 'zee'})
        self.assertNotContains(response, 'inside a longer word')

    def test_reason_shows_the_word_as_it_is_written(self):
        talvi = self.add('Talvisodan ”jäämiehet”', self.one, author='Aino Hartikainen')
        for query, reasons in [
            ('sodan', ['title: Talvisodan']),
            ('aamie', ['title: ”jäämiehet”']),
            ('art sodan', ['author: Hartikainen', 'title: Talvisodan']),
        ]:
            with self.subTest(query):
                self.assertEqual([c.inside for c in services.search(query)], [True])
                self.assertEqual(services.why_found(talvi.title, query), reasons)

    def test_author_links(self):
        joint = self.add('Joint', self.one, author='Umberto Eco & Riitta Ek')
        self.add('Loose', author='ECO')
        economics = self.add('Economics', self.one, author='Ann Economou')
        economics.title.categories.add(Category.objects.create(kind='subject', name='eco'))
        self.add('No author', self.one)
        eco = '<a href="/authors/?name=Umberto+Eco">Umberto Eco</a>'
        for page in (
            reverse('shelf', args=[self.one.pk]), reverse('title', args=[joint.title_id]),
            reverse('search') + '?q=joint', reverse('author') + '?name=ek',
        ):  # fmt: skip
            with self.subTest(page):
                response = self.client.get(page)
                self.assertContains(response, eco)
                self.assertContains(response, ' &amp; <a href="/authors/?name=Riitta+Ek">')
        self.assertContains(self.client.get(reverse('holding')), 'name=ECO">ECO</a>')
        self.add('Edited', self.two, author='Edited by Eva Ax and Bo Ho, editors')
        response = self.client.get(reverse('shelf', args=[self.two.pk]))
        link = '<a href="/authors/?name=Eva+Ax">Edited by Eva Ax</a> and <a href="/authors/?name=Bo+Ho">Bo Ho</a>'
        self.assertContains(response, link + ', editors')
        for name, found in [
            ('Eco', ['Joint', 'Loose']), ('Umberto Eco', ['Joint']), ('riitta ék', ['Joint']),
            ('', []), ('&', []),
        ]:  # fmt: skip
            with self.subTest(name):
                self.assertEqual([c.title.name for c in services.by_author(name)], found)

    def test_books_with_only_the_surname_are_apart(self):
        self.add('Norwegian Wood', self.one, author='Haruki Murakami')
        self.add('Kafka', self.one, author='MURAKAMI')
        self.add('Joint', self.one, author='Murakami & Ek')
        self.add('Coin Locker Babies', self.one, author='Ryu Murakami')
        self.add('First name', self.one, author='Haruki')
        self.add('Dispossessed', self.one, author='Le Guin')
        self.add('No author', self.one)
        for name, found in [
            ('Haruki Murakami', ['Joint', 'Kafka']), ('Ursula K. Le Guin', ['Dispossessed']),
            ('Murakami', []), ('', []),
        ]:  # fmt: skip
            with self.subTest(name):
                self.assertEqual([c.title.name for c in services.by_surname(name)], found)
        page = self.client.get(reverse('author'), {'name': 'Haruki Murakami'}).content.decode()
        places = [page.index(text) for text in (
            '1 book.', 'Norwegian Wood', 'Only the surname is known', 'Joint', 'Kafka',
        )]  # fmt: skip
        self.assertEqual(places, sorted(places))
        self.assertNotIn('Coin Locker', page)
        response = self.client.get(reverse('author'), {'name': 'Murakami'})
        self.assertNotContains(response, 'Only the surname')

    def test_isbn_is_a_full_match(self):
        copy = self.add('A', self.one)
        # Either form finds the book, whichever is stored: Finna gives 10 digits, barcodes have 13.
        for stored in ('9780306406157', '0306406152'):
            copy.isbn = stored
            copy.save()
            for query in ('978-0-306-40615-7', '9780306406157', '0-306-40615-2', '0306406152'):
                with self.subTest(stored=stored, query=query):
                    self.assertEqual([c.inside for c in services.search(query)], [False])
            self.assertFalse(services.search('978030640615').exists())

    def test_long_search_has_pages(self):
        for n in range(101):
            self.add(f'Sarja {n}', self.one)
        response = self.client.get(reverse('search'), {'q': 'sarja'})
        self.assertContains(response, '101 found')
        self.assertContains(response, 'href="?q=sarja&amp;page=2"')
        self.assertContains(self.client.get('/search/?q=sarja&page=2'), 'Page 2 of 2')

    def test_add_and_change_bookcase(self):
        self.post('bookcase_add', label='d-1', new_room='Corridor', shelf_count=6)
        bookcase = Bookcase.objects.get(label='d-1')
        self.assertEqual((bookcase.room.name, bookcase.shelves.count()), ('Corridor', 6))
        self.add('A', bookcase.shelves.get(number=6))
        edit = {'label': 'd-9', 'room': bookcase.room_id}
        response = self.post('bookcase_edit', bookcase.pk, shelf_count=5, **edit)
        self.assertContains(response, 'Shelf 6 has books on it')
        self.assertEqual(Bookcase.objects.get(pk=bookcase.pk).label, 'd-1')
        self.post('bookcase_edit', bookcase.pk, shelf_count=7, **edit)
        bookcase.refresh_from_db()
        self.assertEqual((bookcase.label, bookcase.shelves.count()), ('d-9', 7))
        self.assertEqual((bookcase.room.name, Room.objects.count()), ('Corridor', 1))

    def test_choose_a_room(self):
        page = reverse('bookcase_add')
        # Nothing to choose from yet.
        self.assertNotContains(self.client.get(page), 'name="room"')
        self.post('bookcase_add', label='a-1', new_room='Living room', shelf_count=1)
        living = Room.objects.get()
        # The room of the latest bookcase is chosen already.
        chosen = f'<option value="{living.pk}" selected>Living room</option>'
        self.assertContains(self.client.get(page), chosen, html=True)
        self.post('bookcase_add', label='a-2', room=living.pk, shelf_count=1)
        self.post('bookcase_add', label='a-3', new_room='living room', shelf_count=1)
        self.assertEqual((Room.objects.count(), living.bookcases.count()), (1, 3))
        self.post('bookcase_add', label='c-1', room=living.pk, new_room='Corridor', shelf_count=1)
        self.assertEqual(Bookcase.objects.get(label='c-1').room.name, 'Corridor')
        a2 = Bookcase.objects.get(label='a-2')
        self.assertContains(self.client.get(reverse('bookcase_edit', args=[a2.pk])), chosen, html=True)
        self.post('bookcase_edit', a2.pk, label='a-2', room='', shelf_count=1)
        self.assertIsNone(Bookcase.objects.get(pk=a2.pk).room)

    def test_bookcase_with_books_is_not_removed(self):
        copy = self.add('A', self.one)
        response = self.post('bookcase_delete', self.bookcase.pk)
        self.assertContains(response, 'Move them first')
        self.assertEqual(Shelf.objects.count(), 3)
        services.delete_copy(copy)
        self.post('bookcase_delete', self.bookcase.pk)
        self.assertFalse(Bookcase.objects.exists())

    def test_same_title_becomes_a_second_copy(self):
        book = {'kind': 'book', 'name': 'Tolkien', 'author': 'Jan Broberg', 'shelf': self.one.pk}
        self.post('book_add', **book)
        response = self.post('book_add', **book | {'name': 'TOLKIEN', 'language': 'Finnish'})
        self.assertContains(response, 'already known')
        self.assertEqual((Title.objects.count(), Copy.objects.count()), (1, 2))

    def test_translation_is_another_title(self):
        book = {'kind': 'book', 'name': 'Tao', 'shelf': self.one.pk}
        self.post('book_add', language='English', **book)
        self.post('book_add', language='Finnish', **book)
        self.assertEqual(Title.objects.count(), 2)

    def test_edit_title(self):
        a, b = self.add('A', self.one), self.add('B', self.one)
        response = self.post('title_edit', b.title.pk, kind='book', name='a')
        self.assertContains(response, 'already has this title')
        self.post('title_edit', b.title.pk, kind='book', name='Bee', author='C')
        self.assertEqual([c.pk for c in services.search('bee c')], [b.pk])
        self.assertEqual(Title.objects.get(pk=a.title.pk).name, 'A')

    def test_move_and_edit_copy(self):
        a, b, x = self.add('A', self.one), self.add('B', self.one), self.add('X', self.two)
        # The form still holds the old position when only the shelf is changed.
        self.post('copy_edit', a.pk, shelf=self.two.pk, position=1, isbn='978-0-306-40615-7')
        self.assertEqual((self.names(self.one), self.names(self.two)), ('B', 'XA'))
        self.assertEqual(Copy.objects.get(pk=a.pk).isbn, '9780306406157')
        self.post('copy_edit', x.pk, shelf=self.two.pk, position=2)
        self.assertEqual(self.names(self.two), 'AX')
        response = self.post('copy_edit', b.pk, shelf=self.one.pk, isbn='123', year=20)
        self.assertContains(response, 'not a valid ISBN')
        self.assertContains(response, 'four digits')

    def test_remove_copy_page(self):
        copy = self.add('A', self.one)
        self.client.get(reverse('copy_remove', args=[copy.pk]))
        self.assertEqual(self.names(self.one), 'A')
        self.assertContains(self.post('copy_delete', copy.pk), 'Remove it from there first')
        self.post('copy_remove', copy.pk)
        # Pressing twice does not delete.
        response = self.post('copy_remove', copy.pk)
        self.assertContains(response, 'Removed by you')
        self.assertContains(response, 'Before: ')
        self.assertContains(self.client.get(reverse('search'), {'q': 'a'}), 'Holding shelf')
        self.assertContains(self.client.get(reverse('copy_delete', args=[copy.pk])), 'only copy')
        self.assertContains(self.post('copy_delete', copy.pk), 'was deleted')
        self.assertFalse(Title.objects.exists())

    def test_other_computers_are_refused(self):
        response = self.client.get('/', headers={'host': 'example.com'})
        self.assertEqual(response.status_code, 400)
