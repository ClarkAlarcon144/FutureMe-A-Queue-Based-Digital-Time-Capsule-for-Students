import os
import io
import tempfile
import unittest
from datetime import date, datetime, timedelta

from app import create_app
from app.database import get_db


class LetterHistoryTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = os.path.join(self.temp_dir.name, 'test.sqlite3')
        self.app = create_app({
            'TESTING': True,
            'DATABASE': database_path,
        })
        self.client = self.app.test_client()
        self.client.post('/signup', data={
            'name': 'Letter Test User',
            'email': 'letters@example.com',
            'password': 'password123',
            'confirm_password': 'password123',
        })

    def tearDown(self):
        self.temp_dir.cleanup()

    def save_letter(self, title, receive_date, content):
        return self.client.post('/write-letter', data={
            'letter-title': title,
            'date': receive_date,
            'letter-content': content,
        })

    def test_letters_are_separated_and_searchable_in_scrollable_groups(self):
        now = datetime.now()
        with self.app.app_context():
            db = get_db()
            db.executemany(
                'INSERT INTO letters '
                '(title, receive_date, content, created_at, opened_at) '
                'VALUES (?, ?, ?, ?, ?)',
                [
                    (
                        'Upcoming exam',
                        (now + timedelta(days=2)).isoformat(timespec='minutes'),
                        'Searchable future note',
                        now.isoformat(timespec='seconds'),
                        None,
                    ),
                    (
                        'Ready reminder',
                        (now - timedelta(days=2)).isoformat(timespec='minutes'),
                        'A note ready to open',
                        now.isoformat(timespec='seconds'),
                        None,
                    ),
                    (
                        'Opened memory',
                        (now - timedelta(days=3)).isoformat(timespec='minutes'),
                        'Searchable opened note',
                        now.isoformat(timespec='seconds'),
                        now.isoformat(timespec='seconds'),
                    ),
                ],
            )
            db.commit()

        history = self.client.get('/my-letters')
        self.assertEqual(history.status_code, 200)
        active_section, opened_section = history.data.split(
            b'id="opened-letters-heading"', 1
        )
        self.assertIn(b'data-letter-status="upcoming"', active_section)
        self.assertIn(b'data-letter-status="ready"', active_section)
        self.assertNotIn(b'Opened memory', active_section)
        self.assertIn(b'data-letter-status="opened"', opened_section)
        self.assertNotIn(b'Time remaining:', opened_section)
        self.assertNotIn(b'maturity:', opened_section)
        self.assertIn(b'detail-envelope-opened', opened_section)
        self.assertEqual(history.data.count(b'class="letters-list"'), 2)

        search_results = self.client.get('/my-letters?q=Searchable')
        self.assertIn(b'Upcoming exam', search_results.data)
        self.assertIn(b'Opened memory', search_results.data)
        self.assertNotIn(b'Ready reminder', search_results.data)

    def test_empty_collection_hides_letters_container_but_filtered_no_matches_remain_visible(self):
        empty_history = self.client.get('/my-letters')
        self.assertNotIn(b'class="letters-layout"', empty_history.data)
        self.assertNotIn(b'class="letters-empty"', empty_history.data)
        self.assertNotIn(b'class="opened-letter-group"', empty_history.data)

        self.save_letter(
            'Upcoming note',
            (date.today() + timedelta(days=1)).isoformat(),
            'A note for later',
        )
        no_matches = self.client.get('/my-letters?status=opened')
        self.assertIn(b'class="letters-layout"', no_matches.data)
        self.assertIn(b'class="letters-empty"', no_matches.data)
        self.assertIn(b'No letters match these filters', no_matches.data)

    def test_saving_a_letter_adds_history_and_detail_view(self):
        response = self.save_letter(
            'Graduation day',
            date.today().isoformat(),
            'Dear future me',
        )

        self.assertEqual(response.status_code, 302)
        history = self.client.get('/my-letters')
        self.assertIn(b'Graduation day', history.data)
        self.assertIn(b'Upcoming', history.data)

        detail = self.client.get('/my-letters/1')
        self.assertEqual(detail.status_code, 200)
        self.assertIn(b'Dear future me', detail.data)

    def test_future_letter_cannot_be_opened_before_delivery(self):
        self.save_letter(
            'A future secret',
            (date.today() + timedelta(days=2)).isoformat(),
            'This content must stay hidden',
        )

        history = self.client.get('/my-letters')
        self.assertIn(b'A future secret', history.data)
        self.assertNotIn(b'This content must stay hidden', history.data)
        detail = self.client.get('/my-letters/1')
        self.assertEqual(detail.status_code, 403)
        self.assertNotIn(b'This content must stay hidden', detail.data)
        upcoming = self.client.get('/my-letters?status=upcoming')
        self.assertIn(b'A future secret', upcoming.data)

    def test_opened_letter_remains_accessible_in_memories(self):
        self.save_letter(
            'A one-time letter',
            date.today().isoformat(),
            'Visible only once',
        )

        first_view = self.client.get('/my-letters/1')
        self.assertEqual(first_view.status_code, 200)
        self.assertIn(b'Your capsule is unlocked!', first_view.data)
        self.assertNotIn(b'Visible only once', first_view.data)
        self.assertIn(b'/my-letters/1/capsule', first_view.data)

        second_view = self.client.get('/my-letters/1')
        self.assertEqual(second_view.status_code, 200)
        self.assertNotIn(b'Visible only once', second_view.data)

        capsule_view = self.client.get('/my-letters/1/capsule')
        self.assertEqual(capsule_view.status_code, 200)
        self.assertIn(b'Visible only once', capsule_view.data)

        opened = self.client.get('/my-letters?status=opened')
        self.assertIn(b'A one-time letter', opened.data)
        self.assertIn(b'View letter', opened.data)

        home = self.client.get('/')
        self.assertIn(b'A one-time letter', home.data)
        self.assertIn(b'/my-letters/1?source=memories', home.data)

        memory_view = self.client.get('/my-letters/1?source=memories')
        self.assertEqual(memory_view.status_code, 200)
        self.assertIn(b'Capsule details', memory_view.data)
        self.assertNotIn(b'Visible only once', memory_view.data)
        self.assertIn(b'/my-letters/1/capsule?source=memories', memory_view.data)

        memory_capsule_view = self.client.get(
            '/my-letters/1/capsule?source=memories'
        )
        self.assertEqual(memory_capsule_view.status_code, 200)
        self.assertIn(b'Visible only once', memory_capsule_view.data)
        self.assertIn(b'Back to Memories', memory_capsule_view.data)

    def test_opened_letters_without_active_letters_hide_section_divider(self):
        self.save_letter(
            'Already opened',
            (date.today() - timedelta(days=1)).isoformat(),
            'An opened memory',
        )
        self.client.get('/my-letters/1')

        history = self.client.get('/my-letters')
        self.assertIn(
            b'class="letter-group opened-letter-group opened-letter-group-no-active"',
            history.data,
        )

    def test_search_and_delivery_status_filters(self):
        self.save_letter(
            'Exam results',
            (date.today() + timedelta(days=1)).isoformat(),
            'Future result',
        )
        self.save_letter(
            'First day',
            (date.today() - timedelta(days=1)).isoformat(),
            'A past memory',
        )

        upcoming = self.client.get('/my-letters?status=upcoming&q=exam')
        self.assertIn(b'Exam results', upcoming.data)
        self.assertNotIn(b'First day', upcoming.data)

        ready = self.client.get('/my-letters?status=ready')
        self.assertIn(b'First day', ready.data)
        self.assertNotIn(b'Exam results', ready.data)

        self.client.get('/my-letters/2')
        opened = self.client.get('/my-letters?status=opened')
        self.assertIn(b'First day', opened.data)
        self.assertNotIn(b'Exam results', opened.data)

    def test_invalid_letter_submission_is_rejected(self):
        response = self.save_letter('Incomplete', 'not-a-date', 'Some text')

        self.assertEqual(response.status_code, 400)
        self.assertIn(b'valid delivery date', response.data)
        self.assertIn(b'Incomplete', response.data)
        self.assertIn(b'not-a-date', response.data)
        self.assertNotIn(b'Incomplete', self.client.get('/my-letters').data)

    def test_letter_rejects_more_than_four_images(self):
        images = [
            (io.BytesIO(b'PNG'), f'image-{index}.png')
            for index in range(5)
        ]
        response = self.client.post('/write-letter', data={
            'letter-title': 'Too many images',
            'date': date.today().isoformat(),
            'letter-content': 'Five images',
            'image-content': images,
        }, content_type='multipart/form-data')

        self.assertEqual(response.status_code, 400)
        self.assertIn(b'up to 4 images only', response.data)
        self.assertNotIn(b'Too many images', self.client.get('/my-letters').data)

    def test_missing_letter_returns_not_found(self):
        self.assertEqual(self.client.get('/my-letters/999').status_code, 404)

    def test_letter_edit_route_is_removed(self):
        self.save_letter(
            'Original title',
            date.today().isoformat(),
            'Original content',
        )

        edit_page = self.client.get('/my-letters/1/edit')
        self.assertEqual(edit_page.status_code, 404)

    def test_delete_removes_a_letter_and_unknown_ids_return_not_found(self):
        self.save_letter(
            'Delete me',
            date.today().isoformat(),
            'This will be removed',
        )

        response = self.client.post('/my-letters/1/delete')

        self.assertEqual(response.status_code, 302)
        self.assertNotIn(b'Delete me', self.client.get('/my-letters').data)
        self.assertEqual(self.client.post('/my-letters/1/delete').status_code, 404)

    def test_opening_a_letter_updates_the_dashboard_count(self):
        self.save_letter(
            'A memory',
            (date.today() - timedelta(days=1)).isoformat(),
            'A note from the past',
        )

        before_opening = self.client.get('/')
        self.assertRegex(
            before_opening.data,
            rb'<p class="dashboard-value">0</p>\s*<h2>Letters Opened</h2>',
        )

        detail = self.client.get('/my-letters/1')
        self.assertIn(b'/static/images/Ellipse%201.png', detail.data)
        after_opening = self.client.get('/')
        self.assertRegex(
            after_opening.data,
            rb'<p class="dashboard-value">1</p>\s*<h2>Letters Opened</h2>',
        )


if __name__ == '__main__':
    unittest.main()
