from fastapi import FastAPI, HTTPException
from typing import Any
import sqlite3
from pathlib import Path
import requests

app = FastAPI(title="MovieDB REST (4.0)")

DB_PATH = Path(__file__).with_name("movies.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            year INTEGER,
            actors TEXT
        )
    """)
    conn.commit()
    conn.close()


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def read_root():
    return {"message": "Hello World"}


@app.get("/sum")
def sum_xy(x: int = 0, y: int = 10):
    return x + y


@app.get("/subtract")
def subtract_xy(x: int = 0, y: int = 10):
    return x - y


@app.get("/multiply")
def multiply_xy(x: int = 0, y: int = 10):
    return x * y


@app.get("/geocode")
def geocode(lat: float, lon: float):
    url = "https://nominatim.openstreetmap.org/reverse"
    params = {"format": "jsonv2", "lat": lat, "lon": lon}
    r = requests.get(url, params=params, headers={"User-Agent": "Mozilla/5.0"})
    return r.json()


@app.get("/movies")
def get_movies():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, title, year, actors FROM movies ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.get("/movies/{movie_id}")
def get_single_movie(movie_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, title, year, actors FROM movies WHERE id = ?", (movie_id,))
    row = cur.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Movie not found")
    return dict(row)


@app.post("/movies")
def add_movie(params: dict[str, Any]):
    title = str(params.get("title", "")).strip()
    year = params.get("year", None)
    actors = str(params.get("actors", "")).strip()

    if not title:
        raise HTTPException(status_code=400, detail="Title is required")

    year_val = None
    if year is not None and str(year).isdigit():
        year_val = int(year)

    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO movies(title, year, actors) VALUES (?, ?, ?)",
        (title, year_val, actors),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()

    return {"message": "Movie added successfully", "id": new_id}


@app.put("/movies/{movie_id}")
def update_movie(movie_id: int, params: dict[str, Any]):
    title = str(params.get("title", "")).strip()
    year = params.get("year", None)
    actors = str(params.get("actors", "")).strip()

    if not title:
        raise HTTPException(status_code=400, detail="Title is required")

    year_val = None
    if year is not None and str(year).isdigit():
        year_val = int(year)

    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "UPDATE movies SET title = ?, year = ?, actors = ? WHERE id = ?",
        (title, year_val, actors, movie_id),
    )
    conn.commit()

    if cur.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Movie not found")

    conn.close()
    return {"message": "Movie updated successfully"}


@app.delete("/movies/{movie_id}")
def delete_movie(movie_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM movies WHERE id = ?", (movie_id,))
    conn.commit()

    if cur.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Movie not found")

    conn.close()
    return {"message": "Movie deleted successfully"}


@app.delete("/movies")
def delete_all_movies():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM movies")
    conn.commit()
    deleted = cur.rowcount
    conn.close()
    return {"message": f"Deleted {deleted} movies"}
