"""ثبت‌نام، ورود، خروج و فهرست‌های شخصی."""
import re, secrets, sqlite3
from flask import abort, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from app.db import get_db, save_movie
from app.ratings import get_ratings

LISTS = ("favorites", "watchlist", "watched")
USERNAME_MIN, USERNAME_MAX = 3, 30
PASSWORD_MIN, PASSWORD_MAX = 8, 128

def csrf_token():
    return session.setdefault("csrf", secrets.token_hex(16))

def user_lists():
    lists = {name: [] for name in LISTS}
    if g.user:
        rows = get_db().execute(
            """SELECT um.status, m.imdb_id AS id, m.title, m.year, m.genre, m.poster,
                      m.imdb_rating AS rating, r.score AS personal_rating
               FROM user_movies um JOIN movies m ON m.id = um.movie_id
               LEFT JOIN ratings r ON r.user_id = um.user_id AND r.movie_id = um.movie_id
               WHERE um.user_id = ? ORDER BY um.id""", (g.user["id"],))
        for row in rows:
            item = dict(row)
            lists[item.pop("status")].append(item)
    return lists

def register(app, find_movie):
    @app.before_request
    def load_user():
        g.user = None
        if "user_id" in session:
            g.user = get_db().execute("SELECT id, username FROM users WHERE id = ?",
                                      (session["user_id"],)).fetchone()
        if request.method not in ("GET", "HEAD", "OPTIONS"):  # جلوگیری از درخواست جعلی (CSRF)
            sent = request.form.get("csrf") or request.headers.get("X-CSRF-Token", "")
            expected = session.get("csrf", "")
            if not expected or not secrets.compare_digest(sent.encode(), expected.encode()):
                abort(400)

    @app.context_processor
    def inject_user():
        return {"user": g.get("user"), "csrf_token": csrf_token,
                "user_lists": user_lists() if g.get("user") else {name: [] for name in LISTS},
                "user_ratings": get_ratings(g.user["id"]) if g.get("user") else {}}

    def sign_in(user_id):
        session.clear()
        session["user_id"] = user_id
        return redirect(url_for("home"))

    @app.route("/account/register", methods=["GET", "POST"])
    def signup():
        error = None
        if request.method == "POST":
            name = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            if (not USERNAME_MIN <= len(name) <= USERNAME_MAX
                    or re.search(r"[\x00-\x1f\x7f]", name) is not None
                    or not PASSWORD_MIN <= len(password) <= PASSWORD_MAX):
                error = "نام کاربری ۳ تا ۳۰ حرف (بدون کاراکتر کنترلی) و رمز ۸ تا ۱۲۸ حرف باشد."
            else:
                try:
                    with get_db() as db:
                        cur = db.execute("INSERT INTO users(username, password_hash) VALUES(?, ?)",
                                         (name, generate_password_hash(password)))
                    return sign_in(cur.lastrowid)
                except sqlite3.IntegrityError:
                    error = "این نام کاربری قبلاً گرفته شده."
        return render_template("auth.html", page_title="ثبت‌نام", signup=True, error=error)

    @app.route("/account/login", methods=["GET", "POST"])
    def login():
        error = None
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            row = None
            if len(password) <= PASSWORD_MAX:
                row = get_db().execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
            if row and check_password_hash(row["password_hash"], password):
                return sign_in(row["id"])
            error = "نام کاربری یا رمز اشتباه است."
        return render_template("auth.html", page_title="ورود", signup=False, error=error)

    @app.post("/account/logout")
    def logout():
        session.clear()
        return redirect(url_for("home"))

    @app.post("/api/lists/<list_type>/<movie_id>")
    def toggle(list_type, movie_id):
        if not g.user:
            abort(401)
        if list_type not in LISTS:
            abort(404)
        db = get_db()
        with db:
            removed = db.execute(
                """DELETE FROM user_movies WHERE user_id = ? AND status = ?
                   AND movie_id = (SELECT id FROM movies WHERE imdb_id = ?)""",
                (g.user["id"], list_type, movie_id)).rowcount
            if not removed:
                m = find_movie(movie_id) or abort(404)
                pk = save_movie(db, m)
                db.execute("""INSERT OR IGNORE INTO user_movies(user_id, movie_id, status, personal_rating)
                              VALUES(?, ?, ?, (SELECT score FROM ratings WHERE user_id = ? AND movie_id = ?))""",
                           (g.user["id"], pk, list_type, g.user["id"], pk))
        return jsonify(user_lists())
