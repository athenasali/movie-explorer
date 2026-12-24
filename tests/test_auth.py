import os, tempfile, unittest
from preview import app
from app.db import get_db, init_db

class AuthTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        app.config["DATABASE"] = os.path.join(self.dir.name, "test.db")
        init_db(app)

    def tearDown(self):
        self.dir.cleanup()

    def token(self, client, path="/account/register"):
        client.get(path)
        with client.session_transaction() as session:
            return session["csrf"]

    def test_csrf_token_from_another_session_is_rejected(self):
        other = app.test_client()
        forged = self.token(other)
        attacker = app.test_client()
        self.assertEqual(attacker.post("/account/register", data={
            "csrf": forged, "username": "evil", "password": "12345678"}).status_code, 400)
        self.assertEqual(attacker.post("/account/register", data={
            "csrf": "-", "username": "evil", "password": "12345678"}).status_code, 400)

    def test_register_login_logout_flow(self):
        client = app.test_client()
        token = self.token(client)
        response = client.post("/account/register", data={
            "csrf": token, "username": "ali", "password": "12345678"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(client.get("/account/profile").status_code, 200)
        self.assertIn("ali", client.get("/account/profile").get_data(as_text=True))
        client.post("/account/logout", data={"csrf": self.token(client, "/account/profile")})
        self.assertNotIn("ali", client.get("/account/profile").get_data(as_text=True))
        token = self.token(client, "/account/login")
        response = client.post("/account/login", data={
            "csrf": token, "username": "ALI", "password": "12345678"})
        self.assertEqual(response.status_code, 302)
        self.assertIn("ali", client.get("/account/profile").get_data(as_text=True))

    def test_wrong_password_and_duplicate_username(self):
        client = app.test_client()
        token = self.token(client)
        client.post("/account/register", data={"csrf": token, "username": "ali", "password": "12345678"})
        other = app.test_client()
        token = self.token(other)
        response = other.post("/account/register", data={
            "csrf": token, "username": "ALI", "password": "12345678"})
        self.assertIn("قبلاً گرفته شده", response.get_data(as_text=True))
        client.post("/account/logout", data={"csrf": self.token(client, "/account/profile")})
        token = self.token(client, "/account/login")
        response = client.post("/account/login", data={
            "csrf": token, "username": "ali", "password": "wrongpass"})
        self.assertIn("نام کاربری یا رمز اشتباه است", response.get_data(as_text=True))

    def test_validation_limits(self):
        client = app.test_client()
        for username, password in [("ab", "12345678"), ("bob", "short"),
                                   ("bob", "x" * 129), ("a\x00b\x7f", "12345678")]:
            token = self.token(client)
            response = client.post("/account/register", data={
                "csrf": token, "username": username, "password": password})
            self.assertEqual(response.status_code, 200, f"{username!r}/{len(password)}")
        with app.app_context():
            self.assertIsNone(get_db().execute("SELECT id FROM users").fetchone())

    def test_password_is_hashed(self):
        client = app.test_client()
        token = self.token(client)
        client.post("/account/register", data={"csrf": token, "username": "ali", "password": "12345678"})
        with app.app_context():
            stored = get_db().execute("SELECT password_hash FROM users WHERE username='ali'").fetchone()[0]
        self.assertNotEqual(stored, "12345678")
        self.assertNotIn("12345678", stored)

if __name__ == "__main__":
    unittest.main()
