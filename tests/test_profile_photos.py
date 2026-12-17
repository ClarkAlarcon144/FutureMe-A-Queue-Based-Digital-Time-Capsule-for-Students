import json
import os
import re
import tempfile
import unittest
from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from app import create_app
from app.database import get_db

PNG = b'\x89PNG\r\n\x1a\n' + b'0' * 64


class ProfilePhotosTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({
            'TESTING': True,
            'DATABASE': os.path.join(self.temp_dir.name, 'test.sqlite3'),
            'UPLOAD_FOLDER': os.path.join(self.temp_dir.name, 'profile_uploads'),
        })
        self.client = self.app.test_client()
        self.client.post('/signup', data={
            'name': 'Tester',
            'email': 'tester@example.com',
            'password': 'password123',
            'confirm_password': 'password123',
        })
        self.letter_uploads = Path(self.app.root_path) / 'static' / 'uploads'
        self.letter_uploads.mkdir(parents=True, exist_ok=True)
        self.files_before = set(os.listdir(self.letter_uploads))
        self.addCleanup(self.remove_new_files)
        self.addCleanup(self.temp_dir.cleanup)

    def remove_new_files(self):
        for name in set(os.listdir(self.letter_uploads)) - self.files_before:
            (self.letter_uploads / name).unlink()

    def make_photo(self, extension='png'):
        name = f'{uuid4().hex}.{extension}'
        (self.letter_uploads / name).write_bytes(PNG)
        return name

    def add_letter(self, title, image, created_at='2026-01-01T09:00:00'):
        with self.app.app_context():
            db = get_db()
            db.execute(
                'INSERT INTO letters (title, receive_date, content, created_at, image) '
                'VALUES (?, ?, ?, ?, ?)',
                (title, '2030-01-01T09:00', 'Dear me', created_at, image),
            )
            db.commit()
            return db.execute('SELECT MAX(id) FROM letters').fetchone()[0]

    def photos_page(self):
        return self.client.get('/profile?tab=photos')

    def test_photos_tab_is_empty_without_letter_pictures(self):
        self.add_letter('No pictures', None)

        page = self.photos_page()

        self.assertEqual(page.status_code, 200)
        self.assertIn(b'No photos yet', page.data)
        self.assertNotIn(b'profile-photos', page.data)

    def test_pictures_from_letters_are_listed(self):
        first, second, third = self.make_photo(), self.make_photo('jpg'), self.make_photo('webp')
        self.add_letter('Graduation', json.dumps([first, second]))
        self.add_letter('Birthday', json.dumps([third]))

        page = self.photos_page()

        for name in (first, second, third):
            self.assertIn(f'/static/uploads/{name}'.encode(), page.data)
        self.assertEqual(page.data.count(b'<img src="/static/uploads/'), 3)
        self.assertIn(b'3 pictures from your letters', page.data)
        self.assertNotIn(b'No photos yet', page.data)

    def test_single_picture_uses_singular_wording(self):
        self.add_letter('One', json.dumps([self.make_photo()]))

        self.assertIn(b'1 picture from your letters', self.photos_page().data)

    def test_newest_letter_comes_first(self):
        older, newer = self.make_photo(), self.make_photo()
        self.add_letter('Older', json.dumps([older]), '2026-01-01T09:00:00')
        self.add_letter('Newer', json.dumps([newer]), '2026-02-01T09:00:00')

        page = self.photos_page().data.decode()

        self.assertLess(page.index(newer), page.index(older))

    def test_pictures_appear_right_after_writing_a_letter(self):
        unlock = (datetime.now() + timedelta(days=2)).strftime('%Y-%m-%dT%H:%M')

        response = self.client.post('/write-letter', data={
            'letter-title': 'With pictures',
            'date': unlock,
            'letter-content': 'Dear future me',
            'image-content': [
                (BytesIO(PNG), 'one.png'),
                (BytesIO(PNG), 'two.png'),
            ],
        }, content_type='multipart/form-data')

        self.assertEqual(response.status_code, 302)
        page = self.photos_page()
        self.assertEqual(page.data.count(b'<img src="/static/uploads/'), 2)
        self.assertIn(b'2 pictures from your letters', page.data)

    def test_pictures_open_in_the_lightbox(self):
        self.add_letter('Lightbox', json.dumps([self.make_photo(), self.make_photo()]))

        page = self.photos_page()

        self.assertEqual(page.data.count(b'onclick="openImage(this.src)"'), 2)
        self.assertIn(b'id="image-lightbox"', page.data)

    def test_photo_tiles_are_squares_showing_the_whole_picture(self):
        css_path = Path(self.app.root_path) / 'static' / 'css' / 'profile.css'
        css = css_path.read_text(encoding='utf-8')

        tile = re.search(r'\.profile-photos li\s*\{([^}]*)\}', css)
        picture = re.search(r'\.profile-photos img\s*\{([^}]*)\}', css)

        self.assertIsNotNone(tile)
        self.assertIn('aspect-ratio: 1;', tile.group(1))
        self.assertIsNotNone(picture)
        self.assertIn('object-fit: contain;', picture.group(1))

    def test_missing_files_are_skipped(self):
        real = self.make_photo()
        self.add_letter('Mixed', json.dumps([real, f'{uuid4().hex}.png']))

        page = self.photos_page()

        self.assertEqual(page.data.count(b'<img src="/static/uploads/'), 1)

    def test_unsafe_filenames_are_ignored(self):
        self.add_letter('Unsafe', json.dumps(['../secret.png', 'a/b.png', 'notes.txt', 42, None]))

        page = self.photos_page()

        self.assertIn(b'No photos yet', page.data)

    def test_old_letters_with_a_single_plain_filename_still_work(self):
        name = self.make_photo()
        self.add_letter('Legacy', name)

        self.assertIn(f'/static/uploads/{name}'.encode(), self.photos_page().data)

    def test_deleting_a_letter_removes_its_pictures(self):
        keep, drop = self.make_photo(), self.make_photo()
        self.add_letter('Keep', json.dumps([keep]))
        doomed = self.add_letter('Drop', json.dumps([drop]))

        self.client.post(f'/my-letters/{doomed}/delete')
        page = self.photos_page()

        self.assertIn(keep.encode(), page.data)
        self.assertNotIn(drop.encode(), page.data)

    def test_letter_titles_are_escaped(self):
        self.add_letter('<script>alert(1)</script>', json.dumps([self.make_photo()]))

        page = self.photos_page()

        self.assertNotIn(b'<script>alert(1)</script>', page.data)
        self.assertIn(b'&lt;script&gt;', page.data)

    def test_about_tab_does_not_list_pictures(self):
        self.add_letter('Hidden here', json.dumps([self.make_photo()]))

        page = self.client.get('/profile')

        self.assertNotIn(b'profile-photos', page.data)
        self.assertIn(b'Personal Information', page.data)


if __name__ == '__main__':
    unittest.main()
