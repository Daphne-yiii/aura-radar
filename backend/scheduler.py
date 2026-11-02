"""Background scheduler: periodic refresh + monthly digest + quarterly board."""
import threading
import time
from datetime import datetime, timezone

from . import products, store
from .config import MONTHLY_DIGEST_DAY, REFRESH_INTERVAL_HOURS
from .digest import build_digest, previous_month

_started = False
_lock = threading.Lock()


def _ensure_last_month_digest(state):
    """On/after MONTHLY_DIGEST_DAY, roll up the previous month if not done."""
    now = datetime.now(timezone.utc)
    if now.day < MONTHLY_DIGEST_DAY:
        return
    prev = previous_month(now.strftime("%Y-%m"))
    if not state["digests"].get(prev):
        d = build_digest(prev, state["trends"])
        if d:
            state["digests"][prev] = d
            store.save_state(state)


def _ensure_quarter_board(state):
    """Keep the live Top-10 board fresh; snapshot it when the quarter rolls over."""
    quarter = products.current_quarter()
    boards = state.setdefault("product_boards", {})
    stamps = state.setdefault("board_updated_at", {})
    prev = sorted(boards, reverse=True)
    if prev and prev[0] != quarter:
        # New quarter started — freeze the closing board, then start a new one.
        boards[prev[0]] = products.build_board(prev[0], state["trends"], state)
    boards[quarter] = products.build_board(quarter, state["trends"], state)
    stamps[quarter] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    store.save_state(state)


def _loop():
    from .sources import refresh
    while True:
        try:
            refresh()
        except Exception:
            pass
        try:
            state = store.load_state()
            month = datetime.now(timezone.utc).strftime("%Y-%m")
            d = build_digest(month, state["trends"])
            if d:
                state["digests"][month] = d
                store.save_state(state)
            _ensure_last_month_digest(state)
        except Exception:
            pass
        try:
            _ensure_quarter_board(store.load_state())
        except Exception:
            pass
        time.sleep(max(REFRESH_INTERVAL_HOURS, 1) * 3600)


def start():
    global _started
    with _lock:
        if _started:
            return
        _started = True
    t = threading.Thread(target=_loop, daemon=True, name="aura-scheduler")
    t.start()
