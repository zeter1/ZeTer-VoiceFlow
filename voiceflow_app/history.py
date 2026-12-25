"""Opt-in local text history. No audio, no window titles and no database when off."""

from __future__ import annotations

import sqlite3
import time
from contextlib import closing
from pathlib import Path
from .config import SETTINGS_DIR


class History:
    def __init__(self, path: Path = SETTINGS_DIR / "history.sqlite3"):
        self.path = path

    def _open(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=0.25)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA secure_delete=ON")
        db.execute("""CREATE TABLE IF NOT EXISTS dictations (
            id INTEGER PRIMARY KEY AUTOINCREMENT, created INTEGER NOT NULL,
            duration INTEGER NOT NULL, app TEXT NOT NULL, mode TEXT NOT NULL,
            raw TEXT NOT NULL, text TEXT NOT NULL, expiry INTEGER)""")
        return db

    @staticmethod
    def _expire(db, days, now):
        if days > 0:
            db.execute(
                "UPDATE dictations SET expiry=created+? WHERE expiry IS NULL OR expiry>created+?",
                (days * 86400, days * 86400),
            )
        db.execute("DELETE FROM dictations WHERE expiry IS NOT NULL AND expiry<=?", (now,))

    def store(self, days, raw, text, duration, app, mode):
        if days == 0 or not (text.strip() or raw.strip()):
            return
        now = int(time.time())
        with closing(self._open()) as db, db:
            self._expire(db, days, now)
            db.execute(
                "INSERT INTO dictations(created,duration,app,mode,raw,text,expiry) VALUES (?,?,?,?,?,?,?)",
                (now, int(duration), app, mode, raw, text, now + days * 86400 if days > 0 else None),
            )

    def records(self, days, query="", offset=0):
        if not self.path.exists():
            return []
        with closing(self._open()) as db, db:
            self._expire(db, days, int(time.time()))
            db.create_function("fold", 1, str.casefold)
            rows = db.execute(
                """SELECT id, created, duration, app, mode, substr(text,1,160) AS preview
                FROM dictations WHERE instr(fold(text),?) OR instr(fold(raw),?) OR instr(fold(app),?)
                ORDER BY id DESC LIMIT 51 OFFSET ?""",
                (query.casefold(),) * 3 + (offset,),
            )
            return [dict(row) for row in rows]

    def read(self, record_id):
        with closing(self._open()) as db, db:
            row = db.execute(
                "SELECT raw,text FROM dictations WHERE id=? AND (expiry IS NULL OR expiry>?)",
                (record_id, int(time.time())),
            ).fetchone()
            if not row:
                raise ValueError("Missing history entry")
            return row["raw"], row["text"]

    def delete(self, record_id):
        with closing(self._open()) as db, db:
            db.execute("DELETE FROM dictations WHERE id=?", (record_id,))
