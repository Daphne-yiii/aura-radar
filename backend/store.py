"""SQLite-backed persistence facade with thread-safe access and legacy migration."""
import copy
import json
import os
import threading
from datetime import datetime, timezone

from . import database, products
from .config import DATA_DIR, STATE_FILE

_lock = threading.RLock()
_migrated_for_path = None


def _now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ensure_ready():
    global _migrated_for_path
    cur_path = str(database.db_path())
    if _migrated_for_path == cur_path:
        return
    with _lock:
        if _migrated_for_path == cur_path:
            return
        database.migrate_if_empty(STATE_FILE, products.BOARDS)
        _migrated_for_path = cur_path


def load_state():
    _ensure_ready()
    return database.load_full_state(static_boards=products.BOARDS)


def save_state(state):
    """Persist metadata, digests, and active-quarter boards to `radar.sqlite3`."""
    _ensure_ready()
    active_q = database.current_quarter()
    with _lock:
        with database.connect() as conn:
            for month, payload in (state.get("digests") or {}).items():
                conn.execute(
                    """
                    INSERT INTO digests (month, payload_json, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(month) DO UPDATE SET
                        payload_json = excluded.payload_json,
                        updated_at = excluded.updated_at
                    """,
                    (month, json.dumps(payload, ensure_ascii=False), _now_iso()),
                )
            if state.get("product_boards", {}).get(active_q):
                database.upsert_quarter_products(conn, state["product_boards"][active_q], active_q)
            if state.get("last_refresh"):
                database._set_meta(conn, "last_refresh", str(state["last_refresh"]))
            if state.get("source_status") is not None:
                database._set_meta(conn, "source_status", state["source_status"])
            if state.get("board_updated_at") is not None:
                database._set_meta(conn, "board_updated_at", state["board_updated_at"])
            database._set_meta(conn, "updated_at", _now_iso())


def upsert_trends(state, items, run_id=0, allow_historical_seed=False):
    """Merge current-quarter items into SQLite without altering past quarters."""
    _ensure_ready()
    active_q = database.current_quarter()
    with _lock:
        with database.connect() as conn:
            added, _updated = database.upsert_quarter_trends(
                conn,
                items,
                active_quarter=active_q,
                run_id=run_id,
                allow_historical_seed=allow_historical_seed,
            )
    refreshed = load_state()
    state["trends"] = refreshed["trends"]
    return added


def record_refresh(state, source_status):
    _ensure_ready()
    ts = _now_iso()
    state["last_refresh"] = ts
    state["source_status"] = source_status
    with _lock:
        with database.connect() as conn:
            database._set_meta(conn, "last_refresh", ts)
            database._set_meta(conn, "source_status", source_status)


def get_digest(state, month):
    return state["digests"].get(month)


def set_digest(state, month, digest):
    state["digests"][month] = digest


def months_available(state):
    """Sorted desc list of YYYY-MM strings present in the trend data."""
    months = set()
    for t in state["trends"]:
        p = t.get("published") or ""
        if len(p) >= 7:
            months.add(p[:7])
    return sorted(months, reverse=True)
