"""الگوریتم ساده و قابل‌توضیح پیشنهاددهی شخصی‌سازی‌شده.

ورودی:
  - catalog: فهرست عنوان‌ها (id, title, genre, rating, ...)
  - interactions: تعامل‌های کاربر؛ هر رکورد {id, genre, status?, rating?}

خروجی:
  - فهرستی از عنوان‌های کاتالوگ که کاربر تماشا نکرده، مرتب‌شده بر اساس امتیاز تطابق.

معیار امتیازدهی هر کاندید:
  1) ایجاد وزن برای هر عنوان تعاملی: علاقه‌مندی +۳، تماشا‌شده +۲، تماشای بعدی +۱
     و اثر امتیاز شخصی (score - 5.5) * 0.8 (امتیاز پایین وزن منفی می‌سازد).
  2) وزن هر ژانر = مجموع وزن مثبت عنوان‌هایی که آن ژانر را دارند.
  3) تطابق ژانر کاندید = میانگین وزن ژانرهایش تقسیم بر بیشترین وزن ژانر (عدد ۰ تا ۱).
  4) کیفیت = امتیاز IMDb تقسیم بر ۱۰ (عدد ۰ تا ۱).
  5) امتیاز نهایی = 0.6 * تطابق ژانر + 0.4 * کیفیت.

اگر کاربر هنوز تعاملی نداشته باشد (کاربر جدید یا مهمان)، به‌جای امتیازدهی شخصی،
عنوان‌ها بر اساس امتیاز IMDb مرتب می‌شوند. عنوان‌های تماشا‌شده همیشه حذف می‌شوند.
"""
from app.services.filters import rating_of

STATUS_WEIGHTS = {"favorites": 3.0, "watched": 2.0, "watchlist": 1.0}
RATING_MIDPOINT = 5.5
RATING_WEIGHT = 0.8
GENRE_WEIGHT = 0.6
QUALITY_WEIGHT = 0.4

def genres_of(movie):
    return [g.strip() for g in str(movie.get("genre") or "").split(" · ")
            if g.strip() and g.strip() != "—"]

def _taste_profile(interactions):
    """برگرداندن (وزن ژانرها، شناسه‌های تماشا‌شده)."""
    titles = {}
    family_genres = {}
    for item in interactions:
        movie_id = item["id"]
        entry = titles.setdefault(movie_id, {"weight": 0.0, "watched": False})
        family_genres.setdefault(movie_id, genres_of(item))
        status = item.get("status")
        entry["weight"] += STATUS_WEIGHTS.get(status, 0.0)
        if status == "watched":
            entry["watched"] = True
        score = item.get("rating")
        if score is not None:
            entry["weight"] += (int(score) - RATING_MIDPOINT) * RATING_WEIGHT
    genre_weights = {}
    for movie_id, entry in titles.items():
        if entry["weight"] <= 0:
            continue
        for genre in family_genres[movie_id]:
            genre_weights[genre] = genre_weights.get(genre, 0.0) + entry["weight"]
    watched = {movie_id for movie_id, entry in titles.items() if entry["watched"]}
    return genre_weights, watched

def _quality(movie):
    rating = rating_of(movie)
    return rating / 10 if rating is not None else 0.0

def _fallback(catalog, watched, limit):
    ranked = sorted(catalog, key=lambda m: (rating_of(m) is not None, rating_of(m) or 0, m.get("year", "")),
                    reverse=True)
    return [dict(m, reason="از پرامتیازترین‌های کاتالوگ", match_score=None)
            for m in ranked if m["id"] not in watched][:limit]

def recommend(catalog, interactions, limit=12):
    genre_weights, watched = _taste_profile(interactions)
    if not genre_weights:
        return _fallback(catalog, watched, limit)
    top_weight = max(genre_weights.values())
    scored = []
    for movie in catalog:
        if movie["id"] in watched:
            continue
        genres = genres_of(movie)
        if genres:
            affinity = sum(max(genre_weights.get(g, 0.0), 0.0) for g in genres) / len(genres) / top_weight
        else:
            affinity = 0.0
        score = GENRE_WEIGHT * affinity + QUALITY_WEIGHT * _quality(movie)
        matched = sorted((g for g in genres if genre_weights.get(g, 0) > 0),
                         key=lambda g: genre_weights[g], reverse=True)
        reason = ("بر اساس علاقه‌ات به " + "، ".join(matched[:2])) if matched else "پیشنهاد بر اساس کیفیت اثر"
        scored.append((score, rating_of(movie) or 0, movie, reason))
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [dict(movie, reason=reason, match_score=round(score, 3))
            for score, _, movie, reason in scored[:limit]]

def top_genres(interactions, limit=3):
    """ژانرهای محبوب کاربر برای نمایش در صفحه پیشنهادها."""
    genre_weights, _ = _taste_profile(interactions)
    return [genre for genre, weight in sorted(genre_weights.items(), key=lambda item: item[1], reverse=True)[:limit]]
