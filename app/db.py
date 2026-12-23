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
        get_db().executescript(SCHEMA)
