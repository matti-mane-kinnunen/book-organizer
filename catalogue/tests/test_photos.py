import json
import shutil
import struct
import tempfile
import zlib
from pathlib import Path
from types import SimpleNamespace
from unittest import mock, skipUnless

import anthropic
from anthropic.lib.credentials import WorkloadIdentityError
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from .. import claude, compare, images, jobs, photos, services
from ..models import Bookcase, Copy, Photo, ShelfReading, Title

Status = ShelfReading.Status


def item(title='', author='', kind='book', status='read', publisher='', note=''):
    return {
        'kind': kind, 'author': author, 'title': title,
        'publisher': publisher, 'status': status, 'note': note,
    }  # fmt: skip


def bookcase_png(boards=(100, 300, 500), width=400, height=600):
    """An artificial bookcase: wooden boards and sides, with books of many colours."""
    wood, wall = b'\xc8\x96\x5a', b'\x30\x30\x38'
    books = [b'\x20\x40\xa0', b'\xe0\xe0\xe0', b'\x20\x70\x40', b'\x60\x20\x80']
    rows = []
    for y in range(height):
        if any(b <= y < b + 14 for b in boards):
            row = wall * 20 + wood * (width - 40) + wall * 20
        elif boards[0] < y < boards[-1]:
            spines = b''.join(books[(x // 17) % 4] for x in range(width - 80))
            row = wall * 20 + wood * 20 + spines + wood * 20 + wall * 20
        else:
            row = wall * width
        rows.append(b'\x00' + row)

    def chunk(kind, data):
        body = kind + data
        return struct.pack('>I', len(data)) + body + struct.pack('>I', zlib.crc32(body))

    head = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    pixels = zlib.compress(b''.join(rows))
    return (
        b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', head) + chunk(b'IDAT', pixels) + chunk(b'IEND', b'')
    )


@skipUnless(shutil.which('swiftc'), 'needs a Mac with the developer tools')
class ImageTests(SimpleTestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def prepare(self, data):
        (self.folder / 'original').write_bytes(data)
        images.prepare(self.folder / 'original', self.folder / 'full.jpg', self.folder / 'p.jpg')
        return self.folder / 'full.jpg'

    def test_find_and_cut(self):
        full = self.prepare(bookcase_png())
        layout = images.find_shelves(full)
        self.assertEqual(len(layout['shelves']), 2)
        for shelf, (top, bottom) in zip(layout['shelves'], [(100, 300), (300, 500)], strict=True):
            self.assertAlmostEqual(shelf['top'], top / 600, delta=0.03)
            self.assertAlmostEqual(shelf['bottom'], bottom / 600, delta=0.05)
        # Every book is inside the sides.
        self.assertLess(layout['left'], 0.1)
        self.assertGreater(layout['right'], 0.9)
        whole, pieces = images.cut_shelf(full, self.folder / 'r', [0, 0.1, 1, 0.5])
        self.assertTrue(all(path.stat().st_size for path in [whole, *pieces]))

    def test_no_shelves(self):
        layout = images.find_shelves(self.prepare(bookcase_png(boards=(100,))))
        self.assertEqual(layout, {'left': 0, 'right': 1, 'shelves': []})

    def test_not_a_photo(self):
        with self.assertRaisesMessage(images.PhotoError, 'cannot be opened as a photo'):
            self.prepare(b'<svg></svg>')


class ClaudeTests(SimpleTestCase):
    def response(self, text='', stop_reason='end_turn'):
        return SimpleNamespace(
            stop_reason=stop_reason, model='m', content=[SimpleNamespace(type='text', text=text)],
            usage=SimpleNamespace(input_tokens=10, output_tokens=5),
        )  # fmt: skip

    def test_parse(self):
        answer = claude.parse(self.response(json.dumps({'books': [item('A')]})))
        self.assertEqual(answer, claude.Answer([item('A')], 'm', 10, 5))
        broken = [('', 'end_turn'), ('{"books"', 'end_turn'), ('{"books": []}', 'max_tokens'),
                  ('', 'refusal'), ('', 'schema_enforcement_failed')]  # fmt: skip
        for text, reason in broken:
            with self.subTest(text, reason=reason):
                with self.assertRaises(claude.ReadingError) as raised:
                    claude.parse(self.response(text, reason))
                # It is paid for all the same.
                self.assertEqual((raised.exception.input_tokens, raised.exception.output_tokens), (10, 5))

    def test_request_keeps_the_order_of_the_pieces(self):
        with tempfile.TemporaryDirectory() as folder:
            pieces = [Path(folder, name) for name in 'abc']
            for piece in pieces:
                piece.write_text(piece.name)
            content = claude.build_request(pieces)['messages'][0]['content']
        self.assertEqual([c['source']['data'] for c in content[:3]], ['YQ==', 'Yg==', 'Yw=='])
        self.assertEqual(content[3]['type'], 'text')

    def test_errors_become_readable(self):
        request = mock.Mock()
        for error, text in [
            (anthropic.APIConnectionError(request=request), 'No connection'),
            (anthropic.APITimeoutError(request=request), 'did not answer in 5 minutes'),
            (anthropic.RateLimitError('x', response=mock.Mock(status_code=429), body=None), 'too many'),
            (anthropic.OverloadedError('x', response=mock.Mock(status_code=529), body=None), 'busy'),
            (anthropic.AuthenticationError('x', response=mock.Mock(status_code=401), body=None),
             'ant auth login'),
            (WorkloadIdentityError('refresh failed', status_code=400), 'ant auth login'),
            (WorkloadIdentityError('no refresh token'), 'ant auth login'),
            (WorkloadIdentityError('refresh failed', status_code=503), 'did not answer'),
            (TypeError('"Could not resolve authentication method."'), 'ant auth login'),
            (TypeError('something else'), 'could not be sent'),
        ]:  # fmt: skip
            with self.subTest(text), mock.patch('anthropic.Anthropic') as client:
                client.return_value.beta.messages.create.side_effect = error
                with self.assertRaisesMessage(claude.ReadingError, text):
                    claude.read_shelf([])
                self.assertEqual(client.call_args.kwargs['max_retries'], 0)
                # Only a rejected sign-in, which costs nothing, is tried once more (D35).
                tries = 2 if isinstance(error, anthropic.AuthenticationError) else 1
                self.assertEqual(client.return_value.beta.messages.create.call_count, tries)


class PhotoTestCase(TestCase):
    """Without the Mac's photo tool, without background work and without Claude."""

    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(override_settings(PHOTO_DIR=Path(folder)))
        self.started = self.enterContext(mock.patch.object(jobs, 'start'))
        self.bookcase = Bookcase.objects.create(label='d-1')
        services.set_shelf_count(self.bookcase, 6)

    def shelf(self, number):
        return self.bookcase.shelves.get(number=number)

    def photo(self):
        return Photo.objects.create(bookcase=self.bookcase, file_name='x.heic')

    def layout(self, count):
        shelves = [{'top': n / 10, 'bottom': n / 10 + 0.1} for n in range(count)]
        return {'left': 0, 'right': 1, 'shelves': shelves}

    def start(self, first, count, replace=(), add=()):
        return photos.start_reading(self.photo(), self.layout(count), first, replace, add)

    def ready(self, number, *items):
        reading = self.start(number, 1, {number})[0]
        reading.status, reading.items = Status.READY, list(items)
        reading.save()
        return reading

    def rows(self, *rows):
        base = {'name': '', 'author': '', 'kind': 'book', 'publisher': '', 'note': ''}
        return [base | row for row in rows]

    def on_shelf(self, number):
        return [str(copy) for copy in self.shelf(number).copies.order_by('position')]


class StartTests(PhotoTestCase):
    def test_suggested_shelf_follows_the_last_one(self):
        self.assertEqual(photos.suggest_first_shelf(self.bookcase), 1)
        self.start(1, 3)
        self.assertEqual(photos.suggest_first_shelf(self.bookcase), 4)
        self.start(5, 2)
        self.assertEqual(photos.suggest_first_shelf(self.bookcase), 4)

    def test_shelves_are_numbered_from_the_top(self):
        layout = self.layout(2)
        layout['shelves'].reverse()
        readings = photos.start_reading(self.photo(), layout, 4)
        self.assertEqual([(r.shelf.number, r.box[1]) for r in readings], [(4, 0), (5, 0.1)])
        self.started.assert_called_once()

    def test_wrong_layouts_are_refused(self):
        photo = self.photo()
        wrong = [
            ({}, 1), (self.layout(0), 1), (self.layout(1) | {'left': 1}, 1), (self.layout(3), 5),
            (self.layout(1), 0), ({'left': 0, 'right': 1, 'shelves': [{'top': 0.5, 'bottom': 0.4}]}, 1),
        ]  # fmt: skip
        for layout, first in wrong:
            with self.subTest(layout, first=first), self.assertRaises(photos.LayoutError):
                photos.start_reading(photo, layout, first)
        self.started.assert_not_called()
        photos.start_reading(photo, self.layout(1), 1)
        with self.assertRaisesMessage(photos.LayoutError, 'already been sent'):
            photos.start_reading(photo, self.layout(1), 2)

    def test_a_frame_below_the_last_shelf_adds_a_shelf(self):
        for first, count, add in [(5, 3, ()), (5, 4, {7}), (8, 1, {8}), (30, 2, {7, 31})]:
            with self.subTest(first), self.assertRaisesMessage(photos.LayoutError, 'has 6 shelves'):
                self.start(first, count, add=add)
        self.assertEqual(self.bookcase.shelves.count(), 6)
        readings = self.start(5, 3, add={7})
        self.assertEqual([r.shelf.number for r in readings], [5, 6, 7])
        self.assertEqual(self.bookcase.shelves.count(), 7)

    def test_nothing_is_added_if_the_photo_is_not_sent(self):
        services.place(Copy(title=Title.objects.create(name='A')), self.shelf(6))
        with self.assertRaisesMessage(photos.LayoutError, 'Shelf 6 has 1 item already'):
            self.start(6, 2, add={7})
        self.assertEqual(self.bookcase.shelves.count(), 6)

    def test_nothing_is_replaced_without_asking(self):
        services.place(Copy(title=Title.objects.create(name='A')), self.shelf(2))
        with self.assertRaisesMessage(photos.LayoutError, 'Shelf 2 has 1 item already'):
            self.start(1, 3)
        old = self.start(1, 1)[0]
        with self.assertRaisesMessage(photos.LayoutError, 'not saved yet'):
            self.start(1, 1)
        self.start(1, 3, {1, 2})
        self.assertFalse(ShelfReading.objects.filter(pk=old.pk).exists())
        self.assertEqual(self.on_shelf(2), ['A'])


class WorkTests(PhotoTestCase):
    def test_read(self):
        reading = self.start(1, 1)[0]
        answer = claude.Answer([item('A')], 'm', 1_000_000, 100_000)
        with (
            mock.patch.object(images, 'cut_shelf', return_value=(None, [])),
            mock.patch.object(claude, 'read_shelf', return_value=answer) as ask,
        ):
            jobs.read(reading.pk)
            jobs.read(reading.pk)
        ask.assert_called_once()
        reading.refresh_from_db()
        self.assertEqual((reading.status, reading.items), (Status.READY, [item('A')]))
        self.assertAlmostEqual(reading.cost, 6)

    def test_failure_can_be_tried_again(self):
        reading = self.start(1, 1)[0]
        with mock.patch.object(images, 'cut_shelf', side_effect=images.PhotoError('Broken')):
            jobs.read(reading.pk)
        response = self.client.get(reverse('photo', args=[reading.photo_id]))
        self.assertContains(response, 'Broken')
        self.client.post(reverse('reading_retry', args=[reading.pk]))
        reading.refresh_from_db()
        self.assertEqual((reading.status, reading.error), (Status.WAITING, ''))
        self.assertEqual(self.started.call_count, 2)

    def test_every_try_is_counted_in_the_cost(self):
        reading = self.start(1, 1)[0]
        cut_off = claude.ReadingError('The list was too long and was cut off.', 1_000_000, 100_000)
        answer = claude.Answer([item('A')], 'm', 500_000, 0)
        with (
            mock.patch.object(images, 'cut_shelf', return_value=(None, [])),
            mock.patch.object(claude, 'read_shelf', side_effect=[cut_off, answer]),
        ):
            jobs.read(reading.pk)
            page = self.client.get(reverse('photo', args=[reading.photo_id]))
            self.assertContains(page, 'cut off')
            self.assertContains(page, 'cost $6.00')
            self.client.post(reverse('reading_retry', args=[reading.pk]))
            jobs.read(reading.pk)
        page = self.client.get(reverse('photo', args=[reading.photo_id]))
        self.assertContains(page, 'cost $8.00')

    def test_stopped_server_is_noticed(self):
        reading = self.start(1, 1)[0]
        page = reverse('photo', args=[reading.photo_id])
        self.assertContains(self.client.get(page), 'Interrupted')
        with mock.patch.object(jobs, '_active', {reading.pk}):
            self.assertNotContains(self.client.get(page), 'Interrupted')


class SaveTests(PhotoTestCase):
    def test_reasons_to_check(self):
        for reasons, row in [
            ([], item('A', 'B')),
            (['No author'], item('A')),
            ([], item('A', kind='magazine')),
            (['Claude was not sure', 'No author'], item('A', status='partial')),
            (['No title could be read'], item(status='unreadable')),
            (['No title could be read'], item(' ', 'B')),
        ]:
            with self.subTest(row):
                self.assertEqual(photos.reasons_to_check(row), reasons)

    def save(self, reading, rows):
        photos.save_reading(reading, compare.make_plan(reading.shelf, rows))

    def test_save(self):
        reading = self.ready(1)
        rows = self.rows({'name': 'B', 'publisher': 'Like'}, {'name': 'A'}, {}, {}, {'name': 'a'})
        self.save(reading, rows)
        self.assertEqual(self.on_shelf(1), ['B', 'A', 'Unknown book', 'Unknown book', 'A'])
        self.assertEqual(Title.objects.count(), 4)
        self.assertEqual(Copy.objects.get(title__name='B').publisher, 'Like')
        with self.assertRaises(photos.LayoutError):
            self.save(reading, rows)
        self.assertEqual(Copy.objects.count(), 5)

    def test_replacing_keeps_details_and_deletes_nothing(self):
        self.save(self.ready(1), self.rows({'name': 'A'}, {'name': 'B'}, {}))
        Copy.objects.filter(title__name='B').update(isbn='9780306406157')
        self.save(self.ready(1), self.rows({}, {'name': 'C'}, {'name': 'B'}))
        self.assertEqual(self.on_shelf(1), ['Unknown book', 'C', 'B'])
        self.assertEqual(Copy.objects.get(title__name='B').isbn, '9780306406157')
        self.assertEqual(Copy.objects.get(title__name='A').away, 'not_seen')
        self.assertEqual(Copy.objects.count(), 4)


class PhotoPageTests(PhotoTestCase):
    def upload(self, **kwargs):
        file = SimpleUploadedFile('../shelf.heic', b'photo')
        with mock.patch.multiple(images, **kwargs):
            data = {'bookcase': self.bookcase.pk, 'photo': file}
            return self.client.post(reverse('photo_add'), data, follow=True)

    def test_add_check_and_send(self):
        response = self.upload(
            prepare=mock.DEFAULT, find_shelves=mock.Mock(return_value=self.layout(2))
        )
        photo = Photo.objects.get()
        self.assertContains(response, 'Check the shelves')
        self.assertEqual((photo.folder / 'original').read_bytes(), b'photo')
        page = reverse('photo', args=[photo.pk])
        self.assertContains(self.client.post(page, {'layout': 'x', 'first': 1}), 'Mark them again')
        layout = json.dumps(self.layout(2))
        self.assertContains(self.client.post(page, {'layout': layout, 'first': 6}), 'has 6 shelves')
        self.assertContains(
            self.client.post(page, {'layout': layout, 'first': 6, 'add': 'x'}), 'Mark them again'
        )
        response = self.client.post(page, {'layout': layout, 'first': 6, 'add': 7}, follow=True)
        self.assertContains(response, 'd-1, shelf 7')

    def test_broken_photo_leaves_nothing_behind(self):
        response = self.upload(prepare=mock.Mock(side_effect=images.PhotoError('Not a photo')))
        self.assertContains(response, 'Not a photo')
        self.assertFalse(Photo.objects.exists())
        self.assertEqual(list(Path(settings.PHOTO_DIR).iterdir()), [])

    def test_photos_left_from_before_a_restored_backup(self):
        """The folders of later photos are kept, and their numbers are not used again (D33)."""
        last = self.photo().pk
        for number in (last + 1, last + 3):
            folder = Path(settings.PHOTO_DIR) / str(number)
            folder.mkdir()
            (folder / 'original').write_bytes(b'later')
        for number in (last + 4, last + 5):
            response = self.upload(
                prepare=mock.DEFAULT, find_shelves=mock.Mock(return_value=self.layout(2))
            )
            self.assertContains(response, 'Check the shelves')
            photo = Photo.objects.get(pk=number)
            self.assertEqual((photo.folder / 'original').read_bytes(), b'photo')
        self.assertEqual(Photo.objects.count(), 3)
        self.assertEqual((folder / 'original').read_bytes(), b'later')

    def test_remove_photo(self):
        reading = self.ready(1, item('A'))
        folder = reading.photo.folder
        folder.mkdir()
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse('photo_delete', args=[reading.photo_id]))
        self.assertFalse(folder.exists() or Photo.objects.exists())
        reading = self.ready(1, item('A'))
        photos.save_reading(reading, compare.make_plan(reading.shelf, self.rows({'name': 'A'})))
        self.client.post(reverse('photo_delete', args=[reading.photo_id]))
        self.assertTrue(Photo.objects.exists())

    def test_removing_a_bookcase_removes_its_photos(self):
        page = reverse('bookcase_delete', args=[self.bookcase.pk])
        self.assertNotContains(self.client.get(page), 'photo')
        other = Photo.objects.create(bookcase=Bookcase.objects.create(label='d-2'), file_name='y.heic')
        folders = [self.photo().folder, self.photo().folder]
        for folder in [*folders, other.folder]:
            folder.mkdir()
        response = self.client.get(page)
        self.assertContains(response, 'Remove d-1, its shelves and its 2 photos?')
        self.assertContains(response, 'A backup does not bring them back')
        copy = Copy.objects.create(title=Title.objects.create(name='A'), shelf=self.shelf(1), position=1)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertContains(self.client.post(page, follow=True), 'Move them first')
        self.assertTrue(all(folder.exists() for folder in folders))
        self.assertEqual(Photo.objects.count(), 3)
        services.delete_copy(copy)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(page, follow=True)
        self.assertContains(response, 'd-1 was removed with its 2 photos')
        self.assertFalse(any(folder.exists() for folder in folders))
        self.assertTrue(other.folder.exists())
        self.assertEqual(Photo.objects.get(), other)

    def test_correct_and_save_a_list(self):
        reading = self.ready(
            2, item('A', 'X'), item('Wrong', 'Y'), item('B'), item(status='unreadable', note='<Green>')
        )
        page = reverse('reading', args=[reading.pk])
        response = self.client.get(page)
        self.assertContains(response, '2 to check')
        self.assertContains(response, '&lt;Green&gt;')
        data = {'form-TOTAL_FORMS': 5, 'form-INITIAL_FORMS': 4}
        # The second one is removed, and a new one is added before the third.
        for number, (name, order) in enumerate([('A', 1), ('Wrong', 2), ('B', 4), ('', 5), ('New', 3)]):
            data |= {f'form-{number}-name': name, f'form-{number}-ORDER': order,
                     f'form-{number}-kind': 'book'}  # fmt: skip
        data['form-1-DELETE'] = 'on'
        response = self.client.post(page, data, follow=True)
        self.assertContains(response, '4 items saved on d-1, shelf 2')
        self.assertEqual(self.on_shelf(2), ['A', 'New', 'B', 'Unknown book'])
        reading.refresh_from_db()
        self.assertEqual(reading.items[1]['title'], 'Wrong')
        self.assertRedirects(self.client.get(page), reverse('shelf', args=[self.shelf(2).pk]))

    def test_images(self):
        reading = self.ready(1)
        page = reverse('reading_image', args=[reading.pk])
        self.assertEqual(self.client.get(page).status_code, 404)
        reading.folder.mkdir(parents=True)
        reading.image.write_bytes(b'jpeg')
        self.assertEqual(b''.join(self.client.get(page).streaming_content), b'jpeg')
