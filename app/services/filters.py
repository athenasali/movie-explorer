"""فیلتر و مرتب‌سازی فهرست فیلم‌ها و سریال‌ها."""
import re

SORTS = {"rating": "بیشترین امتیاز", "newest": "جدیدترین", "oldest": "قدیمی‌ترین", "title": "الفبایی"}

def year_of(movie):
    """سال شروع؛ برای سریال مقدار «2008–2013» می‌شود 2008."""
    match = re.match(r"\d{4}", str(movie.get("year", "")))
    return int(match.group()) if match else None

def rating_of(movie):
    try:
        return float(movie.get("rating"))
    except (TypeError, ValueError):
        return None

def read_filters(args):
    """خواندن پارامترهای آدرس؛ مقدار نامعتبر نادیده گرفته می‌شود."""
    year_from = args.get("year_from", type=int)
    year_to = args.get("year_to", type=int)
    if year_from and year_to and year_from > year_to:
        year_from, year_to = year_to, year_from
    sort = args.get("sort", "")
    return {
        "genre": args.get("genre", "").strip(),
        "type": args.get("type", "").strip(),
        "year_from": year_from,
        "year_to": year_to,
        "rating": args.get("rating", type=float),
        "sort": sort if sort in SORTS else "",
    }

def apply_filters(movies, filters):
    genre, kind = filters["genre"], filters["type"]
    year_from, year_to, min_rating = filters["year_from"], filters["year_to"], filters["rating"]

    def keep(m):
        year, rating = year_of(m), rating_of(m)
        if genre and genre not in m["genre"].split(" · "):
            return False
        if kind and m["type"] != kind:
            return False
        if year_from and (year is None or year < year_from):
            return False
        if year_to and (year is None or year > year_to):
            return False
        if min_rating and (rating is None or rating < min_rating):
            return False
        return True

    return sort_movies([m for m in movies if keep(m)], filters["sort"])

def sort_movies(movies, sort):
    """مرتب‌سازی پایدار؛ عنوانِ بدون سال یا امتیاز همیشه آخر می‌آید."""
    if sort == "title":
        return sorted(movies, key=lambda m: m["title"].casefold())
    if sort not in ("rating", "newest", "oldest"):
        return list(movies)
    value = rating_of if sort == "rating" else year_of
    sign = 1 if sort == "oldest" else -1
    return sorted(movies, key=lambda m: (value(m) is None, sign * (value(m) or 0)))
