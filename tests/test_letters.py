import os
import tempfile
import unittest
from datetime import date, timedelta

from app import create_app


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

    def test_future_letter_can_be_opened_from_history(self):
        self.save_letter(
            'A future secret',
            (date.today() + timedelta(days=2)).isoformat(),
            'This content must stay hidden',
        )

        history = self.client.get('/my-letters')
        self.assertIn(b'A future secret', history.data)
        self.assertNotIn(b'This content must stay hidden', history.data)
        self.assertIn(b'View letter', history.data)
        detail = self.client.get('/my-letters/1')
        self.assertEqual(detail.status_code, 200)
        self.assertIn(b'This content must stay hidden', detail.data)
        opened = self.client.get('/my-letters?status=opened')
        self.assertIn(b'A future secret', opened.data)
        upcoming = self.client.get('/my-letters?status=upcoming')
        self.assertNotIn(b'A future secret', upcoming.data)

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

    def test_missing_letter_returns_not_found(self):
        self.assertEqual(self.client.get('/my-letters/999').status_code, 404)

    def test_editing_a_letter_updates_its_title_date_and_content(self):
        self.save_letter(
            'Original title',
            date.today().isoformat(),
            'Original content',
        )

        edit_page = self.client.get('/my-letters/1/edit')
        self.assertEqual(edit_page.status_code, 200)
        self.assertIn(b'Original title', edit_page.data)

        response = self.client.post('/my-letters/1/edit', data={
            'letter-title': 'Updated title',
            'date': (date.today() + timedelta(days=3)).isoformat(),
            'letter-content': 'Updated content',
        })

        self.assertEqual(response.status_code, 302)
        history = self.client.get('/my-letters')
        self.assertIn(b'Updated title', history.data)
        self.assertIn((date.today() + timedelta(days=3)).isoformat().encode(), history.data)
        self.assertNotIn(b'Original title', history.data)

        detail = self.client.get('/my-letters/1')
        self.assertIn(b'Updated content', detail.data)

    def test_invalid_letter_edit_does_not_change_saved_letter(self):
        self.save_letter(
            'Original title',
            date.today().isoformat(),
            'Original content',
        )

        response = self.client.post('/my-letters/1/edit', data={
            'letter-title': 'Changed title',
            'date': 'not-a-date',
            'letter-content': 'Changed content',
        })

        self.assertEqual(response.status_code, 400)
        detail = self.client.get('/my-letters/1')
        self.assertIn(b'Original title', detail.data)
        self.assertIn(b'Original content', detail.data)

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
