import io, json, unittest
from unittest.mock import patch
from preview import app
from app.services import omdb_service as omdb

DETAIL = {"Response": "True", "imdbID": "tt0816692", "Title": "Interstellar", "Year": "2014", "Type": "movie",
          "Genre": "Adventure, Drama, Sci-Fi", "imdbRating": "8.7", "Poster": "N/A", "Runtime": "169 min"}

def fake(url, timeout):
    body = DETAIL if "i=tt" in url else {"Response": "True", "Search": [{"imdbID": "tt0816692", "Type": "movie"}]}
    return io.BytesIO(json.dumps(body).encode())

@patch.dict("os.environ", {"OMDB_API_KEY": "test"})
class OMDbTests(unittest.TestCase):
    def setUp(self):
        omdb.get_title.cache_clear(); omdb.search_titles.cache_clear()
        self.client = app.test_client()

    def get(self, url):
        return self.client.get(url).get_data(as_text=True)

    @patch.object(omdb, "urlopen", fake)
    def test_search_and_detail(self):
        self.assertIn("از OMDb", self.get("/movies/search?q=inter"))
        self.assertIn("Interstellar", self.get("/movies/search?q=inter&genre=درام"))
        self.assertIn("169 دقیقه", self.get("/movies/tt0816692"))

    @patch.object(omdb, "urlopen", side_effect=OSError)
    def test_api_down(self, _):
        self.assertIn("Interstellar", self.get("/movies/search?q=inter"))
        self.assertEqual(self.client.get("/movies/tt0816692").status_code, 503)

    @patch.object(omdb, "urlopen", lambda u, timeout: io.BytesIO(b'{"Response":"False","Error":"Movie not found!"}'))
    def test_not_found(self):
        self.assertIn("نتیجه‌ای پیدا نشد", self.get("/movies/search?q=zzz"))

if __name__ == "__main__":
    unittest.main()
