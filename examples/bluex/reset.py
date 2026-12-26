"""Leaves a fresh copy of the database: python reset.py <file>"""

import sqlite3
import sys
from pathlib import Path

target = Path(sys.argv[1])
target.parent.mkdir(exist_ok=True)
with sqlite3.connect(target) as db:
    for table in ("posts", "users"):
        db.execute(f"DROP TABLE IF EXISTS {table}")
    db.execute("DELETE FROM sqlite_sequence") if db.execute(
        "SELECT 1 FROM sqlite_master WHERE name = 'sqlite_sequence'"
    ).fetchone() else None
    db.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
