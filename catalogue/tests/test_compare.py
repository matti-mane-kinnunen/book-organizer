from html.parser import HTMLParser

from django.urls import reverse

from .. import compare, services
from ..models import Copy, Title
from .test_photos import PhotoTestCase, item


class FormParser(HTMLParser):
    """The fields that a browser would send from the page."""

    def __init__(self):
        super().__init__()
        self.fields, self.select, self.template = [], None, False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'template':
            self.template = True
        if self.template:
            return
        name, kind = attrs.get('name'), attrs.get('type')
        if tag == 'select':
            self.select, self.fields = name, [*self.fields, (name, None)]
        elif tag == 'option' and ('selected' in attrs or self.fields[-1] == (self.select, None)):
            self.fields[-1] = (self.select, attrs['value'])
        elif tag == 'input' and name and (kind not in ('radio', 'checkbox') or 'checked' in attrs):
            self.fields.append((name, attrs.get('value', '')))

    def handle_endtag(self, tag):
        if tag == 'template':
            self.template = False


def split(book):
    author, colon, name = book.partition(': ')
    return (author, name) if colon else ('', book)


class CompareTestCase(PhotoTestCase):
    def add(self, number, *books):
        """Books as 'Author: Title' or 'Title' on a shelf. None is the holding shelf."""
        copies = []
        for book in books:
            author, name = split(book)
            title, _ = Title.objects.get_or_create(name=name, author=author)
            copies.append(Copy(title=title))
            services.place(copies[-1], self.shelf(number or 6))
            if not number:
                services.place(copies[-1], None)
        return copies

    def plan(self, number, *books):
        rows = []
        for book in books:
            author, name = split(book)
            rows.append({'name': name, 'author': author, 'kind': 'book'})
        return compare.make_plan(self.shelf(number), rows)

    def kinds(self, plan):
        return [line.kind for line in plan.lines]


class PlanTests(CompareTestCase):
    def test_still_here_moved_and_new(self):
        self.add(1, 'X: Alpha', 'Y: Beta', 'Z: Gamma')
        self.add(2, 'V: Delta')
        self.add(None, 'W: Epsilon')
        plan = self.plan(1, 'Z: GAMMA', 'V: Delta', 'W: Epsilon', 'U: Zeta', 'X: Alpha')
        self.assertEqual(self.kinds(plan), ['here', 'moved', 'moved', 'new', 'here'])
        self.assertEqual([str(copy) for copy in plan.not_seen], ['Y: Beta'])

    def test_titles_written_differently_on_the_same_shelf(self):
        books = [
            'Lindeblad: Saatan olla väärässä', 'Declan Hill: The Fix', 'Eero Pasanen: Kononen ja naulamurhat',
            'Sperling: The Complete Book of Indian Cooking',
        ]  # fmt: skip
        self.add(1, *books)
        plan = self.plan(1, 'Indian Cooking', 'KONONEN JA', 'EERO PASANEN: KONONEN JA', 'SAATAN OLLA VÄÄRÄSSÄ', 'FIX')
        self.assertEqual(self.kinds(plan), ['here', 'new', 'here', 'here', 'here'])
        self.assertEqual([line.sure for line in plan.lines], [False, True, False, True, True])

    def test_only_a_certain_book_is_moved_without_asking(self):
        self.add(2, 'Aso: Tour de France: Official', 'Keskitalo: Tour de France', 'Brodsky: G')
        plan = self.plan(1, 'Tour de France', 'KESKITALO: TOUR DE FRANCE', 'Berger: G')
        self.assertEqual(self.kinds(plan), ['ask', 'moved', 'new'])
        self.assertEqual([copy.title.author for copy in plan.lines[0].candidates], ['Aso'])

    def test_two_copies(self):
        self.add(1, 'X: Alpha')
        self.add(2, 'X: Alpha')
        self.add(None, 'X: Alpha')
        plan = self.plan(1, *['X: Alpha'] * 4)
        self.assertEqual(self.kinds(plan), ['here', 'moved', 'moved', 'new'])
        # The one on the holding shelf is used before one on another shelf.
        self.assertIsNone(plan.lines[1].copy.shelf)
        self.assertEqual(plan.lines[3].title.name, 'Alpha')


class ReadingPageTests(CompareTestCase):
    def open(self, number, *items):
        self.reading = self.ready(number, *items)
        self.page = reverse('reading', args=[self.reading.pk])
        return self.client.get(self.page)

    def send(self, response, change=None, add=()):
        """Send the page as a browser would, after changing or adding some fields."""
        parser = FormParser()
        parser.feed(response.content.decode())
        data = {}
        for name, value in parser.fields:
            data.setdefault(name, []).append(value)
        for name, value in (change or {}).items():
            data[name] = [value]
        for name, value in add:
            data.setdefault(name, []).append(value)
        return self.client.post(self.page, data, follow=True)

    def test_moved_and_not_seen(self):
        self.add(1, 'X: Alpha', 'Y: Beta')
        self.add(2, 'Z: Gamma', 'W: Omega')
        response = self.open(1, item('Gamma', 'Z'), item('Alpha', 'X'), item('Zeta', 'V'))
        self.assertContains(response, '1 still here, 1 moved here, 1 new, 1 not seen')
        self.assertContains(response, 'Moved from d-1, shelf 2')
        response = self.send(response)
        self.assertContains(response, '3 items saved on d-1, shelf 1. 1 moved here. 1 went to the holding shelf.')
        self.assertEqual(self.on_shelf(1), ['Z: Gamma', 'X: Alpha', 'V: Zeta'])
        self.assertEqual(self.on_shelf(2), ['W: Omega'])
        self.assertEqual(Copy.objects.count(), 5)
        self.assertEqual(Copy.objects.get(title__name='Beta').away, 'not_seen')
        gamma = Copy.objects.get(title__name='Gamma')
        self.assertEqual([str(move) for move in gamma.previous_places], ['d-1, shelf 2'])

    def test_second_copy(self):
        gamma = self.add(2, 'Z: Gamma')[0]
        response = self.open(1, item('Gamma', 'Z'))
        self.send(response, {'form-0-match': f'title-{gamma.title_id}'})
        self.assertEqual((self.on_shelf(1), self.on_shelf(2)), (['Z: Gamma'], ['Z: Gamma']))
        self.assertEqual(Title.objects.count(), 1)

    def test_still_here_keeps_its_place(self):
        copies = self.add(1, 'A: Alpha', 'B: Beta', 'C: Gamma', 'D: Delta', 'E: Epsilon')
        response = self.open(1, item('Beta', 'B'), item('Epsilon', 'E'))
        self.assertContains(response, 'Not seen: 3')
        self.send(response, add=[('still', copies[n].pk) for n in (0, 2, 3)])
        self.assertEqual(
            self.on_shelf(1), ['A: Alpha', 'B: Beta', 'C: Gamma', 'D: Delta', 'E: Epsilon']
        )
        self.assertFalse(Copy.objects.filter(shelf=None).exists())

    def test_unreadable_book_can_be_chosen(self):
        beta = self.add(1, 'A: Alpha', 'C: Gamma', 'B: Beta')[2]
        response = self.open(1, item(author='B', status='unreadable', note='Blue'), item('Alpha', 'A'))
        # The one by the same author comes first.
        candidates = response.context['forms'].forms[0].line.candidates
        self.assertEqual([copy.title.name for copy in candidates], ['Beta', 'Gamma'])
        self.assertContains(response, 'Which book is this?')
        self.send(response, {'form-0-match': f'copy-{beta.pk}'})
        self.assertEqual(self.on_shelf(1), ['B: Beta', 'A: Alpha'])
        self.assertEqual(Copy.objects.count(), 3)
        self.assertFalse(Copy.objects.exclude(note='').exists())

    def test_uncertain_book_must_be_chosen(self):
        fix = self.add(2, 'Declan Hill: The Fix')[0]
        response = self.open(1, item('FIX'), item('Alpha', 'A'))
        self.assertContains(response, '1 to choose')
        response = self.send(response)
        self.assertContains(response, 'Choose which book “FIX” is.')
        self.assertEqual(self.on_shelf(1), [])
        self.send(response, {'form-0-match': f'copy-{fix.pk}'})
        self.assertEqual(self.on_shelf(1), ['Declan Hill: The Fix', 'A: Alpha'])

    def test_another_book_is_not_suggested_again(self):
        self.add(1, 'Declan Hill: The Fix')
        response = self.open(1, item('FIX'))
        self.assertNotContains(response, 'data-unsaved')
        response = self.send(response, {'form-0-match': 'new', 'form-0-author': 'Someone'})
        # The Fix has now not been seen, so the page is shown again.
        self.assertContains(response, 'Your corrections changed the comparison')
        # Leaving it now would lose the corrections, so the page warns about it.
        self.assertContains(response, 'data-unsaved')
        self.assertContains(response, 'Not seen: 1')
        self.send(response)
        self.assertEqual(self.on_shelf(1), ['Someone: FIX'])
        self.assertEqual(Copy.objects.count(), 2)

    def test_corrected_title_is_compared_again(self):
        self.add(2, 'X: Alpha')
        response = self.open(1, item('Qqq', status='partial'))
        response = self.send(response, {'form-0-name': 'Alpha', 'form-0-author': 'X'})
        self.assertContains(response, 'Moved from d-1, shelf 2')
        self.assertEqual(self.on_shelf(2), ['X: Alpha'])
        self.send(response)
        self.assertEqual((self.on_shelf(1), self.on_shelf(2)), (['X: Alpha'], []))

    def test_removed_line_is_shown_as_not_seen(self):
        self.add(1, 'X: Alpha', 'Y: Beta')
        response = self.open(1, item('Alpha', 'X'), item('Beta', 'Y'))
        response = self.send(response, {'form-0-DELETE': 'on'})
        self.assertContains(response, 'Not seen: 1')
        self.assertEqual(self.on_shelf(1), ['X: Alpha', 'Y: Beta'])
        self.send(response)
        self.assertEqual(self.on_shelf(1), ['Y: Beta'])

    def test_same_book_twice_and_too_long_text(self):
        alpha = self.add(1, 'X: Alpha')[0]
        response = self.open(1, item('Alpha', 'X'), item('Beta', 'Y'))
        again = self.send(response, {'form-1-match': f'copy-{alpha.pk}'})
        self.assertContains(again, 'was given a book that is taken')
        again = self.send(response, {'form-1-name': 'x' * 600})
        self.assertContains(again, 'Shorten the longest texts')
        self.assertContains(again, 'x' * 600)
        self.assertEqual(self.on_shelf(1), ['X: Alpha'])

    def test_books_of_two_shelves_that_changed_places(self):
        self.add(1, 'X: Alpha')
        self.add(2, 'Y: Beta')
        first = self.ready(1, item('Beta', 'Y'))
        second = self.ready(2, item('Alpha', 'X'))
        for reading in (first, second):
            self.page = reverse('reading', args=[reading.pk])
            response = self.client.get(self.page)
            if reading == first:
                self.assertContains(response, 'Also read on d-1, shelf 2, not saved yet')
            self.send(response)
        self.assertEqual((self.on_shelf(1), self.on_shelf(2)), (['Y: Beta'], ['X: Alpha']))
        self.assertEqual(Copy.objects.count(), 2)
