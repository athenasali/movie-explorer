"""دیتابیس SQLite: ساخت جدول‌ها و باز و بسته کردن اتصال."""
import sqlite3
from pathlib import Path
from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY,
  username TEXT NOT NULL UNIQUE COLLATE NOCASE,
  password_hash TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS movies(
  id INTEGER PRIMARY KEY,
  imdb_id TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL,
  year TEXT, genre TEXT, poster TEXT, plot TEXT, imdb_rating TEXT);
CREATE TABLE IF NOT EXISTS user_movies(
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  movie_id INTEGER NOT NULL REFERENCES movies(id),
  status TEXT NOT NULL CHECK(status IN ('favorites','watchlist','watched')),
  personal_rating INTEGER CHECK(personal_rating BETWEEN 1 AND 10),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(user_id, movie_id, status));
CREATE TABLE IF NOT EXISTS ratings(
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  movie_id INTEGER NOT NULL REFERENCES movies(id) ON DELETE CASCADE,
  score INTEGER NOT NULL CHECK(score BETWEEN 1 AND 10),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY(user_id, movie_id));
"""

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

def close_db(_=None):
    db = g.pop("db", None)
    if db:
        db.close()

def init_db(app):
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    with app.app_context():
        db = get_db()
        db.executescript(SCHEMA)
        # انتقال امتیازهای قدیمیِ ذخیره‌شده در user_movies به جدول اختصاصی ratings
        db.execute(
            """INSERT OR IGNORE INTO ratings(user_id, movie_id, score)
               SELECT user_id, movie_id, personal_rating FROM user_movies
               WHERE personal_rating IS NOT NULL""")
        db.commit()

def save_movie(db, movie):
    """ذخیره یا به‌روزرسانی عنوان در جدول movies و برگرداندن کلید داخلی آن."""
    db.execute(
        """INSERT INTO movies(imdb_id, title, year, genre, poster, plot, imdb_rating)
           VALUES(?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(imdb_id) DO UPDATE SET
             title = excluded.title, year = excluded.year, genre = excluded.genre,
             poster = excluded.poster, plot = excluded.plot, imdb_rating = excluded.imdb_rating""",
        (movie["id"], movie["title"], str(movie.get("year", "")), movie.get("genre", ""),
         movie.get("poster", ""), movie.get("plot", ""), str(movie.get("rating", ""))))
    return db.execute("SELECT id FROM movies WHERE imdb_id = ?", (movie["id"],)).fetchone()["id"]
