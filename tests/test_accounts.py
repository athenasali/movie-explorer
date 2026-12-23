import os, tempfile, unittest
from preview import app
from app.db import init_db

class AccountTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        app.config["DATABASE"] = os.path.join(self.dir.name, "test.db")
        init_db(app)

    def tearDown(self):
        self.dir.cleanup()

    def user(self, name):
        c = app.test_client()
        c.get("/account/register")
        with c.session_transaction() as s:
            token = s["csrf"]
        c.post("/account/register", data={"csrf": token, "username": name, "password": "12345678"})
        c.get("/")
        with c.session_transaction() as s:
            return c, {"X-CSRF-Token": s["csrf"]}

    def test_lists_are_private_and_toggle(self):
        a, ha = self.user("ali"); b, _ = self.user("sara")
        r = a.post("/api/lists/favorites/dune-2", headers=ha)
        self.assertEqual(len(r.get_json()["favorites"]), 1)
        self.assertNotIn('"id": "dune-2"', b.get("/lists/favorites").get_data(as_text=True))
        r = a.post("/api/lists/favorites/dune-2", headers=ha)
        self.assertEqual(r.get_json()["favorites"], [])

    def test_guest_and_csrf(self):
        c = app.test_client()
        self.assertEqual(c.get("/lists/favorites").status_code, 302)
        self.assertEqual(c.post("/api/lists/favorites/dune-2").status_code, 400)

if __name__ == "__main__":
    unittest.main()
