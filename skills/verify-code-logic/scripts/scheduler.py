"""A single writer alternates durable enumeration slices and isolated product batches."""

from __future__ import annotations

import json
import os
import sqlite3
import time
from collections import deque
from contextlib import contextmanager
from datetime import datetime, timezone

from catalog import local, save
from flow import FAILURES
from languages import YieldCounts
from measure import dispatch_one, refine
from mutants import measure
from proofs import certify
from paths import get, hits, languages, meta, pass_seeds, quantum, save_task


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


@contextmanager
def writer(work):
    """The OS releases this separate SQLite lock even after a killed process."""
    work.mkdir(parents=True, exist_ok=True)
    lock = sqlite3.connect(local(work, "writer.sqlite3"), timeout=0)
    try:
        try:
            lock.execute("begin exclusive")
        except sqlite3.OperationalError as e:
            raise ValueError("已有全案執行器，請用 coverage 查詢或 pause 暫停") from e
        yield
    finally:
        lock.close()


def running(work):
    lock = local(work, "writer.sqlite3")
    if not lock.is_file():
        return False
    db = sqlite3.connect(lock.as_uri() + "?mode=ro", uri=True, timeout=0)
    try:
        db.execute("pragma schema_version").fetchone()
        return False
    except sqlite3.OperationalError as e:
        if e.sqlite_errorcode == sqlite3.SQLITE_BUSY:
            return True
        raise
    finally:
        db.close()


def snapshot(db, path, hotspots=False):
    pending, total = db.execute("select count(*)-coalesce(sum(done),0),count(*) from task").fetchone()
    waiting, actual, recorded = db.execute(
        """select count(*) filter(where record is null),
           count(*) filter(where json_type(record,'$.actual') is not null),
           count(*) filter(where record is not null and json_type(record,'$.indirect') is null)
           from sample"""
    ).fetchone()
    result = dict(
        pending=pending,
        functions_total=total,
        waiting=waiting,
        observed=actual,
        processed=recorded,
        database=str(path),
        database_bytes=path.stat().st_size,
        **get(db, "progress"),
    )
    if hotspots:
        result["hotspots"] = [
            dict(
                id=k,
                path=p,
                line=line,
                name=name,
                seconds=round(seconds, 3),
                slices=slices,
                done=bool(done),
                candidates=counts and json.loads(counts),
                probes=frontier,
            )
            for k, p, line, name, seconds, slices, done, counts, frontier in db.execute(
                """select id,json_extract(doc,'$.path'),json_extract(doc,'$.line'),json_extract(doc,'$.name'),
                   json_extract(doc,'$.seconds'),json_extract(doc,'$.slices'),done,
                   json_extract(doc,'$.candidates'),json_extract(doc,'$.frontier')
                   from task where json_extract(doc,'$.slices')>0 order by 5 desc,6 desc,id limit 15"""
            )
        ]
    return result


class Control:
    def __init__(self, target, lease, budget, funcs, db):
        self.target, self.lease = target, lease
        self.budget, self.funcs = budget, funcs
        self.flag = local(target, "pause-" + lease)
        self.progress = get(db, "progress")
        self.phase = None
        self.began = 0
        self.checked = 0
        self.cancel = False

    def stopping(self):
        if time.monotonic() - self.checked > 0.05:
            self.checked = time.monotonic()
            self.cancel = self.cancel or self.flag.exists()
        return self.budget == 0 or self.cancel

    def location(self, key):
        f = self.funcs[key]
        return dict(id=key, path=f["path"], name=f["name"], line=f["line"])

    def start(self, phase, key=None, **extra):
        self.phase, self.key = phase, key
        self.began = self.heartbeat = time.monotonic()
        self.current = dict(
            lease=self.lease,
            phase=phase,
            started=now(),
            pid=os.getpid(),
            current=self.location(key) if key else None,
            **extra,
        )
        save(self.target / "current.json", self.current)

    def monitor(self, key, stack):
        when = time.monotonic()
        if when - self.heartbeat > 0.25:
            self.heartbeat = when
            self.current.update(
                evaluating=self.location(key), call_chain=[self.location(k) for k, _, _ in stack]
            )
            save(self.target / "current.json", self.current)
        if when - self.began >= self.slice_seconds or self.stopping():
            raise YieldCounts

    def commit(self, db):
        self.progress.update(
            last_commit=now(),
            last_phase=self.phase,
            last_function=self.key,
            batches=self.progress["batches"] + 1,
        )
        meta(db, "progress", self.progress)
        db.commit()
        self.budget -= 1


def next_batch(db, last):
    available = list(db.execute("select lang,count(*) from sample where record is null group by lang"))
    if not available:
        return None
    lang, count = min(available, key=lambda x: (x[0] <= last, x[0]))
    return lang, count


def product_size(opts, language):
    """Reserve time for container startup, imports and result transfer."""
    size = opts["batch_size"]
    seconds = opts.get("case_timeout", 0)
    if language == "py" and seconds and seconds * size > opts["timeout"] * 0.7:
        size = max(1, int(opts["timeout"] * 0.7 / seconds))
    return size


def run(ctx, db, z, control):
    _, _, funcs, opts = ctx
    control.slice_seconds = opts["slice_seconds"]
    lang = languages(db, opts, control.monitor)
    queue = deque(k for (k,) in db.execute("select id from task where done=0 order by rowid"))
    p = control.progress
    if p.get("next") in queue:
        queue.rotate(-queue.index(p["next"]))
    while True:
        if control.stopping():
            return False
        if not queue and not p.get("propagated"):
            control.start("propagate")
            pass_seeds(db, funcs, opts)
            p["propagated"] = True
            control.commit(db)
            continue
        ready = next_batch(db, p.get("last_language", ""))
        size = product_size(opts, ready[0]) if ready else opts["batch_size"]
        # Coalesce tiny functions into language batches. A heavy slice yields to
        # already available observations even when the product batch is not full.
        # For explicitly large batches, amortize replica creation over more
        # small entries. Keep the first return and heavy-slice priorities.
        coalesce = max(32, min(128, size // 8))
        if ready and (
            not queue
            or (
                p.get("last_phase") != "product"
                and (
                    not p.get("last_language")
                    or ready[1] >= size
                    or p.get("since_run", 0) >= coalesce
                    or p.get("yield_to_product")
                )
            )
        ):
            language = ready[0]
            batch = db.execute(
                """select key,args from sample where lang=? and record is null
                   order by row_number() over(partition by fn order by rowid),rowid limit ?""",
                (language, size),
            ).fetchall()
            ids = list(dict.fromkeys(k.split("/")[0] for k, _ in batch))
            control.start("product", language=language, functions=ids, cases=len(batch))
            rows = dispatch_one(ctx, db, language, batch)
            if any("actual" in r for r in rows.values()):
                p.setdefault("first_return", now())
            p.update(last_language=language, since_run=0, yield_to_product=False)
            control.commit(db)
        elif queue:
            key = queue.popleft()
            f = funcs[key]
            control.start("enumerate", key, frontier=f.get("frontier", 0))
            try:
                done = quantum(db, f, lang, z, opts, control.stopping)
            except (*FAILURES, ArithmeticError, RuntimeError) as e:
                f["gaps"].append("enumeration: " + str(e)[:200])
                f["incomplete"] = True
                done = True
            f["seconds"] = f.get("seconds", 0) + time.monotonic() - control.began
            f["slices"] = f.get("slices", 0) + 1
            f["gaps"] = list(dict.fromkeys(f["gaps"]))
            save_task(db, f, done)
            if not done:
                queue.append(key)
            p.update(
                next=queue[0] if queue else None,
                since_run=p.get("since_run", 0) + 1,
                yield_to_product=not done,
            )
            control.commit(db)
        elif not p.get("refined"):
            control.start("refine")
            hits(db, funcs, lang)
            p["refined"] = not refine(db, funcs, opts)
            control.commit(db)
        else:
            return certify(ctx, db, z, control) and measure(ctx, db, control, z)
