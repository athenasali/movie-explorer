import os, tempfile, unittest
from unittest.mock import patch
import preview
from preview import app
from app.db import get_db, init_db

class RatingTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        app.config["DATABASE"] = os.path.join(self.dir.name, "test.db")
        init_db(app)
        self.catalog_patch = patch("preview.catalog", return_value=preview.MOVIES)
        self.catalog_patch.start()

    def tearDown(self):
        self.catalog_patch.stop()
        self.dir.cleanup()

    def user(self, name):
        client = app.test_client()
        client.get("/account/register")
        with client.session_transaction() as session:
            token = session["csrf"]
        client.post("/account/register", data={"csrf": token, "username": name, "password": "12345678"})
        client.get("/")
        with client.session_transaction() as session:
            return client, {"X-CSRF-Token": session["csrf"]}

    def rating_rows(self):
        with app.app_context():
            return get_db().execute("SELECT user_id, movie_id, score FROM ratings").fetchall()

    def test_guest_must_be_authenticated_and_send_csrf(self):
        guest = app.test_client()
        self.assertEqual(guest.post("/api/ratings/dune-2", json={"score": 8}).status_code, 400)
        guest.get("/account/login")
        with guest.session_transaction() as session:
            token = session["csrf"]
        response = guest.post("/api/ratings/dune-2", json={"score": 8}, headers={"X-CSRF-Token": token})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.rating_rows(), [])

    def test_create_edit_delete_rating(self):
        client, headers = self.user("ali")
        response = client.post("/api/ratings/dune-2", json={"score": 8}, headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["rating"], 8)
        self.assertEqual(response.get_json()["ratings"]["dune-2"], 8)
        self.assertEqual(len(self.rating_rows()), 1)

        response = client.post("/api/ratings/dune-2", json={"score": 4}, headers=headers)
        self.assertEqual(response.status_code, 200)
        rows = self.rating_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["score"], 4)

        html = client.get("/movies/dune-2").get_data(as_text=True)
        self.assertIn('data-rating-widget', html)
        self.assertIn('class="rating-btn active" data-rate="4"', html)

        client.post("/api/lists/favorites/dune-2", headers=headers)
        library_html = client.get("/lists/favorites").get_data(as_text=True)
        self.assertIn('"personal_rating": 4', library_html)

        response = client.delete("/api/ratings/dune-2", headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.get_json()["rating"])
        self.assertEqual(self.rating_rows(), [])
        self.assertNotIn('class="rating-btn active"', client.get("/movies/dune-2").get_data(as_text=True))

    def test_invalid_scores_are_rejected(self):
        client, headers = self.user("ali")
        for score in (0, 11, -3, "abc", 7.5, True, None):
            response = client.post("/api/ratings/dune-2", json={"score": score}, headers=headers)
            self.assertEqual(response.status_code, 400, f"score={score!r}")
        self.assertEqual(client.post("/api/ratings/dune-2", json={}, headers=headers).status_code, 400)
        self.assertEqual(self.rating_rows(), [])

    def test_ratings_are_private_to_each_user(self):
        ali, ali_headers = self.user("ali")
        sara, sara_headers = self.user("sara")
        ali.post("/api/ratings/dune-2", json={"score": 9}, headers=ali_headers)

        self.assertNotIn('class="rating-btn active"', sara.get("/movies/dune-2").get_data(as_text=True))
        self.assertEqual(sara.delete("/api/ratings/dune-2", headers=sara_headers).status_code, 200)
        rows = self.rating_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["score"], 9)
        self.assertEqual(sara.post("/api/ratings/dune-2", json={"score": 2}, headers=sara_headers).status_code, 200)
        self.assertEqual(sorted(row["score"] for row in self.rating_rows()), [2, 9])

    def test_unknown_title_returns_404(self):
        client, headers = self.user("ali")
        with patch.object(preview.omdb, "api_key", return_value=""):
            response = client.post("/api/ratings/does-not-exist", json={"score": 5}, headers=headers)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.rating_rows(), [])

if __name__ == "__main__":
    unittest.main()
