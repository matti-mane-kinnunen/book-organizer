import json
import tempfile
from pathlib import Path
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .. import images, pictures, services
from ..models import Bookcase, Outline, Picture
from .test_catalogue import CatalogueMixin

SQUARE = [[0.2, 0.2], [0.6, 0.2], [0.6, 0.8], [0.2, 0.8]]


class PictureTests(CatalogueMixin, TestCase):
    def setUp(self):
        super().setUp()
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(override_settings(PHOTO_DIR=Path(folder)))
        self.picture = Picture.objects.create(name='Living room', file_name='room.jpg')

    def mark(self, corners=SQUARE, lines=(0.25, 0.5), picture=None, bookcase=None):
        bookcase = bookcase or self.bookcase
        marked = {str(bookcase.pk): {'corners': corners, 'lines': list(lines)}}
        pictures.save_outlines(picture or self.picture, marked)

    def post(self, marked):
        text = marked if isinstance(marked, str) else json.dumps(marked)
        return self.client.post(self.picture.get_absolute_url(), {'outlines': text})

    def where(self, copy):
        copy.refresh_from_db()
        return pictures.add_places([copy])[0].where

    def test_add_and_remove_a_picture(self):
        def prepare(original, full, preview):
            full.write_bytes(b'full')
            preview.write_bytes(b'small')

        upload = SimpleUploadedFile('hall.heic', b'photo')
        with mock.patch.object(images, 'prepare', prepare):
            page = self.client.post(reverse('picture_add'), {'name': 'Hall', 'photo': upload})
        picture = Picture.objects.get(name='Hall')
        self.assertRedirects(page, picture.get_absolute_url())
        image = self.client.get(reverse('picture_image', args=[picture.pk]))
        self.assertEqual(b''.join(image.streaming_content), b'small')
        self.assertTrue(picture.folder.exists())
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse('picture_delete', args=[picture.pk]))
        self.assertFalse(Picture.objects.filter(name='Hall').exists())
        self.assertFalse(picture.folder.exists())

    def test_a_picture_left_from_before_a_restored_backup(self):
        left = self.picture.folder.parent / str(self.picture.pk + 1)
        left.mkdir(parents=True)
        with mock.patch.object(images, 'prepare'):
            picture = pictures.add_picture('Hall', SimpleUploadedFile('hall.heic', b'photo'))
        self.assertEqual(picture.pk, self.picture.pk + 2)
        self.assertEqual((picture.folder / 'original').read_bytes(), b'photo')
        self.assertEqual(list(left.iterdir()), [])
        self.assertEqual(Picture.objects.count(), 2)

    def test_a_file_that_is_not_a_photo(self):
        upload = SimpleUploadedFile('notes.txt', b'text')
        with mock.patch.object(images, 'prepare', side_effect=images.PhotoError('Not a photo.')):
            page = self.client.post(reverse('picture_add'), {'name': 'Hall', 'photo': upload})
        self.assertContains(page, 'Not a photo.')
        self.assertEqual(Picture.objects.count(), 1)
        self.assertFalse(list(Path(self.picture.folder).parent.glob('*')))

    def test_save_and_replace_outlines(self):
        other = Bookcase.objects.create(label='a-1')
        services.set_shelf_count(other, 1)
        both = {
            str(self.bookcase.pk): {'corners': SQUARE, 'lines': [0.3, 0.6]},
            str(other.pk): {'corners': SQUARE, 'lines': []},
        }
        self.assertRedirects(self.post(both), self.picture.get_absolute_url())
        self.assertEqual(self.picture.outlines.count(), 2)
        self.assertContains(self.client.get(reverse('home')), '2 bookcases marked')
        del both[str(other.pk)]
        both['99999'] = {'corners': SQUARE, 'lines': []}  # Removed while the page was open.
        self.post(both)
        self.assertEqual([o.bookcase for o in self.picture.outlines.all()], [self.bookcase])

    def test_wrong_outlines_change_nothing(self):
        self.mark()
        pk = str(self.bookcase.pk)
        crossed = [SQUARE[1], SQUARE[0], SQUARE[2], SQUARE[3]]
        outside = [[-0.1, 0.2], *SQUARE[1:]]
        for wrong in (
            '', 'nonsense', '[]', {pk: None}, {pk: {'corners': SQUARE}},
            {pk: {'corners': SQUARE[:3], 'lines': [0.3, 0.6]}},
            {pk: {'corners': crossed, 'lines': [0.3, 0.6]}},
            {pk: {'corners': outside, 'lines': [0.3, 0.6]}},
            {pk: {'corners': [[float('nan'), 0.2], *SQUARE[1:]], 'lines': [0.3, 0.6]}},
            {pk: {'corners': SQUARE, 'lines': [0.3]}},
            {pk: {'corners': SQUARE, 'lines': [0.6, 0.3]}},
            {pk: {'corners': SQUARE, 'lines': [0.3, 1]}},
        ):  # fmt: skip
            with self.subTest(wrong):
                self.assertContains(self.post(wrong), 'message error')
                self.assertEqual(Outline.objects.get().lines, [0.25, 0.5])

    def test_place_of_a_shelf(self):
        top, last = self.add('A', self.one), self.add('B', self.three)
        self.assertIsNone(self.where(top))
        self.mark()
        self.assertEqual(
            self.where(top)['points'], '0.2000,0.2000 0.6000,0.2000 0.6000,0.3500 0.2000,0.3500'
        )
        self.assertEqual(
            self.where(last)['points'], '0.2000,0.5000 0.6000,0.5000 0.6000,0.8000 0.2000,0.8000'
        )

    def test_slanting_bookcase(self):
        copy = self.add('A', self.two)
        self.mark([[0.2, 0.2], [0.6, 0.4], [0.6, 0.6], [0.2, 0.8]], [0.5, 0.75])
        self.assertEqual(
            self.where(copy)['points'], '0.2000,0.5000 0.6000,0.5000 0.6000,0.5500 0.2000,0.6500'
        )

    def test_narrow_bookcase_that_leans(self):
        # The bottom left corner is further right than the top right one.
        self.mark([[0.1, 0.1], [0.2, 0.1], [0.4, 0.9], [0.3, 0.9]])
        self.assertEqual(self.picture.outlines.count(), 1)

    def test_changed_number_of_shelves_shows_the_whole_bookcase(self):
        copy = self.add('A', self.one)
        self.mark()
        self.assertTrue(self.where(copy)['exact'])
        services.set_shelf_count(self.bookcase, 4)
        where = self.where(copy)
        self.assertFalse(where['exact'])
        self.assertIn('0.6000,0.8000', where['points'])
        page = self.client.get(reverse('copy_where', args=[copy.pk]))
        self.assertContains(page, 'Mark its shelves again')

    def test_the_picture_where_the_bookcase_is_largest(self):
        copy = self.add('A', self.one)
        corridor = Picture.objects.create(name='Corridor', file_name='c.jpg')
        small = [[0.1, 0.1], [0.2, 0.1], [0.2, 0.2], [0.1, 0.2]]
        self.mark()
        self.mark(small, picture=corridor)
        self.assertEqual(self.where(copy)['picture'], self.picture)
        self.mark(small)
        self.mark(picture=corridor)
        self.assertEqual(self.where(copy)['picture'], corridor)

    def test_pages(self):
        copy, away = self.add('Kirja', self.one), self.add('Kirjasto')
        where = reverse('copy_where', args=[copy.pk])
        pages = [f'{reverse("search")}?q=kirja', copy.title.get_absolute_url()]
        for page in pages:
            self.assertNotContains(self.client.get(page), where)
        self.assertRedirects(self.client.get(where), copy.title.get_absolute_url())
        self.mark()
        for page in pages:
            self.assertContains(self.client.get(page), where, count=1)
        self.assertContains(self.client.get(where), 'b-1, shelf 1')
        lost = reverse('copy_where', args=[away.pk])
        self.assertRedirects(self.client.get(lost), away.title.get_absolute_url())

    def test_search_asks_for_the_outlines_once(self):
        for number in range(5):
            self.add(f'Kirja {number}', self.one)
        self.mark()
        copies = list(services.search('kirja'))
        # The outlines, and the shelves of their bookcases.
        with self.assertNumQueries(2):
            pictures.add_places(copies)
        self.assertTrue(all(copy.where for copy in copies))
