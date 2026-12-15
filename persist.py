"""Keeps the studio's working files alive on a serverless host. Vercel instances come and go and their disk is temporary, so every file the
studio writes (generated pages, releases, pitches, reference images, legal sign-offs, local brand settings, Sheet snapshots) is mirrored into the
`files` table. pull() runs at the start of a request and fetches whatever another instance changed; push() runs at the end and stores what this
request changed. Locally (no DATABASE_URL) both do nothing."""
import hashlib
import threading
import time

import paths
import store

ROOT = paths.ROOT
TREES = ["out", "published", "before", "data/pitch", "data/snippets", "data/sheet", "data/cache", "data/wording", "data/logos", "data/tags"]
SINGLES = ["brands.csv", "data/legal.json"]
SKIP = (".part", ".tmp")
CHECK_EVERY = 2.0

_lock = threading.RLock()
_s = {"version": None, "hashes": {}, "stat": {}, "checked": 0.0}


def enabled():
    return store.USE_PG


def _walk():
    for t in TREES:
        base = ROOT / t
        if base.exists():
            for p in base.rglob("*"):
                if p.is_file() and not p.name.endswith(SKIP):
                    yield p
    for f in SINGLES:
        p = ROOT / f
        if p.exists():
            yield p


def _rel(p):
    return p.relative_to(ROOT).as_posix()


def _sha(data):
    return hashlib.sha1(data).hexdigest()


def _mark_local():
    """Treat everything already on disk (the deployed seed files) as in sync, so only real changes are ever uploaded."""
    for p in _walk():
        st = p.stat()
        _s["hashes"][_rel(p)] = _sha(p.read_bytes())
        _s["stat"][_rel(p)] = (st.st_size, st.st_mtime_ns)


def safe(fn, *a, **k):
    """Run pull or push, but never let a database outage take the studio down: the request is served from the files on disk."""
    try:
        return fn(*a, **k)
    except Exception as ex:
        print(f"persist.{getattr(fn, '__name__', 'sync')} skipped: {type(ex).__name__}: {str(ex)[:200]}")
        return None


def pull(force=False):
    if not enabled():
        return
    with _lock:
        now = time.time()
        if not force and _s["version"] is not None and now - _s["checked"] < CHECK_EVERY:
            return
        rows = store.pg_run(lambda c: c.execute("select value from meta where key='version'").fetchall())
        remote = rows[0]["value"] if rows else "0"
        _s["checked"] = now
        if _s["version"] == remote:
            return
        if _s["version"] is None:
            _mark_local()
        listing = store.pg_run(lambda c: c.execute("select path, sha from files").fetchall())
        for r in listing:
            if _s["hashes"].get(r["path"]) == r["sha"]:
                continue
            row = store.pg_run(lambda c, p=r["path"]: c.execute("select data from files where path=%s", (p,)).fetchone())
            if not row:
                continue
            dest = ROOT / r["path"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(bytes(row["data"]))
            st = dest.stat()
            _s["hashes"][r["path"]] = r["sha"]
            _s["stat"][r["path"]] = (st.st_size, st.st_mtime_ns)
        _s["version"] = remote


def push():
    if not enabled():
        return
    with _lock:
        changed = []
        for p in _walk():
            rel = _rel(p)
            st = p.stat()
            if _s["stat"].get(rel) == (st.st_size, st.st_mtime_ns):
                continue
            data = p.read_bytes()
            _s["stat"][rel] = (st.st_size, st.st_mtime_ns)
            sha = _sha(data)
            if _s["hashes"].get(rel) != sha:
                changed.append((rel, data, sha))
        if not changed:
            return
        now = time.time()

        def write(c):
            for rel, data, sha in changed:
                c.execute("insert into files(path, data, sha, updated) values(%s,%s,%s,%s) on conflict (path) do update set data=excluded.data, sha=excluded.sha, updated=excluded.updated",
                          (rel, data, sha, now))
            return c.execute("insert into meta(key, value) values('version','1') on conflict (key) do update set value=(meta.value::bigint+1)::text returning value").fetchone()["value"]
        version = store.pg_run(write)
        for rel, data, sha in changed:
            _s["hashes"][rel] = sha
        _s["version"] = version


def copy_from_old():
    """One-time catch-up after the move to the second Neon database (15 Dec 2026). The first database still holds everything
    saved before it hit its free quota. Once it accepts connections again, copy every file it has that the new database lacks
    or holds an older copy of, plus the activity log, then mark the copy done so it never runs twice. Safe to call daily."""
    import os
    import psycopg
    from psycopg.rows import dict_row
    old_dsn = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL") or ""
    if not store.USE_PG or not old_dsn or old_dsn == store.DSN:
        return {"ok": False, "reason": "no separate old database"}
    done = store.pg_run(lambda c: c.execute("select value from meta where key='copied_from_old'").fetchall())
    if done:
        return {"ok": True, "already": done[0]["value"]}
    try:
        old = psycopg.connect(old_dsn, autocommit=True, row_factory=dict_row, connect_timeout=10)
    except Exception as ex:
        return {"ok": False, "reason": "old database not reachable yet: " + str(ex).split("\n")[0][:160]}
    try:
        new_rows = {r["path"]: r for r in store.pg_run(lambda c: c.execute("select path, sha, updated from files").fetchall())}
        copied = 0
        for r in old.execute("select path, sha, updated from files").fetchall():
            n = new_rows.get(r["path"])
            if n and (n["sha"] == r["sha"] or (n["updated"] or 0) >= (r["updated"] or 0)):
                continue
            data = old.execute("select data from files where path=%s", (r["path"],)).fetchone()["data"]
            store.pg_run(lambda c, r=r, data=data: c.execute(
                "insert into files(path, data, sha, updated) values(%s,%s,%s,%s) on conflict (path) do update set data=excluded.data, sha=excluded.sha, updated=excluded.updated",
                (r["path"], data, r["sha"], r["updated"])))
            copied += 1
        events = 0
        try:
            first = store.pg_run(lambda c: c.execute("select min(ts) as t from events").fetchone())["t"] or "9999"
            rows = old.execute("select ts, slug, kind, actor, detail from events where ts < %s order by ts", (first,)).fetchall()
            for e in rows:
                store.pg_run(lambda c, e=e: c.execute("insert into events(ts, slug, kind, actor, detail) values(%s,%s,%s,%s,%s)",
                                                      (e["ts"], e["slug"], e["kind"], e["actor"], e["detail"])))
            events = len(rows)
        except Exception:
            pass
        stamp = time.strftime("%Y-%m-%d %H:%M:%S") + f" files={copied} events={events}"

        def finish(c):
            c.execute("insert into meta(key, value) values('copied_from_old', %s) on conflict (key) do update set value=excluded.value", (stamp,))
            c.execute("insert into meta(key, value) values('version','1') on conflict (key) do update set value=(meta.value::bigint+1)::text")
        store.pg_run(finish)
        return {"ok": True, "files": copied, "events": events}
    finally:
        old.close()
