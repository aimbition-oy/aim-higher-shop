"""The world on disk. Personal data has a table of its own, and what is deleted there is overwritten, not just unlinked."""
import json
import sqlite3


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.executescript("""PRAGMA secure_delete = ON; PRAGMA journal_mode = DELETE; PRAGMA synchronous = FULL;
            CREATE TABLE IF NOT EXISTS people (customer INTEGER PRIMARY KEY, details TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS orders (number INTEGER PRIMARY KEY, buyer INTEGER, total INTEGER, placed INTEGER, delivered INTEGER);
            CREATE TABLE IF NOT EXISTS ways (customer INTEGER PRIMARY KEY, way TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS shop (one INTEGER PRIMARY KEY CHECK (one = 1), next INTEGER NOT NULL);
            INSERT OR IGNORE INTO shop VALUES (1, 1);""")

    def load(self):
        world = {"people": [[c, json.loads(d)] for c, d in self.db.execute("SELECT customer, details FROM people ORDER BY customer")],
                 "orders": [dict(zip(("number", "buyer", "total", "placed", "delivered"), r)) for r in self.db.execute("SELECT * FROM orders ORDER BY number DESC")],
                 "next": self.db.execute("SELECT next FROM shop").fetchone()[0]}
        ways = [list(r) for r in self.db.execute("SELECT customer, way FROM ways ORDER BY customer")]
        return {**world, "ways": ways} if ways else world       # nothing chosen by anybody: no `ways`, which the core reads as none

    def save(self, old, new):
        """Write what changed between two worlds, all of it or nothing."""
        was, now = {c: d for c, d in old["people"]}, {c: d for c, d in new["people"]}
        had, has = ({o["number"]: o for o in w["orders"]} for w in (old, new))
        chose, chooses = (dict(w.get("ways", [])) for w in (old, new))
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self.db.executemany("DELETE FROM people WHERE customer = ?", [(c,) for c in was.keys() - now.keys()])
            self.db.executemany("REPLACE INTO people VALUES (?, ?)", [(c, json.dumps(d)) for c, d in now.items() if was.get(c) != d])
            self.db.executemany("DELETE FROM orders WHERE number = ?", [(n,) for n in had.keys() - has.keys()])
            self.db.executemany("REPLACE INTO orders VALUES (:number, :buyer, :total, :placed, :delivered)", [o for n, o in has.items() if had.get(n) != o])
            self.db.executemany("DELETE FROM ways WHERE customer = ?", [(c,) for c in chose.keys() - chooses.keys()])
            self.db.executemany("REPLACE INTO ways VALUES (?, ?)", [(c, x) for c, x in chooses.items() if chose.get(c) != x])
            self.db.execute("UPDATE shop SET next = ?", (new["next"],))
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
