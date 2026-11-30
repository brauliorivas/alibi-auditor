import json
import sqlite3
from contextlib import closing

from . import config

SAMPLE = {"id": "A-014", "excuse": "My cat unplugged the router during the meeting."}


def connect():
    return sqlite3.connect(config.DATABASE, timeout=10)


def initialize():
    with closing(connect()) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS cases (
            id TEXT PRIMARY KEY, owner TEXT, excuse TEXT, report TEXT
        )""")


def history(owner):
    with closing(connect()) as db:
        rows = db.execute(
            "SELECT id, excuse FROM cases WHERE owner=? ORDER BY rowid DESC LIMIT 8",
            (owner,),
        ).fetchall()
    return [{"id": case_id, "excuse": excuse} for case_id, excuse in rows] + [SAMPLE]


def save(owner, case):
    with closing(connect()) as db, db:
        db.execute("INSERT INTO cases (id, owner, excuse, report) VALUES (?, ?, ?, ?)",
                   (case["id"], owner, case["excuse"], json.dumps(case)))


def lookup(owner, case_id):
    with closing(connect()) as db:
        row = db.execute("SELECT report FROM cases WHERE owner=? AND id=?",
                         (owner, case_id)).fetchone()
    return json.loads(row[0]) if row else None
