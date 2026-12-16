import io
import os
import re
import sqlite3
import tempfile
import unittest
from datetime import date, timedelta

from app import create_app

PNG = b'\x89PNG\r\n\x1a\n' + b'0' * 64
JPEG = b'\xff\xd8\xff\xe0' + b'0' * 64


class ProfileTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = os.path.join(self.temp_dir.name, 'test.sqlite3')
        self.upload_dir = os.path.join(self.temp_dir.name, 'uploads')
        self.app = self.make_app()
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def make_app(self):
        return create_app({
            'TESTING': True,
            'DATABASE': self.database_path,
            'UPLOAD_FOLDER': self.upload_dir,
        })

    def edit_profile(self, **overrides):
        data = {
            'display-name': 'Ana Cruz',
            'username': 'anacruz',
            'bio': 'love is like a love letter',
            'address': 'Mandaluyong City',
            'birthday': '2004-03-05',
            'civil-status': 'Single',
            'pronouns': 'she/her',
        }
        data.update(overrides)
        return self.client.post('/profile/edit', data=data)

    def upload(self, route, field, content, filename='photo.png'):
        return self.client.post(
            route,
            data={field: (io.BytesIO(content), filename)},
            content_type='multipart/form-data',
        )

    def uploaded_files(self):
        return os.listdir(self.upload_dir)

    # ----- viewing -----

    def test_profile_page_has_a_default_profile(self):
        response = self.client.get('/profile')

        self.assertEqual(response.status_code, 200)
        for text in (b'Student', b'Add Cover Photo', b'Edit avatar',
                     b'Edit Profile', b'Personal Information', b'Civil Status:'):
            self.assertIn(text, response.data)
        self.assertIn(b'>S<', response.data)  # initials stand in for an avatar

    def test_photos_tab_shows_an_empty_state(self):
        page = self.client.get('/profile?tab=photos')

        self.assertEqual(page.status_code, 200)
        self.assertIn(b'No photos yet', page.data)
        self.assertNotIn(b'Civil Status:', page.data)

    # ----- editing -----

    def test_editing_saves_every_field_and_shows_it(self):
        response = self.edit_profile()

        self.assertEqual(response.status_code, 302)
        page = self.client.get('/profile?updated=1')
        for text in (b'Ana Cruz', b'@anacruz', b'love is like a love letter',
                     b'Mandaluyong City', b'March 5, 2004', b'Single',
                     b'Profile updated.'):
            self.assertIn(text, page.data)
        self.assertRegex(page.data, rb'<span class="profile-pill">she/her</span>')
        self.assertIn(b'>AC<', page.data)

    def test_username_may_be_typed_with_an_at_sign(self):
        self.edit_profile(username='@dierain')

        self.assertIn(b'@dierain', self.client.get('/profile').data)
        self.assertNotIn(b'@@', self.client.get('/profile').data)

    def test_optional_fields_can_be_left_blank(self):
        response = self.edit_profile(**{
            'username': '', 'bio': '', 'address': '', 'birthday': '',
            'civil-status': '', 'pronouns': '',
        })

        self.assertEqual(response.status_code, 302)
        page = self.client.get('/profile')
        self.assertNotIn(b'profile-pill', page.data)
        self.assertNotIn(b'profile-username', page.data)

    def test_edit_window_opens_prefilled(self):
        self.edit_profile()

        page = self.client.get('/profile/edit')

        self.assertEqual(page.status_code, 200)
        self.assertIn(b'role="dialog"', page.data)
        self.assertIn(b'value="Ana Cruz"', page.data)
        self.assertIn(b'value="2004-03-05"', page.data)
        self.assertIn(b'<option value="Single" selected>', page.data)
        self.assertIn(b'Save Changes', page.data)

    def test_normal_profile_page_has_no_edit_window(self):
        self.assertNotIn(b'role="dialog"', self.client.get('/profile').data)

    def test_invalid_edits_are_rejected_and_change_nothing(self):
        self.edit_profile()
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        bad_inputs = {
            'blank name': {'display-name': '   '},
            'long name': {'display-name': 'x' * 61},
            'bad username': {'username': 'no spaces!'},
            'short username': {'username': 'ab'},
            'long bio': {'bio': 'b' * 161},
            'long address': {'address': 'a' * 151},
            'long pronouns': {'pronouns': 'p' * 21},
            'unknown civil status': {'civil-status': 'Wizard'},
            'garbage birthday': {'birthday': 'not-a-date'},
            'future birthday': {'birthday': tomorrow},
            'ancient birthday': {'birthday': '1800-01-01'},
        }

        for label, override in bad_inputs.items():
            with self.subTest(label):
                response = self.edit_profile(**{'display-name': 'Changed', **override})
                self.assertEqual(response.status_code, 400)
                self.assertIn(b'role="alert"', response.data)
                self.assertIn(b'role="dialog"', response.data)

        page = self.client.get('/profile')
        self.assertIn(b'Ana Cruz', page.data)
        self.assertNotIn(b'Changed', page.data)

    def test_rejected_edit_keeps_what_was_typed(self):
        response = self.edit_profile(address='Kept address', birthday='not-a-date')

        self.assertEqual(response.status_code, 400)
        self.assertIn(b'Kept address', response.data)

    def test_profile_text_is_escaped(self):
        self.edit_profile(**{'display-name': '<script>alert(1)</script>',
                             'bio': '<b>bold</b>'})

        page = self.client.get('/profile')

        self.assertNotIn(b'<script>alert(1)</script>', page.data)
        self.assertNotIn(b'<b>bold</b>', page.data)
        self.assertIn(b'&lt;script&gt;', page.data)

    # ----- avatar and cover uploads -----

    def test_avatar_upload_is_saved_and_served(self):
        response = self.upload('/profile/avatar', 'avatar', PNG)

        self.assertEqual(response.status_code, 302)
        page = self.client.get('/profile')
        url = re.search(rb'src="(/uploads/[0-9a-f]{32}\.png)"', page.data)
        self.assertIsNotNone(url)
        served = self.client.get(url.group(1).decode())
        self.assertEqual(served.status_code, 200)
        self.assertEqual(served.data, PNG)
        served.close()

    def test_cover_upload_changes_the_button_label(self):
        self.upload('/profile/cover', 'cover', JPEG, 'cover.jpg')

        page = self.client.get('/profile')

        self.assertIn(b'Change Cover Photo', page.data)
        self.assertNotIn(b'Add Cover Photo', page.data)
        self.assertRegex(page.data, rb'/uploads/[0-9a-f]{32}\.jpg')

    def test_file_type_comes_from_its_contents_not_its_name(self):
        response = self.upload('/profile/avatar', 'avatar', b'just some text', 'evil.png')

        self.assertEqual(response.status_code, 400)
        self.assertIn(b'PNG, JPG, GIF or WebP', response.data)
        self.assertEqual(self.uploaded_files(), [])

        self.upload('/profile/avatar', 'avatar', JPEG, 'actually-a-jpeg.png')
        self.assertTrue(self.uploaded_files()[0].endswith('.jpg'))

    def test_oversized_and_missing_uploads_are_rejected(self):
        too_big = PNG + b'0' * (3 * 1024 * 1024)

        big = self.upload('/profile/avatar', 'avatar', too_big)
        missing = self.client.post('/profile/avatar', data={},
                                   content_type='multipart/form-data')

        self.assertEqual(big.status_code, 400)
        self.assertIn(b'too large', big.data)
        self.assertEqual(missing.status_code, 400)
        self.assertEqual(self.uploaded_files(), [])

    def test_replacing_an_image_deletes_the_old_file(self):
        self.upload('/profile/avatar', 'avatar', PNG)
        first = self.uploaded_files()

        self.upload('/profile/avatar', 'avatar', JPEG, 'new.jpg')
        second = self.uploaded_files()

        self.assertEqual(len(first), 1)
        self.assertEqual(len(second), 1)
        self.assertNotEqual(first, second)

    def test_upload_route_only_serves_files_it_created(self):
        for path in ('/uploads/secret.txt', '/uploads/..%2Ftest.sqlite3',
                     '/uploads/' + 'a' * 32 + '.png'):
            with self.subTest(path):
                self.assertEqual(self.client.get(path).status_code, 404)

    # ----- avatar picker -----

    def test_edit_avatar_opens_a_picker_with_presets_and_an_upload_button(self):
        page = self.client.get('/profile/avatar')

        self.assertEqual(page.status_code, 200)
        self.assertIn(b'role="dialog"', page.data)
        self.assertEqual(page.data.count(b'name="preset"'), 6)
        self.assertIn(b'type="file"', page.data)
        self.assertIn(b'Upload your own picture', page.data)
        self.assertIn(b'href="/profile/avatar">Edit avatar</a>',
                      self.client.get('/profile').data)

    def test_every_preset_has_its_image_files(self):
        from app.routes.profile import AVATAR_PRESETS

        folder = os.path.join(self.app.static_folder, 'images', 'avatars')
        for preset_id, _ in AVATAR_PRESETS:
            for name in (f'{preset_id}.png', f'{preset_id}-thumb.png'):
                with self.subTest(name):
                    self.assertTrue(os.path.exists(os.path.join(folder, name)))
        self.assertTrue(os.path.exists(os.path.join(folder, 'upload-plus.png')))

    def test_choosing_a_preset_sets_the_avatar(self):
        with self.client.session_transaction() as session:
            session['user_email'] = 'student@example.com'

        response = self.client.post('/profile/avatar', data={'preset': 'glasses'})

        self.assertEqual(response.status_code, 302)
        page = self.client.get('/profile')
        self.assertIn(b'/static/images/avatars/glasses.png', page.data)
        self.assertNotIn(b'profile-avatar"><span', page.data)

        home = self.client.get('/')
        self.assertIn(b'class="picture profile-picture"', home.data)
        self.assertIn(
            b'src="/static/images/avatars/glasses.png" alt="Profile picture"',
            home.data,
        )

    def test_current_preset_is_marked_in_the_picker(self):
        self.client.post('/profile/avatar', data={'preset': 'bow'})

        page = self.client.get('/profile/avatar')

        self.assertRegex(page.data, rb'class="avatar-choice selected"\s+aria-label="Girl with a pink bow" aria-pressed="true"')
        self.assertEqual(page.data.count(b'avatar-choice selected'), 1)

    def test_unknown_preset_is_rejected(self):
        for bad in ('nope', '../../etc/passwd', ''):
            with self.subTest(bad):
                response = self.client.post('/profile/avatar', data={'preset': bad})
                self.assertEqual(response.status_code, 400)
                self.assertIn(b'role="dialog"', response.data)
                self.assertIn(b'Please choose one of the avatars.', response.data)

    def test_choosing_a_preset_deletes_the_previous_upload(self):
        self.upload('/profile/avatar', 'avatar', PNG)
        self.assertEqual(len(self.uploaded_files()), 1)

        self.client.post('/profile/avatar', data={'preset': 'curly'})

        self.assertEqual(self.uploaded_files(), [])

    def test_uploading_after_a_preset_works(self):
        self.client.post('/profile/avatar', data={'preset': 'curly'})

        response = self.upload('/profile/avatar', 'avatar', PNG)

        self.assertEqual(response.status_code, 302)
        page = self.client.get('/profile')
        self.assertRegex(page.data, rb'/uploads/[0-9a-f]{32}\.png')
        self.assertNotIn(b'avatars/curly.png', page.data)

    def test_bad_upload_from_the_picker_shows_the_error_inside_it(self):
        response = self.upload('/profile/avatar', 'avatar', b'not an image', 'x.png')

        self.assertEqual(response.status_code, 400)
        self.assertIn(b'role="dialog"', response.data)
        self.assertIn(b'PNG, JPG, GIF or WebP', response.data)

    def test_preset_choice_survives_app_restart(self):
        self.client.post('/profile/avatar', data={'preset': 'serious'})

        page = self.make_app().test_client().get('/profile')

        self.assertIn(b'/static/images/avatars/serious.png', page.data)

    # ----- persistence -----

    def test_profile_survives_app_restart(self):
        self.edit_profile()
        self.upload('/profile/avatar', 'avatar', PNG)

        page = self.make_app().test_client().get('/profile')

        self.assertIn(b'Ana Cruz', page.data)
        self.assertRegex(page.data, rb'/uploads/[0-9a-f]{32}\.png')

    def test_database_from_the_earlier_profile_draft_is_upgraded(self):
        os.remove(self.database_path)
        connection = sqlite3.connect(self.database_path)
        connection.executescript(
            """
            CREATE TABLE profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                display_name TEXT NOT NULL,
                school TEXT NOT NULL DEFAULT '',
                bio TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            INSERT INTO profile (id, display_name, school, bio, created_at)
            VALUES (1, 'Old Name', 'Old School', 'Old bio', '2026-01-01T00:00:00+00:00');
            """
        )
        connection.commit()
        connection.close()

        client = self.make_app().test_client()
        page = client.get('/profile')

        self.assertEqual(page.status_code, 200)
        self.assertIn(b'Old Name', page.data)
        self.assertIn(b'Old bio', page.data)
        self.assertEqual(client.post('/profile/edit', data={
            'display-name': 'New Name', 'username': 'newname',
        }).status_code, 302)


if __name__ == '__main__':
    unittest.main()
