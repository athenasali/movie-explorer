"""محاسبه آمار داشبورد گزارش‌ها از داده‌های ذخیره‌شده در SQLite."""
from app.services.filters import rating_of

def _genres_of(genre):
    return [g.strip() for g in str(genre or "").split(" · ") if g.strip() and g.strip() != "—"]

def build_report(db, user_id):
    """آمار فهرست‌ها، توزیع ژانر و آمار امتیازهای شخصی یک کاربر."""
    counts = {"favorites": 0, "watchlist": 0, "watched": 0}
    titles = {}
    for row in db.execute(
            """SELECT m.imdb_id, m.genre, m.imdb_rating, um.status
               FROM user_movies um JOIN movies m ON m.id = um.movie_id
               WHERE um.user_id = ?""", (user_id,)):
        if row["status"] in counts:
            counts[row["status"]] += 1
        titles.setdefault(row["imdb_id"], {"genre": row["genre"], "rating": row["imdb_rating"]})

    genre_counts = {}
    for title in titles.values():
        for genre in set(_genres_of(title["genre"])):
            genre_counts[genre] = genre_counts.get(genre, 0) + 1
    genres = [{"genre": genre, "count": count}
              for genre, count in sorted(genre_counts.items(), key=lambda item: (-item[1], item[0]))]

    scores = [row["score"] for row in db.execute(
        "SELECT score FROM ratings WHERE user_id = ?", (user_id,))]
    distribution = [0] * 10
    for score in scores:
        distribution[score - 1] += 1
    rating_stats = {
        "count": len(scores),
        "average": round(sum(scores) / len(scores), 2) if scores else None,
        "highest": max(scores) if scores else None,
        "lowest": min(scores) if scores else None,
        "distribution": distribution,
    }

    counts["total"] = len(titles)
    denominator = counts["watchlist"] + counts["watched"]
    watched_percent = round(counts["watched"] / denominator * 100) if denominator else 0
    library_ratings = [rating_of(title) for title in titles.values()]
    library_ratings = [r for r in library_ratings if r is not None]
    return {
        "counts": counts,
        "genres": genres,
        "ratings": rating_stats,
        "watched_percent": watched_percent,
        "watchlist_percent": (100 - watched_percent) if denominator else 0,
        "catalog_average": round(sum(library_ratings) / len(library_ratings), 2) if library_ratings else None,
    }
