"""Permanent local location history (SQLite file history.db next to this script).
Apple keeps reports only ~7 days; everything fetched is saved here so it is never lost.
"""
import os, sqlite3, time

DB_PATH = os.environ.get("TRACKER_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "history.db"))


def _conn():
    c = sqlite3.connect(DB_PATH, timeout=30)
    c.execute("""CREATE TABLE IF NOT EXISTS reports (
                    tag TEXT NOT NULL, time INTEGER NOT NULL,
                    lat REAL NOT NULL, lon REAL NOT NULL, accuracy INTEGER NOT NULL,
                    saved_at INTEGER NOT NULL,
                    PRIMARY KEY (tag, time, lat, lon))""")
    return c


def save(tag, points):
    """Store points; returns how many were new."""
    now = int(time.time())
    with _conn() as c:
        before = c.total_changes
        c.executemany("INSERT OR IGNORE INTO reports VALUES (?,?,?,?,?,?)",
                      [(tag, p["time"], p["lat"], p["lon"], p["accuracy"], now) for p in points])
        return c.total_changes - before


def load(tag, days=None):
    """Newest-first points for a tag; days=None means all history."""
    since = 0 if days is None else int(time.time()) - int(days) * 86400
    with _conn() as c:
        rows = c.execute("SELECT time, lat, lon, accuracy FROM reports WHERE tag=? AND time>=? "
                         "ORDER BY time DESC", (tag, since)).fetchall()
    return [{"time": t, "lat": la, "lon": lo, "accuracy": a} for t, la, lo, a in rows]


def stats():
    with _conn() as c:
        return c.execute("SELECT tag, COUNT(*), MIN(time), MAX(time) FROM reports GROUP BY tag").fetchall()
