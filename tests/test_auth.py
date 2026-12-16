import os
import tempfile
import unittest
from io import BytesIO

from app import create_app


class AuthenticationTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = os.path.join(self.temp_dir.name, "test.sqlite3")
        self.app = create_app({
            "TESTING": True,
            "DATABASE": database_path,
            "PROFILE_UPLOAD_FOLDER": os.path.join(
                self.temp_dir.name, "profile_uploads"
            ),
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
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertNotIn(b'alt="Profile picture">', home.data)

    def test_profile_avatar_stays_blank_until_an_image_is_uploaded(self):
        self.client.post("/signup", data={
            "name": "Test User",
            "email": "test@example.com",
            "password": "password123",
            "confirm_password": "password123",
        })
        home = self.client.get("/")
        self.assertIn(b'class="picture profile-picture"', home.data)
        self.assertIn(b'images/Ellipse%202.png', home.data)
        self.assertNotIn(b'alt="Profile picture">', home.data)

        response = self.client.post(
            "/profile",
            data={
                "profile_image": (
                    BytesIO(b"\x89PNG\r\n\x1a\nimage"),
                    "avatar.png",
                )
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 302)

        home = self.client.get("/")
        self.assertIn(b'alt="Profile picture">', home.data)
        self.assertIn(b'class="picture profile-picture"', home.data)
        self.assertNotIn(b'class="profile-avatar"', home.data)
        with self.app.app_context():
            from app.routes.auth import get_db

            account = get_db().execute(
                "SELECT profile_image FROM users WHERE email = ?",
                ("test@example.com",),
            ).fetchone()
            previous_image = account["profile_image"]
            self.assertTrue(previous_image.endswith(".png"))
        self.assertIn(
            f'src="/profile/photo/{previous_image}"'.encode(),
            home.data,
        )

        updated = self.client.post(
            "/profile",
            data={
                "profile_image": (
                    BytesIO(b"\xff\xd8\xffimage"),
                    "new-avatar.jpg",
                )
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(updated.status_code, 302)
        with self.app.app_context():
            account = get_db().execute(
                "SELECT profile_image FROM users WHERE email = ?",
                ("test@example.com",),
            ).fetchone()
            current_image = account["profile_image"]
            self.assertTrue(current_image.endswith(".jpg"))
            self.assertNotEqual(current_image, previous_image)

        logout = self.client.get("/logout")
        self.assertEqual(logout.status_code, 302)
        self.assertEqual(logout.headers["Location"], "/login")

        login = self.client.post("/login", data={
            "email": "TEST@example.com",
            "password": "password123",
        })
        self.assertEqual(login.status_code, 302)
        self.assertEqual(login.headers["Location"], "/")
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn(b'alt="Profile picture">', home.data)
        photo = self.client.get(f"/profile/photo/{current_image}")
        self.assertEqual(photo.status_code, 200)
        photo.close()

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
