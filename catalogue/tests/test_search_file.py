import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from django.test import TestCase, override_settings
from django.urls import reverse

from .. import pictures, search_file, services
from ..models import Category, Picture
from .test_catalogue import CatalogueMixin
from .test_pictures import SQUARE


def run_searches(data, queries):
    """Search with search_rules.js, in the JavaScript that comes with a Mac."""
    script = (search_file.STATIC / 'search_rules.js').read_text(encoding='utf-8') + (
        f'const data = {json.dumps(data)}, queries = {json.dumps(queries)};\n'
        'const names = (found) => found.map(({ copy, reasons }) => [copy.name, copy.place, reasons]);\n'
        'JSON.stringify(queries.map((query) => {\n'
        '  const { best, inside } = findCopies(data, query);\n'
        '  return { best: names(best), inside: names(inside) };\n'
        '}));\n'
    )
    with tempfile.NamedTemporaryFile('w', suffix='.js', encoding='utf-8') as file:
        file.write(script)
        file.flush()
        command = ['osascript', '-l', 'JavaScript', file.name]
        return json.loads(subprocess.run(command, capture_output=True, check=True).stdout)


def real_search(query):
    """What the search of the program finds, in the same form."""
    found = {'best': [], 'inside': []}
    for copy in services.search(query):
        reasons = services.why_found(copy.title, query) if copy.inside else []
        found['inside' if copy.inside else 'best'].append([copy.title.name, copy.place, reasons])
    return found


class SearchFileTests(CatalogueMixin, TestCase):
    def setUp(self):
        super().setUp()
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(override_settings(PHOTO_DIR=Path(folder)))

    def mark(self):
        picture = Picture.objects.create(name='Living room', file_name='room.jpg')
        outline = {'corners': SQUARE, 'lines': [0.25, 0.5]}
        pictures.save_outlines(picture, {str(self.bookcase.pk): outline})
        return picture

    @unittest.skipUnless(shutil.which('osascript'), 'needs a Mac')
    def test_finds_the_same_as_the_program(self):
        sota = self.add('Talvisota', self.one, author='Väinö Linna')
        self.add('Sota ja rauha', self.two, author='Leo Tolstoi')
        self.add("China's Æsthetics: Straße", self.two, author='Łukasz Ørsted & Ann O’Neil')
        self.add('sota_1', kind='magazine')
        field = self.add('Quantum Field Theory', self.three, author='Ryder')
        for kind, code, name in [
            ('subject', '', 'hiukkasfysiikka'), ('genre', '', 'Sotakirjat'), ('class', '53', 'Fysiikka'),
        ]:  # fmt: skip
            field.title.categories.add(Category.objects.create(kind=kind, code=code, name=name))
        field.isbn = '9780306406157'
        field.save()
        services.place(type(sota)(title=sota.title), self.three)
        queries = [
            'sota', 'SOTA linna', 'visot', 'sfy', 'sfy ryder', 'kasfy eor', 'vaino', 'Väinö LINNA',
            'chinas', 'china’s', 'aesthetics', 'strasse', 'STRASSE', 'STRAßE', 'orsted', 'łukasz', 'oneil',
            '978-0-306-40615-7', '0306406152', '0 306 40615 2', '030640615', '53', '53 fysiikka',
            '', '  ', '%', '_', '.*', 'a_1', 'nothing here',
        ]  # fmt: skip
        found = run_searches(search_file.collect(), queries)
        for query, result in zip(queries, found, strict=True):
            with self.subTest(query):
                self.assertEqual(result, real_search(query))
        self.assertEqual(len(found[0]['best']), 3)

    def test_shelf_and_picture(self):
        self.add('Kirja', self.one)
        self.add('Lost')
        picture = self.mark()
        # The picture has no file, as after a restored backup.
        data = search_file.collect()
        self.assertEqual((data['pictures'], data['shelves'][self.one.pk]['where']), ({}, None))
        picture.folder.mkdir(parents=True)
        picture.preview.write_bytes(b'small')
        data = search_file.collect()
        self.assertEqual(data['pictures'], {picture.pk: {'name': 'Living room', 'jpeg': 'c21hbGw='}})
        self.assertEqual(data['shelves'][self.one.pk]['where']['picture'], picture.pk)
        self.assertEqual([copy['shelf'] for copy in data['copies']], [self.one.pk, None])

    def test_download(self):
        copy = self.add('</script><b>Kirja', self.one)
        copy.note = 'a private note'
        copy.save()
        self.assertContains(self.client.get(reverse('home')), reverse('search_file'))
        page = self.client.get(reverse('search_file'))
        self.assertRegex(page['Content-Disposition'], r'^attachment; filename="Books [\d-]{10}\.html"$')
        self.assertNotContains(page, '</script><b>')
        self.assertNotContains(page, 'a private note')
        self.assertContains(page, 'function findCopies')
        # Nothing is fetched from the program or the internet.
        self.assertNotRegex(page.text, r'(src|href)="')
