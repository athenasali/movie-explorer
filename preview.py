import os
import secrets
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for, abort, g

from app import accounts, ratings
from app.db import close_db, get_db, init_db
from app.services import omdb_service as omdb
from app.services.filters import SORTS, apply_filters, read_filters
from app.services.recommendations import recommend, top_genres
from app.services.reports import build_report

env = Path(__file__).with_name(".env")
if env.exists():
    for line in env.read_text(encoding="utf-8-sig").splitlines():
        name, sep, value = line.partition("=")
        if sep and not name.startswith("#"):
            os.environ.setdefault(name.strip(), value.strip())

app = Flask(__name__, template_folder="app/templates", static_folder="app/static")

MOVIES = [
    {"id":"dune-2","title":"Dune: Part Two","year":2024,"genre":"علمی‌تخیلی · ماجراجویی","rating":"8.5","poster":"https://image.tmdb.org/t/p/w500/1pdfLvkbY9ohJlCjQH2CZjjYVvJ.jpg","tag":"انتخاب سردبیر","type":"فیلم","duration":"۱۶۶ دقیقه","director":"Denis Villeneuve","plot":"پل آتریدیس در مسیر سرنوشت خود با مردم فرمن همراه می‌شود و برای آینده آراکیس می‌جنگد."},
    {"id":"poor-things","title":"Poor Things","year":2023,"genre":"درام · فانتزی","rating":"7.8","poster":"https://image.tmdb.org/t/p/w500/kCGlIMHnOm8JPXq3rxmYc6c5wM.jpg","tag":"خاص و متفاوت","type":"فیلم","duration":"۱۴۱ دقیقه","director":"Yorgos Lanthimos","plot":"داستانی خیال‌انگیز درباره زنی جوان که جهان را با نگاهی تازه کشف می‌کند."},
    {"id":"the-batman","title":"The Batman","year":2022,"genre":"جنایی · هیجان‌انگیز","rating":"7.8","poster":"https://image.tmdb.org/t/p/w500/74xTEgt7R36Fpooo50r9T25onhq.jpg","tag":"محبوب کاربران","type":"فیلم","duration":"۱۷۶ دقیقه","director":"Matt Reeves","plot":"بتمن در دومین سال فعالیت خود با معمایی تاریک در گاتهام روبه‌رو می‌شود."},
    {"id":"past-lives","title":"Past Lives","year":2023,"genre":"عاشقانه · درام","rating":"7.8","poster":"https://image.tmdb.org/t/p/w500/k3waqVXSnvCZWfJYNtdamTgTtTA.jpg","tag":"پیشنهاد ویژه","type":"فیلم","duration":"۱۰۵ دقیقه","director":"Celine Song","plot":"دو دوست دوران کودکی پس از سال‌ها دوباره با پرسش‌هایی درباره زندگی و انتخاب روبه‌رو می‌شوند."},
    {"id":"interstellar","title":"Interstellar","year":2014,"genre":"علمی‌تخیلی · درام","rating":"8.7","poster":"https://image.tmdb.org/t/p/w500/gEU2QniE6E77NI6lCU6MlojT5h.jpg","tag":"کلاسیک مدرن","type":"فیلم","duration":"۱۶۹ دقیقه","director":"Christopher Nolan","plot":"گروهی از کاوشگران برای یافتن خانه‌ای تازه برای بشر سفری میان‌ستاره‌ای را آغاز می‌کنند."},
    {"id":"the-bear","title":"The Bear","year":2022,"genre":"درام · کمدی","rating":"8.6","poster":"https://image.tmdb.org/t/p/w500/sHFlbKS3WLqMnp9t2gh ddi.jpg".replace(" ",""),"tag":"سریال منتخب","type":"سریال","duration":"۳ فصل","director":"Christopher Storer","plot":"سرآشپزی جوان برای اداره رستوران خانوادگی به شیکاگو بازمی‌گردد."},
    {"id":"severance","title":"Severance","year":2022,"genre":"معمایی · علمی‌تخیلی","rating":"8.7","poster":"https://image.tmdb.org/t/p/w500/lFf6LLrQjYldcZItzOkGmMMigP7.jpg","tag":"رازآلود","type":"سریال","duration":"۲ فصل","director":"Dan Erickson","plot":"کارمندان شرکتی مرموز خاطرات کاری و زندگی شخصی خود را از هم جدا کرده‌اند."},
    {"id":"whiplash","title":"Whiplash","year":2014,"genre":"درام · موسیقی","rating":"8.5","poster":"https://image.tmdb.org/t/p/w500/7fn624j5lj3xTme2SgiLCeadelh.jpg","tag":"پیشنهاد منتقدان","type":"فیلم","duration":"۱۰۷ دقیقه","director":"Damien Chazelle","plot":"یک نوازنده جوان در مسیر تبدیل‌شدن به بهترین، با مربی سخت‌گیر خود روبه‌رو می‌شود."}
]
GENRES = [
    {"name":"علمی‌تخیلی","symbol":"✧","count":"۱۲۴ عنوان","slug":"sci-fi"},
    {"name":"درام","symbol":"◈","count":"۲۱۸ عنوان","slug":"drama"},
    {"name":"معمایی","symbol":"⌁","count":"۸۶ عنوان","slug":"mystery"},
    {"name":"کمدی","symbol":"☻","count":"۱۵۶ عنوان","slug":"comedy"},
    {"name":"ماجراجویی","symbol":"✦","count":"۹۲ عنوان","slug":"adventure"},
    {"name":"عاشقانه","symbol":"♡","count":"۷۴ عنوان","slug":"romance"},
]

@app.context_processor
def inject_globals():
    return {"site_name":"MovieNight"}

def catalog():
    if omdb.api_key():
        try:
            return omdb.get_catalog() or MOVIES
        except omdb.OMDbError:
            pass
    return MOVIES

def find_movie(movie_id):
    movie = next((m for m in MOVIES if m["id"] == movie_id), None)
    if movie is None and omdb.api_key():
        try:
            movie = omdb.get_title(movie_id)
        except omdb.OMDbError:
            abort(503, "ارتباط با OMDb برقرار نشد. کمی بعد دوباره امتحان کن.")
    return movie

def secret_key():
    path = Path(app.instance_path) / "secret_key"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(secrets.token_hex(32))
    return path.read_text()

app.config.update(SECRET_KEY=secret_key(), DATABASE=str(Path(app.instance_path) / "app.db"),
                  SESSION_COOKIE_SAMESITE="Lax")
app.teardown_appcontext(close_db)
accounts.register(app, find_movie)
ratings.register(app, find_movie)
init_db(app)

@app.get("/")
def home():
    items = catalog()
    interactions = ratings.user_interactions(g.user["id"]) if g.user else []
    personalized_movies = recommend(items, interactions, limit=4)
    favorite_genres = top_genres(interactions)
    return render_template("index.html", popular_movies=items[:12], genres=GENRES,
        personalized_movies=personalized_movies, favorite_genres=favorite_genres,
        personalized=bool(interactions), today_label="نسخه آزمایشی · داده‌های نمایشی")

@app.get("/api/discover")
def discover_suggestions():
    query = request.args.get("q", "").strip()
    if len(query) < 2:
        return {"suggestions": []}
    matches = [m for m in catalog()
               if query.casefold() in str(m.get("title", "")).casefold()]
    return {"suggestions": [
        {"id": m["id"], "title": m["title"], "year": m.get("year", ""),
         "type": m.get("type", "فیلم"), "poster": m.get("poster", "")}
        for m in matches[:6]
    ]}

@app.get("/movies/search")
def search():
    q = request.args.get("q","").strip()
    filters = read_filters(request.args)
    page = max(request.args.get("page", 1, type=int), 1)
    results, error, online, pages = MOVIES if q else catalog(), None, False, 1
    if not omdb.api_key():
        error = "کلید OMDb تنظیم نشده (فایل .env را بررسی کن)."
    if q and omdb.api_key():
        try:
            found, total = omdb.search_titles(q, filters["type"], page)
            results, online, pages = list(found), True, min((total + 9) // 10, 100)
        except omdb.OMDbError as exc:
            error = str(exc)
    if q and not online:
        results = [m for m in results if q.casefold() in (m["title"]+" "+m["genre"]).casefold()]
    return render_template("search.html", movies=apply_filters(results, filters), query=q, filters=filters,
                           genres=sorted(omdb.GENRES_FA.values()), sorts=SORTS,
                           online=online, error=error, page=page, pages=pages)

@app.get("/movies/<movie_id>")
def detail(movie_id):
    movie = find_movie(movie_id) or abort(404)
    similar = [m for m in catalog() if m["id"] != movie_id and any(g in movie["genre"] for g in m["genre"].split(" · "))]
    user_rating = ratings.get_rating(g.user["id"], movie_id) if g.user else None
    return render_template("detail.html", movie=movie, similar=similar[:4], user_rating=user_rating)

@app.get("/movies/recommendations")
def recommendations():
    interactions = ratings.user_interactions(g.user["id"]) if g.user else []
    movies = recommend(catalog(), interactions)
    return render_template("recommendations.html", movies=movies, personalized=bool(interactions),
                           favorite_genres=top_genres(interactions))

@app.get("/lists/<list_type>")
def library(list_type):
    labels = {"favorites":"علاقه‌مندی‌ها","watchlist":"برای تماشای بعدی","watched":"تماشا‌شده‌ها"}
    if list_type not in labels:
        abort(404)
    if not g.user:
        return redirect(url_for("login"))
    return render_template("library.html", list_type=list_type, page_title=labels[list_type])

@app.get("/dashboard/reports")
def reports():
    report = build_report(get_db(), g.user["id"]) if g.user else None
    return render_template("reports.html", report=report)

@app.get("/account/profile")
def profile():
    return render_template("profile.html")

@app.errorhandler(404)
def not_found(error):
    return render_template("not_found.html"), 404

if __name__ == "__main__":
    print("\\nMovieNight preview: http://127.0.0.1:5000\\n")
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
