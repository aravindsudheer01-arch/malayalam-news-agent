# digest/store.py
import sqlite3
import hashlib
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "digest_store.sqlite"

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
  id TEXT PRIMARY KEY,
  title TEXT,
  url TEXT,
  published_at TEXT,
  text_ml TEXT,
  text_en TEXT,
  summary_en TEXT,
  sent INTEGER DEFAULT 0
);
"""

def connect():
    """Open the SQLite database and ensure schema exists."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute(SCHEMA)
    return conn

def hash_id(url: str) -> str:
    """Deterministic unique ID from URL."""
    return hashlib.sha256(url.encode("utf-8")).hexdigest()

def save_articles(items):
    """Insert new articles; ignore duplicates by ID."""
    conn = connect()
    for it in items:
        conn.execute(
            "INSERT OR IGNORE INTO articles (id, title, url, published_at, text_ml) VALUES (?, ?, ?, ?, ?)",
            (hash_id(it["url"]), it["title"], it["url"], it.get("published_at"), it["text_ml"]),
        )
    conn.commit()
    conn.close()

def get_unsent_articles(limit=10, *, urls=None, exclude_ids=()):
    """Select pending articles from this topic's fetched URLs only."""
    if urls is not None and not urls:
        return []
    query = "SELECT id, title, url, text_ml FROM articles WHERE sent=0"
    params = []
    if urls is not None:
        query += " AND url IN (" + ",".join("?" for _ in urls) + ")"
        params.extend(urls)
    if exclude_ids:
        query += " AND id NOT IN (" + ",".join("?" for _ in exclude_ids) + ")"
        params.extend(exclude_ids)
    query += " ORDER BY published_at DESC, rowid DESC LIMIT ?"
    params.append(limit)
    conn = connect()
    try:
        rows = conn.execute(query, params).fetchall()
    finally:
        conn.close()
    return [{"id": r[0], "title": r[1], "url": r[2], "text_ml": r[3]} for r in rows]


def mark_as_sent(ids):
    """Mark given article IDs as sent."""
    conn = connect()
    cur = conn.cursor()
    for i in ids:
        cur.execute("UPDATE articles SET sent=1 WHERE id=?", (i,))
    conn.commit()
    conn.close()
