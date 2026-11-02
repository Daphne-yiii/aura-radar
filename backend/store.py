"""Thread-safe JSON persistence for trend items and monthly digests."""
import json
import os
import threading
import time
from datetime import datetime, timezone

from .config import DATA_DIR, STATE_FILE

_lock = threading.RLock()


def _now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _empty_state():
    return {"trends": [], "digests": {}, "last_refresh": None,
            "source_status": {}, "product_boards": {},
            "board_updated_at": {}, "updated_at": _now_iso()}


def load_state():
    with _lock:
        if not os.path.exists(STATE_FILE):
            return _empty_state()
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                state = json.load(f)
            state.setdefault("trends", [])
            state.setdefault("digests", {})
            state.setdefault("source_status", {})
            state.setdefault("product_boards", {})
            state.setdefault("board_updated_at", {})
            return state
        except (json.JSONDecodeError, OSError):
            return _empty_state()


def save_state(state):
    with _lock:
        os.makedirs(DATA_DIR, exist_ok=True)
        state["updated_at"] = _now_iso()
        tmp = STATE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=1)
        os.replace(tmp, STATE_FILE)


def upsert_trends(state, items):
    """Merge new items into state, deduplicating by url / title-hash. Returns count added."""
    with _lock:
        seen_urls = {t.get("url") for t in state["trends"] if t.get("url")}
        seen_titles = {(t.get("title") or "").strip().lower() for t in state["trends"]}
        added = 0
        for it in items:
            key = (it.get("title") or "").strip().lower()
            if it.get("url") in seen_urls or key in seen_titles:
                continue
            state["trends"].append(it)
            seen_urls.add(it.get("url"))
            seen_titles.add(key)
            added += 1
        # keep the newest 1500 items
        state["trends"].sort(key=lambda t: t.get("published") or "", reverse=True)
        state["trends"] = state["trends"][:1500]
        return added


def record_refresh(state, source_status):
    state["last_refresh"] = _now_iso()
    state["source_status"] = source_status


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
