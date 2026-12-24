import os, tempfile, unittest
from unittest.mock import patch
import preview
from preview import app
from app.db import init_db
from app.services.recommendations import recommend, top_genres

def movie(movie_id, genre, rating, year="2020"):
    return {"id": movie_id, "title": movie_id.title(), "year": year, "genre": genre,
            "rating": rating, "type": "فیلم", "poster": "", "plot": "", "duration": "", "director": ""}

CATALOG = [movie("a", "درام", "9.0"), movie("b", "کمدی", "9.5"),
           movie("c", "درام", "7.0"), movie("d", "درام", "8.5")]

class RecommendationAlgorithmTests(unittest.TestCase):
    def test_fallback_for_new_user_sorts_by_rating(self):
        result = recommend(CATALOG, [])
        self.assertEqual([m["id"] for m in result], ["b", "a", "d", "c"])
        self.assertTrue(all(m["reason"] for m in result))

    def test_prefers_matching_genre_and_excludes_watched(self):
        interactions = [{"id": "a", "genre": "درام", "status": "watched", "rating": 9}]
        result = recommend(CATALOG, interactions)
        ids = [m["id"] for m in result]
        self.assertNotIn("a", ids)
        self.assertEqual(ids, ["d", "c", "b"])

    def test_ratings_shape_genre_preference(self):
        interactions = [
            {"id": "z", "genre": "درام", "status": None, "rating": 9},
            {"id": "y", "genre": "کمدی", "status": None, "rating": 2},
        ]
        self.assertEqual(top_genres(interactions), ["درام"])
        result = recommend(CATALOG, interactions)
        self.assertEqual([m["id"] for m in result[:3]], ["a", "d", "c"])

    def test_negative_only_profile_falls_back(self):
        interactions = [{"id": "a", "genre": "درام", "status": None, "rating": 1}]
        self.assertEqual(top_genres(interactions), [])
        self.assertEqual(recommend(CATALOG, interactions)[0]["id"], "b")

    def test_watched_titles_are_always_excluded(self):
        interactions = [{"id": m["id"], "genre": m["genre"], "status": "watched", "rating": 9} for m in CATALOG]
        self.assertEqual(recommend(CATALOG, interactions), [])

    def test_limit(self):
        self.assertEqual(len(recommend(CATALOG, [], limit=2)), 2)

class RecommendationRouteTests(unittest.TestCase):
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

    def test_guest_gets_fallback_recommendations(self):
        html = app.test_client().get("/movies/recommendations").get_data(as_text=True)
        self.assertIn("پیشنهاد عمومی", html)
        self.assertIn("Interstellar", html)
        self.assertNotIn("الگوریتم پیشنهاددهی بعداً", html)

    def test_logged_in_user_gets_personalized_unwatched_results(self):
        client, headers = self.user("ali")
        client.post("/api/lists/favorites/interstellar", headers=headers)
        client.post("/api/lists/watched/the-bear", headers=headers)
        client.post("/api/ratings/whiplash", json={"score": 9}, headers=headers)
        html = client.get("/movies/recommendations").get_data(as_text=True)
        self.assertIn("شخصی‌سازی‌شده", html)
        self.assertIn("سلیقه تو", html)
        self.assertIn("درام", html)
        grid = html.split('<div class="catalog-grid">', 1)[1].split("<footer", 1)[0]
        self.assertIn("Poor Things", grid)
        self.assertNotIn("The Bear", grid)

if __name__ == "__main__":
    unittest.main()
