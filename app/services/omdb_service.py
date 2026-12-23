"""ارتباط با OMDb و تبدیل پاسخ به ساختار مورد استفاده در قالب‌ها."""
import json, os, re
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from urllib.parse import urlencode, quote
from urllib.request import urlopen

API_URL = "https://www.omdbapi.com/"
TYPES = {"movie": "فیلم", "series": "سریال"}
GENRES_FA = {"Sci-Fi": "علمی‌تخیلی", "Drama": "درام", "Mystery": "معمایی", "Comedy": "کمدی",
             "Adventure": "ماجراجویی", "Romance": "عاشقانه", "Action": "اکشن", "Crime": "جنایی",
             "Thriller": "هیجان‌انگیز", "Fantasy": "فانتزی", "Music": "موسیقی", "Horror": "ترسناک",
             "Animation": "انیمیشن", "Biography": "زندگی‌نامه", "Documentary": "مستند", "History": "تاریخی",
             "Family": "خانوادگی", "War": "جنگی", "Western": "وسترن", "Sport": "ورزشی"}
NO_POSTER = "data:image/svg+xml," + quote('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2 3"><rect width="2" height="3" fill="#1c212c"/></svg>')

# OMDb فهرست «محبوب‌ها» ندارد، پس ویترین سایت از این شناسه‌ها ساخته می‌شود
CATALOG_IDS = ["tt" + i for i in """15239678 14230458 1877830 13238346 0816692 14452776 11280740 2582802 0111161 0068646
0468569 0110912 1375666 0133093 0109830 0137523 6751668 0245429 0120737 7286456
15398776 0114369 0482571 3783958 0338013 1856101 0910970 0211915 0903747 0944947
5753856 4574334 7366338 7660850 3581920 0386676 0108778 1475582 2442560 10986410""".split()]

class OMDbError(Exception):
    pass

def api_key():
    return os.environ.get("OMDB_API_KEY", "").strip()

def _request(**params):
    try:
        with urlopen(API_URL + "?" + urlencode({**params, "apikey": api_key()}), timeout=8) as res:
            data = json.load(res)
    except (OSError, ValueError) as exc:  # قطعی شبکه، کلید نامعتبر (401) یا پاسخ خراب
        raise OMDbError("ارتباط با OMDb برقرار نشد.") from exc
    if data.get("Response") != "True":
        if "not found" in data.get("Error", "").lower():
            return None
        raise OMDbError("OMDb درخواست را نپذیرفت (عبارت دقیق‌تری بنویس یا کلید را بررسی کن).")
    return data

def _clean(value, default="—"):
    return default if value in (None, "", "N/A") else value

def _to_movie(d):
    genres = [GENRES_FA.get(g, g) for g in _clean(d.get("Genre"), "").split(", ") if g]
    minutes, seasons = _clean(d.get("Runtime")), d.get("totalSeasons")
    return {
        "id": d["imdbID"], "title": d["Title"], "year": _clean(d.get("Year")),
        "genre": " · ".join(genres), "rating": _clean(d.get("imdbRating")),
        "poster": _clean(d.get("Poster"), NO_POSTER), "type": TYPES.get(d.get("Type"), "فیلم"),
        "duration": f"{seasons} فصل" if _clean(seasons, "") else minutes.replace("min", "دقیقه"),
        "director": _clean(d.get("Director")), "plot": _clean(d.get("Plot")),
    }

@lru_cache(maxsize=256)  # صرفه‌جویی در سقف روزانه درخواست
def get_title(imdb_id):
    if not re.fullmatch(r"tt\d{7,10}", imdb_id):
        return None
    data = _request(i=imdb_id, plot="full")
    return _to_movie(data) if data else None

@lru_cache(maxsize=128)
def search_titles(query, kind="", page=1):
    params = {"s": query, "page": page}
    api_type = next((k for k, v in TYPES.items() if v == kind), None)
    if api_type:
        params["type"] = api_type
    data = _request(**params)
    if not data:
        return (), 0
    ids = [item["imdbID"] for item in data["Search"] if item.get("Type") in TYPES]
    # پاسخ جست‌وجو ژانر و امتیاز ندارد، پس جزئیات هر نتیجه هم گرفته می‌شود
    with ThreadPoolExecutor(max_workers=5) as pool:
        movies = tuple(m for m in pool.map(get_title, ids) if m)
    return movies, int(data.get("totalResults", 0))

def get_catalog():
    with ThreadPoolExecutor(max_workers=8) as pool:
        return [m for m in pool.map(get_title, CATALOG_IDS) if m]
