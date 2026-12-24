import json, os, re, tempfile, unittest
from unittest.mock import patch
import preview
from preview import app
from app.db import get_db, init_db
from app.services.reports import build_report

class ReportServiceTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        app.config["DATABASE"] = os.path.join(self.dir.name, "test.db")
        init_db(app)

    def tearDown(self):
        self.dir.cleanup()

    def test_report_counts_genres_and_ratings(self):
        with app.app_context():
            db = get_db()
            with db:
                db.execute("INSERT INTO users(username, password_hash) VALUES('ali', 'x')")
                user_id = db.execute("SELECT id FROM users WHERE username='ali'").fetchone()["id"]
                movies = [
                    ("tt1", "One", "درام · معمایی", "8.0"),
                    ("tt2", "Two", "درام · کمدی", "7.0"),
                    ("tt3", "Three", "کمدی", "9.0"),
                ]
                for imdb_id, title, genre, rating in movies:
                    db.execute("INSERT INTO movies(imdb_id, title, genre, imdb_rating) VALUES(?,?,?,?)",
                               (imdb_id, title, genre, rating))
                ids = {row["imdb_id"]: row["id"] for row in db.execute("SELECT id, imdb_id FROM movies")}
                db.execute("INSERT INTO user_movies(user_id, movie_id, status) VALUES(?,?,?)", (user_id, ids["tt1"], "favorites"))
                db.execute("INSERT INTO user_movies(user_id, movie_id, status) VALUES(?,?,?)", (user_id, ids["tt1"], "watched"))
                db.execute("INSERT INTO user_movies(user_id, movie_id, status) VALUES(?,?,?)", (user_id, ids["tt2"], "watchlist"))
                db.execute("INSERT INTO user_movies(user_id, movie_id, status) VALUES(?,?,?)", (user_id, ids["tt3"], "watched"))
                db.execute("INSERT INTO ratings(user_id, movie_id, score) VALUES(?,?,?)", (user_id, ids["tt1"], 9))
                db.execute("INSERT INTO ratings(user_id, movie_id, score) VALUES(?,?,?)", (user_id, ids["tt2"], 6))
            report = build_report(db, user_id)
        self.assertEqual(report["counts"], {"favorites": 1, "watchlist": 1, "watched": 2, "total": 3})
        self.assertEqual(report["genres"], [
            {"genre": "درام", "count": 2}, {"genre": "کمدی", "count": 2}, {"genre": "معمایی", "count": 1}])
        self.assertEqual(report["ratings"]["count"], 2)
        self.assertEqual(report["ratings"]["average"], 7.5)
        self.assertEqual(report["ratings"]["highest"], 9)
        self.assertEqual(report["ratings"]["lowest"], 6)
        self.assertEqual(report["ratings"]["distribution"][5], 1)
        self.assertEqual(report["ratings"]["distribution"][8], 1)
        self.assertEqual(report["watched_percent"], 67)
        self.assertEqual(report["catalog_average"], 8.0)

    def test_empty_report(self):
        with app.app_context():
            db = get_db()
            with db:
                db.execute("INSERT INTO users(username, password_hash) VALUES('new', 'x')")
                user_id = db.execute("SELECT id FROM users WHERE username='new'").fetchone()["id"]
            report = build_report(db, user_id)
        self.assertEqual(report["counts"]["total"], 0)
        self.assertEqual(report["genres"], [])
        self.assertIsNone(report["ratings"]["average"])
        self.assertEqual(report["watched_percent"], 0)

class ReportRouteTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        app.config["DATABASE"] = os.path.join(self.dir.name, "test.db")
        init_db(app)

    def tearDown(self):
        self.dir.cleanup()

    def test_guest_sees_login_prompt_and_empty_state(self):
        html = app.test_client().get("/dashboard/reports").get_data(as_text=True)
        self.assertIn("وارد حساب شو", html)
        self.assertIn("فهرست‌های تو هنوز خالی‌اند", html)
        self.assertNotIn("report-data", html)

    def test_logged_in_report_renders_charts_data(self):
        client = app.test_client()
        client.get("/account/register")
        with client.session_transaction() as session:
            token = session["csrf"]
        client.post("/account/register", data={"csrf": token, "username": "ali", "password": "12345678"})
        client.get("/")
        with client.session_transaction() as session:
            headers = {"X-CSRF-Token": session["csrf"]}
        client.post("/api/lists/favorites/interstellar", headers=headers)
        client.post("/api/lists/watchlist/the-bear", headers=headers)
        client.post("/api/lists/watched/whiplash", headers=headers)
        client.post("/api/ratings/interstellar", json={"score": 10}, headers=headers)
        html = client.get("/dashboard/reports").get_data(as_text=True)
        self.assertIn('id="report-data"', html)
        self.assertIn('id="genre-chart"', html)
        self.assertIn('id="list-chart"', html)
        self.assertIn('id="rating-chart"', html)
        self.assertIn("chart.js", html)
        match = re.search(r'<script type="application/json" id="report-data">(.*?)</script>', html, re.S)
        report = json.loads(match.group(1))
        self.assertEqual(report["ratings"]["average"], 10.0)
        self.assertIn({"genre": "درام", "count": 3}, report["genres"])
        self.assertEqual(report["counts"], {"favorites": 1, "watchlist": 1, "watched": 1, "total": 3})

if __name__ == "__main__":
    unittest.main()
