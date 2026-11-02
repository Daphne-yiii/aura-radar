"""Refresh product_boards snapshot in state.json with the now-English
products.py source data. Snapshots each historical quarter so the past
quarter views also show the translated strings."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from backend.config import STATE_FILE
from backend import products, store

state = json.load(open(STATE_FILE, encoding="utf-8"))
boards = state.setdefault("product_boards", {})
stamps = state.setdefault("board_updated_at", {})

# All known quarters from BOARDS source
for q in list(products.BOARDS.keys()):
    board = products.build_board(q, state["trends"], state)
    boards[q] = board
    from datetime import datetime, timezone
    stamps[q] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    print(f"rebuilt board {q}: {len(board)} rows")

# Current quarter
cur = products.current_quarter()
boards[cur] = products.build_board(cur, state["trends"], state)
from datetime import datetime, timezone
stamps[cur] = datetime.now(timezone.utc).isoformat(timespec="seconds")
print(f"rebuilt board {cur}: {len(boards[cur])} rows")

store.save_state(state)
print(f"saved {STATE_FILE}")

# verify
import re
text = json.dumps(state, ensure_ascii=False)
cjk = sum(1 for ch in text if "一" <= ch <= "鿿")
print(f"chinese chars left in state.json: {cjk}")