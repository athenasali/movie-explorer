"""امتیازهای شخصی کاربران (۱ تا ۱۰) و API ویرایش/حذف آن‌ها."""
from flask import g, jsonify, request
from app.db import get_db, save_movie

def get_ratings(user_id):
    """نگاشت شناسه IMDb به امتیاز شخصی کاربر."""
    rows = get_db().execute(
        """SELECT m.imdb_id, r.score FROM ratings r
           JOIN movies m ON m.id = r.movie_id
           WHERE r.user_id = ?""", (user_id,))
    return {row["imdb_id"]: row["score"] for row in rows}

def get_rating(user_id, movie_id):
    row = get_db().execute(
        """SELECT r.score FROM ratings r JOIN movies m ON m.id = r.movie_id
           WHERE r.user_id = ? AND m.imdb_id = ?""", (user_id, movie_id)).fetchone()
    return row["score"] if row else None

def user_interactions(user_id):
    """تعامل‌های کاربر برای الگوریتم پیشنهاد: فهرست‌ها + امتیازها."""
    rows = get_db().execute(
        """SELECT m.imdb_id AS id, m.genre, um.status, NULL AS rating
           FROM user_movies um JOIN movies m ON m.id = um.movie_id
           WHERE um.user_id = ?
           UNION ALL
           SELECT m.imdb_id AS id, m.genre, NULL AS status, r.score AS rating
           FROM ratings r JOIN movies m ON m.id = r.movie_id
           WHERE r.user_id = ?""", (user_id, user_id))
    return [dict(row) for row in rows]

def _read_score():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        payload = request.form
    raw = payload.get("score", payload.get("rating"))
    if isinstance(raw, bool):
        raise ValueError
    try:
        score = int(raw)
    except (TypeError, ValueError, OverflowError):
        raise ValueError from None
    if isinstance(raw, float) and not raw.is_integer():
        raise ValueError
    if not 1 <= score <= 10:
        raise ValueError
    return score

def register(app, find_movie):
    def movie_pk(movie_id):
        row = get_db().execute("SELECT id FROM movies WHERE imdb_id = ?", (movie_id,)).fetchone()
        if row:
            return row["id"]
        movie = find_movie(movie_id)
        if not movie:
            return None
        return save_movie(get_db(), movie)

    @app.post("/api/ratings/<movie_id>")
    def rate_movie(movie_id):
        if not g.user:
            return jsonify(error="برای ثبت امتیاز باید وارد حساب شوی."), 401
        try:
            score = _read_score()
        except ValueError:
            return jsonify(error="امتیاز باید عددی صحیح بین ۱ تا ۱۰ باشد."), 400
        pk = movie_pk(movie_id)
        if pk is None:
            return jsonify(error="عنوان پیدا نشد."), 404
        db = get_db()
        with db:
            db.execute(
                """INSERT INTO ratings(user_id, movie_id, score) VALUES(?, ?, ?)
                   ON CONFLICT(user_id, movie_id) DO UPDATE SET
                     score = excluded.score, updated_at = CURRENT_TIMESTAMP""",
                (g.user["id"], pk, score))
            # همگام‌سازی ستون قدیمی برای سازگاری با داده‌های پیشین
            db.execute(
                """UPDATE user_movies SET personal_rating = ?, updated_at = CURRENT_TIMESTAMP
                   WHERE user_id = ? AND movie_id = ?""", (score, g.user["id"], pk))
        return jsonify(id=movie_id, rating=score, ratings=get_ratings(g.user["id"]))

    @app.delete("/api/ratings/<movie_id>")
    def unrate_movie(movie_id):
        if not g.user:
            return jsonify(error="برای حذف امتیاز باید وارد حساب شوی."), 401
        db = get_db()
        with db:
            db.execute(
                """DELETE FROM ratings WHERE user_id = ?
                   AND movie_id = (SELECT id FROM movies WHERE imdb_id = ?)""",
                (g.user["id"], movie_id))
            db.execute(
                """UPDATE user_movies SET personal_rating = NULL, updated_at = CURRENT_TIMESTAMP
                   WHERE user_id = ? AND movie_id = (SELECT id FROM movies WHERE imdb_id = ?)""",
                (g.user["id"], movie_id))
        return jsonify(id=movie_id, rating=None, ratings=get_ratings(g.user["id"]))
