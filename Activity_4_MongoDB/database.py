"""
Activity 4 - Database connection layer (real MongoDB or in-memory fallback).

Resolution order:
  1. live MongoDB at MONGO_URI (default mongodb://localhost:27017)  -> REAL_MONGODB
  2. `mongomock` in-memory MongoDB emulator                        -> SIMULATED

The chosen mode is recorded in results/mongo_results.json, so reports and the
dashboard always state which engine actually served the queries.

    python3 database.py            # prints the resolved connection
"""

from __future__ import annotations

import os
import time

from pymongo import MongoClient
from pymongo.errors import PyMongoError

try:
    import mongomock
except ImportError:                                    # pragma: no cover
    mongomock = None

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("MONGO_DB_NAME", "hospital_db")
COLLECTION_NAME = "patients"

_state: dict = {"mode": None, "detail": None, "engine": None, "version": None,
                "client": None, "db": None}


def _try_real(uri: str, timeout_ms: int = 1500):
    client = MongoClient(uri, serverSelectionTimeoutMS=timeout_ms,
                         connectTimeoutMS=timeout_ms)
    client.admin.command("ping")                       # raises when unreachable
    info = client.server_info()
    return client, str(info.get("version", "unknown"))


def get_database(force_sim: bool = False):
    """
    Return (database, mode, mode_detail). Cached after the first call.
    """
    if _state["db"] is not None and not (force_sim and _state["mode"] != "SIMULATED"):
        return _state["db"], _state["mode"], _state["detail"]

    if not force_sim:
        try:
            client, version = _try_real(MONGO_URI)
            db = client[DB_NAME]
            _state.update(
                db=db, client=client, mode="REAL_MONGODB",
                engine=f"MongoDB {version}",
                detail=f"Live MongoDB server at {MONGO_URI}",
                version=version,
            )
            return db, _state["mode"], _state["detail"]
        except (PyMongoError, OSError) as exc:
            real_error = f"{type(exc).__name__}: {exc}"

    if mongomock is None:                              # pragma: no cover
        raise RuntimeError("mongod unreachable and mongomock not installed")

    client = mongomock.MongoClient()
    db = client[DB_NAME]
    _state.update(
        db=db, client=client, mode="SIMULATED",
        engine="mongomock (in-memory MongoDB emulator)",
        detail=(
            f"No MongoDB server at {MONGO_URI} ({real_error if not force_sim else 'forced'}); "
            "falling back to the mongomock in-memory emulator that reproduces the "
            "MongoDB wire-level API (insert/find/update/aggregate). NOT a real server."
        ),
        version="mongomock",
    )
    return db, _state["mode"], _state["detail"]


def connection_info() -> dict:
    return {
        "uri": MONGO_URI,
        "database": DB_NAME,
        "mode": _state["mode"],
        "engine": _state["engine"],
        "detail": _state["detail"],
    }


def close() -> None:
    if _state["client"] is not None:
        try:
            _state["client"].close()
        except Exception:                              # pragma: no cover
            pass
        _state["client"] = None
        _state["db"] = None


if __name__ == "__main__":
    started = time.perf_counter()
    _, mode, detail = get_database()
    latency_ms = (time.perf_counter() - started) * 1000
    info = connection_info()
    print(f"mode        : {mode}")
    print(f"engine      : {info['engine']}")
    print(f"uri         : {info['uri']}")
    print(f"database    : {info['database']}")
    print(f"connect time: {latency_ms:.1f} ms")
    print(f"detail      : {detail}")
