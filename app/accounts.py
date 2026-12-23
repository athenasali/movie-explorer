"""ثبت‌نام، ورود، خروج و فهرست‌های شخصی."""
import secrets, sqlite3
from flask import abort, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from app.db import get_db

LISTS = ("favorites", "watchlist", "watched")

def csrf_token():
    return session.setdefault("csrf", secrets.token_hex(16))

def user_lists():
    lists = {name: [] for name in LISTS}
    if g.user:
        rows = get_db().execute(
            """SELECT um.status, m.imdb_id AS id, m.title, m.year, m.genre, m.poster
               FROM user_movies um JOIN movies m ON m.id = um.movie_id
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
        if request.method == "POST":  # جلوگیری از درخواست جعلی (CSRF)
            sent = request.form.get("csrf") or request.headers.get("X-CSRF-Token", "")
            if not secrets.compare_digest(sent.encode(), session.get("csrf", "").encode() or b"-"):
                abort(400)

    @app.context_processor
    def inject_user():
        return {"user": g.get("user"), "csrf_token": csrf_token, "user_lists": user_lists()
                if g.get("user") else {name: [] for name in LISTS}}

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
            if not 3 <= len(name) <= 30 or len(password) < 8:
                error = "نام کاربری ۳ تا ۳۰ حرف و رمز حداقل ۸ حرف باشد."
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
            row = get_db().execute("SELECT * FROM users WHERE username = ?",
                                   (request.form.get("username", "").strip(),)).fetchone()
            if row and check_password_hash(row["password_hash"], request.form.get("password", "")):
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
                db.execute("""INSERT OR IGNORE INTO movies(imdb_id,title,year,genre,poster,plot,imdb_rating)
                              VALUES(?,?,?,?,?,?,?)""",
                           (m["id"], m["title"], str(m["year"]), m["genre"], m["poster"], m["plot"], m["rating"]))
                db.execute("""INSERT OR IGNORE INTO user_movies(user_id, movie_id, status)
                              SELECT ?, id, ? FROM movies WHERE imdb_id = ?""",
                           (g.user["id"], list_type, movie_id))
        return jsonify(user_lists())
