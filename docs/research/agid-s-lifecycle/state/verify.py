"""Offline AGID-S research. Only synthetic integer slots reach temporary storage."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from itertools import count, product
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier

HERE = Path(__file__).resolve().parent
EXPIRY = 240


def check(ok):
    if not ok:
        raise RuntimeError("state invariant failed")


def setup(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            CREATE TABLE grants (
                issuer INTEGER, slot INTEGER, actor INTEGER, purpose INTEGER,
                expires INTEGER, revoked INTEGER DEFAULT 0, used INTEGER DEFAULT 0,
                PRIMARY KEY (issuer, slot)
            );
            CREATE TABLE receipts (
                issuer INTEGER, slot INTEGER, operation INTEGER,
                PRIMARY KEY (issuer, slot)
            );
        """)
        db.executemany(
            "INSERT INTO grants(issuer,slot,actor,purpose,expires) VALUES(?,1,1,1,?)",
            [(1, EXPIRY), (2, EXPIRY)],
        )


def consume(path, operation, *, issuer=1, actor=1, purpose=1, now=1, fault=None):
    # The caller supplies already authenticated context and an authoritative test clock.
    # ACK is only an internal receipt lookup. No new permission is issued.
    with closing(sqlite3.connect(path, timeout=10)) as db:
        try:
            db.execute("BEGIN IMMEDIATE")
            scope = (issuer, 1, actor, purpose, now)
            key = (issuer, 1, operation)
            predicate = """issuer=? AND slot=? AND actor=? AND purpose=?
                           AND revoked=0 AND expires>?"""
            changed = db.execute(
                "UPDATE grants SET used=1 WHERE used=0 AND " + predicate, scope
            ).rowcount
            if changed != 1:
                valid = db.execute(
                    "SELECT 1 FROM grants WHERE used=1 AND " + predicate, scope
                ).fetchone()
                prior = db.execute(
                    "SELECT 1 FROM receipts WHERE issuer=? AND slot=? AND operation=?", key
                ).fetchone()
                db.rollback()
                return "ACK" if valid and prior else "DENY"
            if fault == "after_update":
                raise TimeoutError
            db.execute("INSERT INTO receipts VALUES(?,?,?)", key)
            if fault == "before_commit":
                raise TimeoutError
            db.commit()
            if fault == "lost_response":
                raise TimeoutError
            return "ALLOW"
        except (TimeoutError, sqlite3.OperationalError):
            db.rollback()
            return "HOLD"


def counts(path):
    with closing(sqlite3.connect(path)) as db:
        return db.execute(
            "SELECT sum(used), (SELECT count(*) FROM receipts) FROM grants"
        ).fetchone()


def revoke(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("UPDATE grants SET revoked=1 WHERE issuer=1 AND slot=1")


def race(path, workers, copies):
    gate = Barrier(workers, timeout=20)

    def request(index):
        # Force the split-read baseline to see the same unused snapshot.
        with closing(sqlite3.connect(path)) as db:
            snapshot = db.execute(
                "SELECT used FROM grants WHERE issuer=1 AND slot=1"
            ).fetchone()
        gate.wait()
        return snapshot == (0,), consume(path, index // copies)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        attempts = list(pool.map(request, range(workers)))
    observed = sum(flag for flag, _ in attempts)
    decisions = [result for _, result in attempts]
    check(observed == workers and counts(path) == (1, 1))
    check(decisions.count("ALLOW") == 1 and decisions.count("ACK") == copies - 1
          and decisions.count("DENY") == workers - copies)
    return dict(workers=workers, copies_per_operation=copies,
                eligible_at_initial_read=observed, allow=decisions.count("ALLOW"),
                ack=decisions.count("ACK"), deny=decisions.count("DENY"))


def shared_authority():
    with TemporaryDirectory(dir=HERE) as folder:
        sequence = count()

        def new_db():
            path = Path(folder) / str(next(sequence))
            setup(path)
            return path

        races = [race(new_db(), n, c) for n in (2, 4, 8, 16) for c in (1, n)]
        retries = {}
        for point in ("after_update", "before_commit", "lost_response"):
            db = new_db()
            first = consume(db, 1, fault=point)
            committed = int(point == "lost_response")
            check(first == "HOLD" and counts(db) == (committed, committed))
            retry = consume(db, 1)
            check(retry == ("ACK" if committed else "ALLOW"))
            check(consume(db, 2) == "DENY" and counts(db) == (1, 1))
            retries[point] = [first, retry]

        db = new_db()
        check(consume(db, 1, actor=2) == consume(db, 1, purpose=2) == "DENY")
        check(consume(db, 1, now=EXPIRY) == "DENY" and counts(db) == (0, 0))
        check(consume(db, 1) == consume(db, 1, issuer=2) == "ALLOW")
        check(consume(db, 1, actor=2) == consume(db, 1, purpose=2) == "DENY")
        check(consume(db, 1, now=EXPIRY) == "DENY" and counts(db) == (2, 2))
        revoke(db)
        check(consume(db, 1) == "DENY" and consume(db, 1, issuer=2) == "ACK")
        db = new_db()
        revoke(db)
        check(consume(db, 1) == "DENY" and counts(db) == (0, 0))

        # Two independent stores start with the very same unspent authorization.
        split = sum(consume(new_db(), i) == "ALLOW" for i in (1, 2))
        check(split == 2)
    return dict(races=races, retries=retries, disconnected_stores_allow=split)


def offline(duration, window):
    # A different one-use authorization for each joint (read, revocation) trial.
    # revocation == EXPIRY is the control: no revocation during validity.
    invalid_open = delayed_valid = held = released = expired = 0
    for t, revocation in product(range(1, duration + 1), range(1, EXPIRY + 1)):
        if t >= EXPIRY:
            expired += 1
        elif t <= window:
            invalid_open += int(t >= revocation)
        else:
            held += 1
            delayed_valid += int(t < revocation)
            released += int(duration + 1 < min(revocation, EXPIRY))

    n = min(duration, EXPIRY - 1)
    m = min(n, window)
    check(2 * invalid_open == m * (m + 1))
    check(2 * delayed_valid == (n - m) * (2 * EXPIRY - n - m - 1))
    check(held == (n - m) * EXPIRY and expired == (duration - n) * EXPIRY)
    check(released == (n - m) * max(0, EXPIRY - duration - 1))
    return dict(disconnected_seconds=duration, cached_seconds=window,
                trials=duration * EXPIRY, expired_denied=expired,
                revoked_allowed=invalid_open, valid_held=delayed_valid,
                held=held, allowed_on_recheck=released, denied_on_recheck=held - released)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    report = dict(authority=shared_authority(), expiry_seconds=EXPIRY,
                  offline=[offline(d, w) for d in (10, 60, 120, 300)
                           for w in (0, 5, 30, 60, 239)])
    result = HERE / "results.json"
    text = json.dumps(report, indent=2) + "\n"
    if args.write:
        result.write_text(text, encoding="utf-8")
    check(result.read_text(encoding="utf-8") == text)
    print("PASS: 8 simultaneous batches, 3 fault points,",
          sum(row["trials"] for row in report["offline"]), "offline trials")


if __name__ == "__main__":
    main()
