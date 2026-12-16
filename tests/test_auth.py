import os
import tempfile
import unittest

from app import create_app


class AuthenticationTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = os.path.join(self.temp_dir.name, "test.sqlite3")
        self.app = create_app({
            "TESTING": True,
            "DATABASE": database_path,
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_public_entry_redirects_to_login_and_protects_site_pages(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/login")
        self.assertEqual(self.client.get("/write-letter").status_code, 302)
        login_page = self.client.get("/login")
        self.assertEqual(login_page.status_code, 200)
        self.assertNotIn(b'class="navbar"', login_page.data)
        self.assertIn(b'id="show-password" type="checkbox"', login_page.data)
        self.assertEqual(self.client.get("/signup").status_code, 200)

    def test_signup_login_and_logout(self):
        signup = self.client.post("/signup", data={
            "name": "Test User",
            "email": "test@example.com",
            "password": "password123",
            "confirm_password": "password123",
        })
        self.assertEqual(signup.status_code, 302)
        self.assertEqual(signup.headers["Location"], "/")
        self.assertEqual(self.client.get("/").status_code, 200)

        logout = self.client.get("/logout")
        self.assertEqual(logout.status_code, 302)
        self.assertEqual(logout.headers["Location"], "/login")
        self.assertEqual(self.client.get("/").headers["Location"], "/login")

        login = self.client.post("/login", data={
            "email": "TEST@example.com",
            "password": "password123",
        })
        self.assertEqual(login.status_code, 302)
        self.assertEqual(login.headers["Location"], "/")
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_signup_rejects_duplicate_accounts(self):
        account = {
            "name": "Test User",
            "email": "test@example.com",
            "password": "password123",
            "confirm_password": "password123",
        }
        self.client.post("/signup", data=account)
        self.client.get("/logout")

        duplicate = self.client.post("/signup", data=account)
        self.assertEqual(duplicate.status_code, 409)
        self.assertIn(b"already exists", duplicate.data)


if __name__ == "__main__":
    unittest.main()
