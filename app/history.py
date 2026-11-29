import sqlite3
import threading
import time
from contextlib import closing

from .config import DATA_DIR

DB_PATH = DATA_DIR / "history.db"
_lock = threading.Lock()


def init_db():
    with _lock, closing(sqlite3.connect(DB_PATH, timeout=10)) as conn:
        with conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS readings (
                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                       topic TEXT NOT NULL,
                       value TEXT,
                       numeric REAL,
                       ts REAL NOT NULL
                   )"""
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_readings_topic_ts ON readings(topic, ts)"
            )


def record(topic, value, ts=None):
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        numeric = None
    with _lock, closing(sqlite3.connect(DB_PATH, timeout=10)) as conn:
        with conn:
            conn.execute(
                "INSERT INTO readings (topic, value, numeric, ts) VALUES (?, ?, ?, ?)",
                (topic, str(value), numeric, ts or time.time()),
            )


def query(topics=None, since=None):
    sql = "SELECT topic, value, numeric, ts FROM readings WHERE 1=1"
    params = []
    if since is not None:
        sql += " AND ts >= ?"
        params.append(since)
    if topics:
        sql += f" AND topic IN ({','.join('?' for _ in topics)})"
        params.extend(topics)
    sql += " ORDER BY ts ASC"
    with _lock, closing(sqlite3.connect(DB_PATH, timeout=10)) as conn:
        return [
            dict(zip(("topic", "value", "numeric", "ts"), row))
            for row in conn.execute(sql, params)
        ]
