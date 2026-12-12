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

    def test_future_letter_is_hidden_and_cannot_be_opened(self):
        self.save_letter(
            'A future secret',
            (date.today() + timedelta(days=2)).isoformat(),
            'This content must stay hidden',
        )

        history = self.client.get('/my-letters')
        self.assertIn(b'A future secret', history.data)
        self.assertNotIn(b'This content must stay hidden', history.data)
        self.assertIn(b'Locked', history.data)
        self.assertEqual(
            self.client.get('/my-letters/1').status_code,
            403,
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

    def test_missing_letter_returns_not_found(self):
        self.assertEqual(self.client.get('/my-letters/999').status_code, 404)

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
