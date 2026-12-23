import unittest
from werkzeug.datastructures import MultiDict
from app.services.filters import apply_filters, read_filters

def movie(title, year, rating, genre="درام", kind="فیلم"):
    return {"title": title, "year": year, "rating": rating, "genre": genre, "type": kind}

MOVIES = [movie("B", "2014", "8.7", "علمی‌تخیلی · درام"), movie("A", "2008–2013", "9.5", kind="سریال"),
          movie("C", "—", "—")]

def titles(**args):
    return [m["title"] for m in apply_filters(MOVIES, read_filters(MultiDict(args)))]

class FilterTests(unittest.TestCase):
    def test_genre_and_type(self):
        self.assertEqual(titles(genre="علمی‌تخیلی"), ["B"])
        self.assertEqual(titles(type="سریال"), ["A"])

    def test_year_range_accepts_swapped_bounds(self):
        self.assertEqual(titles(year_from="2015", year_to="2000"), ["B", "A"])
        self.assertEqual(titles(year_from="2010"), ["B"])

    def test_min_rating(self):
        self.assertEqual(titles(rating="9"), ["A"])

    def test_sorting_keeps_unknown_last(self):
        self.assertEqual(titles(sort="rating"), ["A", "B", "C"])
        self.assertEqual(titles(sort="newest"), ["B", "A", "C"])
        self.assertEqual(titles(sort="oldest"), ["A", "B", "C"])
        self.assertEqual(titles(sort="title"), ["A", "B", "C"])

    def test_invalid_values_are_ignored(self):
        self.assertEqual(titles(year_from="abc", rating="x", sort="drop"), ["B", "A", "C"])

if __name__ == "__main__":
    unittest.main()
