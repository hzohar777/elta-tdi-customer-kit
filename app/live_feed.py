"""Reconstructed synthetic live feed, not the unavailable lab poller/functions.

One API process owns the feed. Data is generated locally, not read from S3.
"""
import datetime as dt
import math
import os
import threading

_thread = None
_stop = threading.Event()
_lock = threading.Lock()
_started = None
_error = None


def _run(connect):
    global _error
    tick = 0
    try:
        while not _stop.is_set():
            c = connect()
            try:
                with c:
                    with c.cursor() as q:
                        rows = []
                        for i in range(20):
                            lat = 32.0 + 0.12 * math.sin((tick + i) / 20)
                            lon = 34.8 + 0.12 * math.cos((tick + i) / 20)
                            rows.append((f"LIVE-{i:04d}", dt.datetime.now(dt.timezone.utc),
                                         lat, lon, lon, lat))
                        q.executemany(
                            """INSERT INTO live_tracks(track_id,ts,lat,lon,geog)
                               VALUES (%s,%s,%s,%s,
                                 ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography)""",
                            rows)
                        q.execute("DELETE FROM live_tracks WHERE ts < now() - interval '15 minutes'")
            finally:
                c.close()
            tick += 1
            _stop.wait(2)
    except Exception:
        _error = "Live writer failed; check database, bootstrap and permissions"


def start(connect):
    global _thread, _started, _error
    with _lock:
        if _thread and _thread.is_alive():
            return "Live feed already running"
        _stop.clear()
        _error = None
        _started = dt.datetime.now(dt.timezone.utc).isoformat()
        _thread = threading.Thread(target=_run, args=(connect,), daemon=True)
        _thread.start()
        return "Reconstructed synthetic live feed started"


def stop():
    with _lock:
        _stop.set()
        if _thread:
            _thread.join(timeout=15)
            if _thread.is_alive():
                raise RuntimeError("Live writer still stopping; retry before resetting")
        return "Live feed stopped"


def status():
    return {"pid": os.getpid() if _thread and _thread.is_alive() else None,
            "started_at": _started, "error": _error,
            "implementation": "reconstructed-synthetic-thread"}
