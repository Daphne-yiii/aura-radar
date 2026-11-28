"""SQLite database persistence layer (`radar.sqlite3`) for Aura Radar.

Stores crawled trend signals, quarter-locked retail product snapshots, monthly
digests, and per-refresh run statistics. Historical quarters remain immutable
on refresh; only the active calendar quarter is updated and re-aggregated.
"""
import json
import os
import re
import sqlite3
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .config import DATA_DIR

_SAFE_QUARTER_RE = re.compile(r"^(\d{4})-Q([1-4])$")


def db_path() -> Path:
    """Resolve SQLite path (env override > frozen AppData > workspace data/)."""
    configured = os.getenv("AURA_RADAR_DB")
    if configured:
        return Path(configured)
    folder = Path(DATA_DIR)
    if getattr(sys, "frozen", False):
        folder = Path(os.getenv("LOCALAPPDATA") or Path.home() / ".local" / "share") / "AuraRadar"
        folder.mkdir(parents=True, exist_ok=True)
    else:
        folder.mkdir(parents=True, exist_ok=True)
    return folder / "radar.sqlite3"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def current_quarter(now=None) -> str:
    now = now or datetime.now(timezone.utc)
    return f"{now.year}-Q{(now.month - 1) // 3 + 1}"


def quarter_of(published: str | None, default_quarter: str | None = None) -> str:
    """Map an ISO timestamp/date string to 'YYYY-Qn', falling back to default."""
    default_q = default_quarter or current_quarter()
    raw = (published or "").strip()
    if len(raw) >= 7 and raw[:4].isdigit() and raw[5:7].isdigit():
        year = int(raw[:4])
        month = int(raw[5:7])
        if 1 <= month <= 12:
            return f"{year}-Q{(month - 1) // 3 + 1}"
    return default_q


@contextmanager
def connect():
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=15)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        _init_schema(conn)
        with conn:
            yield conn
    finally:
        conn.close()


def _init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS trends (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            summary TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL,
            tier TEXT NOT NULL DEFAULT 'live',
            url TEXT NOT NULL DEFAULT '',
            published TEXT NOT NULL DEFAULT '',
            quarter TEXT NOT NULL DEFAULT '',
            categories_json TEXT NOT NULL DEFAULT '[]',
            regions_json TEXT NOT NULL DEFAULT '[]',
            keywords_json TEXT NOT NULL DEFAULT '[]',
            evidence_json TEXT NOT NULL DEFAULT '{}',
            heat INTEGER NOT NULL DEFAULT 50,
            has_image INTEGER NOT NULL DEFAULT 0,
            first_seen_at TEXT NOT NULL DEFAULT '',
            last_seen_at TEXT NOT NULL DEFAULT '',
            refresh_run_id INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_trends_quarter ON trends(quarter);
        CREATE INDEX IF NOT EXISTS idx_trends_source ON trends(source);
        CREATE INDEX IF NOT EXISTS idx_trends_heat ON trends(heat DESC);

        CREATE TABLE IF NOT EXISTS quarterly_products (
            id TEXT PRIMARY KEY,
            quarter TEXT NOT NULL,
            brand TEXT NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            market TEXT NOT NULL DEFAULT 'Global',
            price TEXT NOT NULL DEFAULT '',
            currency TEXT NOT NULL DEFAULT 'USD',
            rating REAL NOT NULL DEFAULT 4.5,
            reviews INTEGER NOT NULL DEFAULT 0,
            sales_index REAL NOT NULL DEFAULT 70,
            momentum REAL NOT NULL DEFAULT 10.0,
            retailers_json TEXT NOT NULL DEFAULT '[]',
            image TEXT NOT NULL DEFAULT '',
            image_source TEXT NOT NULL DEFAULT '',
            query TEXT NOT NULL DEFAULT '',
            highlights_json TEXT NOT NULL DEFAULT '[]',
            review TEXT NOT NULL DEFAULT '',
            review_source TEXT NOT NULL DEFAULT '',
            source_url TEXT NOT NULL DEFAULT '',
            data_origin TEXT NOT NULL DEFAULT 'crawled',
            updated_at TEXT NOT NULL DEFAULT '',
            refresh_run_id INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_qprod_quarter ON quarterly_products(quarter);
        CREATE INDEX IF NOT EXISTS idx_qprod_cat ON quarterly_products(category);

        CREATE TABLE IF NOT EXISTS digests (
            month TEXT PRIMARY KEY,
            payload_json TEXT NOT NULL,
            updated_at TEXT NOT NULL DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS refresh_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            started_at TEXT NOT NULL,
            finished_at TEXT NOT NULL,
            quarter TEXT NOT NULL,
            trends_before INTEGER NOT NULL DEFAULT 0,
            trends_added INTEGER NOT NULL DEFAULT 0,
            trends_updated INTEGER NOT NULL DEFAULT 0,
            trends_total INTEGER NOT NULL DEFAULT 0,
            quarter_trends_count INTEGER NOT NULL DEFAULT 0,
            products_before INTEGER NOT NULL DEFAULT 0,
            products_added INTEGER NOT NULL DEFAULT 0,
            products_updated INTEGER NOT NULL DEFAULT 0,
            quarter_products_count INTEGER NOT NULL DEFAULT 0,
            category_counts_json TEXT NOT NULL DEFAULT '{}',
            source_status_json TEXT NOT NULL DEFAULT '{}'
        );

        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """
    )


def _trend_to_row(item: dict, active_q: str | None = None, stamp: str | None = None, run_id: int = 0) -> tuple:
    ev = item.get("evidence") or {}
    has_img = 1 if ev.get("product_image") else 0
    pub = (item.get("published") or "")[:19]
    q = item.get("quarter") or quarter_of(pub, active_q)
    ts = stamp or now_iso()
    return (
        item["id"],
        (item.get("title") or "").strip(),
        (item.get("summary") or "").strip()[:400],
        item.get("source") or "Live",
        item.get("tier") or "live",
        item.get("url") or "",
        pub,
        q,
        json.dumps(item.get("categories") or ["skincare"], ensure_ascii=False),
        json.dumps(item.get("regions") or ["GLOBAL"], ensure_ascii=False),
        json.dumps(item.get("keywords") or [], ensure_ascii=False),
        json.dumps(ev, ensure_ascii=False),
        int(item.get("heat") or 50),
        has_img,
        item.get("first_seen_at") or ts,
        item.get("last_seen_at") or ts,
        int(item.get("refresh_run_id") or run_id),
    )


def _row_to_trend(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "summary": row["summary"],
        "source": row["source"],
        "tier": row["tier"],
        "url": row["url"],
        "published": row["published"],
        "quarter": row["quarter"],
        "categories": json.loads(row["categories_json"] or "[]"),
        "regions": json.loads(row["regions_json"] or "[]"),
        "keywords": json.loads(row["keywords_json"] or "[]"),
        "evidence": json.loads(row["evidence_json"] or "{}"),
        "heat": row["heat"],
        "first_seen_at": row["first_seen_at"],
        "last_seen_at": row["last_seen_at"],
        "refresh_run_id": row["refresh_run_id"],
    }


def product_row_id(quarter: str, brand: str, name: str, category: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", f"{brand}-{name}-{category}".lower()).strip("-")
    return f"{quarter}::{slug[:140]}"


def _product_to_row(p: dict, quarter: str, stamp: str | None = None, run_id: int = 0) -> tuple:
    ts = stamp or now_iso()
    pid = p.get("id") or product_row_id(quarter, p.get("brand", ""), p.get("name", ""), p.get("category", "skincare"))
    return (
        pid,
        quarter,
        (p.get("brand") or "Unknown").strip(),
        (p.get("name") or "Untitled").strip(),
        (p.get("category") or "skincare").strip(),
        (p.get("market") or "Global").strip(),
        str(p.get("price") or "$24"),
        (p.get("currency") or "USD").strip(),
        float(p.get("rating") or 4.5),
        int(p.get("reviews") or 0),
        float(p.get("index") or p.get("sales_index") or 70),
        float(p.get("momentum") or 10.0),
        json.dumps(p.get("retailers") or ["sephora", "amazon"], ensure_ascii=False),
        p.get("image") or "",
        p.get("image_source") or "",
        p.get("query") or f"{p.get('brand', '')} {p.get('name', '')}".strip(),
        json.dumps(p.get("highlights") or [], ensure_ascii=False),
        p.get("review") or "",
        p.get("review_source") or "",
        p.get("source_url") or "",
        p.get("data_origin") or "crawled",
        p.get("updated_at") or ts,
        int(p.get("refresh_run_id") or run_id),
    )


def _row_to_product(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "quarter": row["quarter"],
        "brand": row["brand"],
        "name": row["name"],
        "category": row["category"],
        "market": row["market"],
        "price": row["price"],
        "currency": row["currency"],
        "rating": row["rating"],
        "reviews": row["reviews"],
        "index": round(float(row["sales_index"]), 1) if row["sales_index"] % 1 else int(row["sales_index"]),
        "momentum": round(float(row["momentum"]), 1),
        "retailers": json.loads(row["retailers_json"] or "[]"),
        "image": row["image"],
        "image_source": row["image_source"],
        "query": row["query"],
        "highlights": json.loads(row["highlights_json"] or "[]"),
        "review": row["review"],
        "review_source": row["review_source"],
        "source_url": row["source_url"],
        "data_origin": row["data_origin"],
        "updated_at": row["updated_at"],
    }


def _set_meta(conn: sqlite3.Connection, key: str, value) -> None:
    payload = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    conn.execute(
        "INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, payload),
    )


def _get_meta(conn: sqlite3.Connection, key: str, default=None):
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    if row is None:
        return default
    raw = row["value"]
    if isinstance(default, str) or default is None and not raw.startswith(("{", "[")):
        return raw
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return raw


def migrate_if_empty(legacy_state_file: str | Path, static_boards: dict) -> None:
    """Seed SQLite once from legacy state.json and static historical BOARDS."""
    with connect() as conn:
        trend_count = conn.execute("SELECT COUNT(*) FROM trends").fetchone()[0]
        if trend_count == 0 and legacy_state_file and os.path.exists(legacy_state_file):
            try:
                legacy = json.loads(Path(legacy_state_file).read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                legacy = {}
            stamp = now_iso()
            for item in legacy.get("trends", []):
                if not item.get("id") or not item.get("title"):
                    continue
                conn.execute(
                    """
                    INSERT OR IGNORE INTO trends (
                        id, title, summary, source, tier, url, published, quarter,
                        categories_json, regions_json, keywords_json, evidence_json,
                        heat, has_image, first_seen_at, last_seen_at, refresh_run_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    _trend_to_row(item, stamp=stamp),
                )
            for month, payload in (legacy.get("digests") or {}).items():
                conn.execute(
                    "INSERT OR IGNORE INTO digests (month, payload_json, updated_at) VALUES (?, ?, ?)",
                    (month, json.dumps(payload, ensure_ascii=False), stamp),
                )
            for k in ("last_refresh", "updated_at"):
                if legacy.get(k):
                    _set_meta(conn, k, str(legacy[k]))
            for k in ("source_status", "board_updated_at"):
                if legacy.get(k) is not None:
                    _set_meta(conn, k, legacy[k])

        prod_count = conn.execute("SELECT COUNT(*) FROM quarterly_products").fetchone()[0]
        if prod_count == 0 and static_boards:
            stamp = now_iso()
            for q, rows in static_boards.items():
                for row in rows:
                    r = dict(row, data_origin=row.get("data_origin") or "curated")
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO quarterly_products (
                            id, quarter, brand, name, category, market, price, currency,
                            rating, reviews, sales_index, momentum, retailers_json, image,
                            image_source, query, highlights_json, review, review_source,
                            source_url, data_origin, updated_at, refresh_run_id
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        _product_to_row(r, q, stamp=stamp),
                    )


def upsert_quarter_trends(conn: sqlite3.Connection, items: list[dict], active_quarter: str,
                          run_id: int = 0, allow_historical_seed: bool = False) -> tuple[int, int]:
    """Upsert trends respecting strict quarter lock.

    Historical quarters (`quarter != active_quarter`) are frozen and never
    modified by a refresh (unless seeding curated archives on an empty DB).
    """
    stamp = now_iso()
    added = 0
    updated = 0
    existing = {
        row["id"]: (row["quarter"], row["url"], row["title"].strip().lower())
        for row in conn.execute("SELECT id, quarter, url, title FROM trends")
    }
    seen_urls = {v[1] for v in existing.values() if v[1]}
    seen_titles = {v[2] for v in existing.values()}

    for raw in items:
        item = dict(raw)
        pub = (item.get("published") or "")[:19]
        q = item.get("quarter") or quarter_of(pub, active_quarter)
        item["quarter"] = q
        url = item.get("url") or ""
        tkey = (item.get("title") or "").strip().lower()
        tid = item.get("id")
        if not tid or not tkey:
            continue

        # Never modify historical quarters during a refresh.
        if q != active_quarter and not allow_historical_seed:
            continue
        if tid in existing:
            prev_q = existing[tid][0]
            if prev_q != active_quarter:
                continue  # historical record is immutable
            conn.execute(
                """
                UPDATE trends
                SET summary = COALESCE(NULLIF(?, ''), summary),
                    categories_json = ?,
                    regions_json = ?,
                    keywords_json = ?,
                    evidence_json = ?,
                    heat = ?,
                    has_image = ?,
                    last_seen_at = ?,
                    refresh_run_id = ?
                WHERE id = ? AND quarter = ?
                """,
                (
                    (item.get("summary") or "").strip()[:400],
                    json.dumps(item.get("categories") or ["skincare"], ensure_ascii=False),
                    json.dumps(item.get("regions") or ["GLOBAL"], ensure_ascii=False),
                    json.dumps(item.get("keywords") or [], ensure_ascii=False),
                    json.dumps(item.get("evidence") or {}, ensure_ascii=False),
                    int(item.get("heat") or 50),
                    1 if (item.get("evidence") or {}).get("product_image") else 0,
                    stamp,
                    run_id,
                    tid,
                    active_quarter,
                ),
            )
            updated += 1
            continue

        if (url and url in seen_urls) or tkey in seen_titles:
            continue

        conn.execute(
            """
            INSERT INTO trends (
                id, title, summary, source, tier, url, published, quarter,
                categories_json, regions_json, keywords_json, evidence_json,
                heat, has_image, first_seen_at, last_seen_at, refresh_run_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            _trend_to_row(item, active_q=active_quarter, stamp=stamp, run_id=run_id),
        )
        existing[tid] = (q, url, tkey)
        if url:
            seen_urls.add(url)
        seen_titles.add(tkey)
        added += 1

    return added, updated


def upsert_quarter_products(conn: sqlite3.Connection, items: list[dict], active_quarter: str,
                            run_id: int = 0) -> tuple[int, int]:
    """Upsert retail products ONLY inside `active_quarter` (past quarters locked)."""
    stamp = now_iso()
    existing = {
        row["id"]: dict(row)
        for row in conn.execute("SELECT * FROM quarterly_products WHERE quarter = ?", (active_quarter,))
    }
    added = 0
    updated = 0
    seen_batch = set()
    for item in items:
        pid = item.get("id") or product_row_id(
            active_quarter, item.get("brand", ""), item.get("name", ""), item.get("category", "skincare")
        )
        if pid in seen_batch:
            continue
        seen_batch.add(pid)
        prev = existing.get(pid)
        if prev:
            # Keep curated imagery & studio copy intact, refresh dynamic metrics only
            is_curated = prev.get("data_origin") == "curated"
            conn.execute(
                """
                UPDATE quarterly_products
                SET market = ?,
                    price = ?,
                    currency = ?,
                    rating = ?,
                    reviews = ?,
                    sales_index = ?,
                    momentum = ?,
                    retailers_json = ?,
                    image = ?,
                    image_source = ?,
                    highlights_json = ?,
                    review = ?,
                    review_source = ?,
                    source_url = ?,
                    updated_at = ?,
                    refresh_run_id = ?
                WHERE id = ? AND quarter = ?
                """,
                (
                    prev.get("market", "Global") if is_curated else (item.get("market") or prev.get("market", "Global")),
                    prev.get("price", "$24") if is_curated else (item.get("price") or prev.get("price", "$24")),
                    prev.get("currency", "USD") if is_curated else (item.get("currency") or prev.get("currency", "USD")),
                    float(item.get("rating") or prev.get("rating", 4.5)),
                    int(max(int(item.get("reviews") or 0), int(prev.get("reviews") or 0))),
                    float(item.get("index") or item.get("sales_index") or prev.get("sales_index", 70)),
                    float(item.get("momentum") if item.get("momentum") is not None else prev.get("momentum", 10.0)),
                    prev.get("retailers_json", "[]") if is_curated else json.dumps(item.get("retailers") or [], ensure_ascii=False),
                    prev.get("image", "") if is_curated else (item.get("image") or prev.get("image", "")),
                    prev.get("image_source", "") if is_curated else (item.get("image_source") or prev.get("image_source", "")),
                    prev.get("highlights_json", "[]") if is_curated else json.dumps(item.get("highlights") or [], ensure_ascii=False),
                    prev.get("review", "") if is_curated else (item.get("review") or prev.get("review", "")),
                    prev.get("review_source", "") if is_curated else (item.get("review_source") or prev.get("review_source", "")),
                    item.get("source_url") or prev.get("source_url", ""),
                    stamp,
                    run_id,
                    pid,
                    active_quarter,
                ),
            )
            updated += 1
        else:
            row = _product_to_row(dict(item, id=pid), active_quarter, stamp=stamp, run_id=run_id)
            conn.execute(
                """
                INSERT INTO quarterly_products (
                    id, quarter, brand, name, category, market, price, currency,
                    rating, reviews, sales_index, momentum, retailers_json, image,
                    image_source, query, highlights_json, review, review_source,
                    source_url, data_origin, updated_at, refresh_run_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                row,
            )
            existing[pid] = {
                "id": pid,
                "data_origin": item.get("data_origin", "crawled"),
                "reviews": int(item.get("reviews") or 0),
                "rating": float(item.get("rating") or 4.5),
                "sales_index": float(item.get("index") or item.get("sales_index") or 70),
                "momentum": float(item.get("momentum") or 10.0),
                "market": item.get("market") or "Global",
                "price": str(item.get("price") or "$24"),
                "currency": item.get("currency") or "USD",
                "image": item.get("image") or "",
                "image_source": item.get("image_source") or "",
                "source_url": item.get("source_url") or "",
            }
            added += 1
    return added, updated


def compute_statistics(conn: sqlite3.Connection, active_quarter: str, groups: dict) -> dict:
    """Recompute fresh live dataset statistics from SQLite across categories."""
    trend_rows = conn.execute(
        "SELECT source, quarter, categories_json, has_image FROM trends"
    ).fetchall()
    prod_rows = conn.execute(
        "SELECT category, reviews FROM quarterly_products WHERE quarter = ?",
        (active_quarter,),
    ).fetchall()

    group_stats = {
        key: {"trends_total": 0, "trends_quarter": 0, "products_quarter": 0, "combined_quarter": 0}
        for key in groups
    }

    total_passable = 0
    quarter_passable = 0
    by_source = {}
    for row in trend_rows:
        if not row["has_image"]:
            continue
        total_passable += 1
        src = row["source"]
        by_source[src] = by_source.get(src, 0) + 1
        in_q = row["quarter"] == active_quarter
        if in_q:
            quarter_passable += 1
        cats = set(json.loads(row["categories_json"] or "[]"))
        for gkey, (_, members, _) in groups.items():
            if cats & set(members):
                group_stats[gkey]["trends_total"] += 1
                if in_q:
                    group_stats[gkey]["trends_quarter"] += 1

    total_reviews_q = 0
    for row in prod_rows:
        total_reviews_q += int(row["reviews"] or 0)
        cat = row["category"]
        for gkey, (_, members, _) in groups.items():
            if cat in members:
                group_stats[gkey]["products_quarter"] += 1

    for gkey, st in group_stats.items():
        st["combined_quarter"] = st["trends_quarter"] + st["products_quarter"]

    return {
        "computed_at": now_iso(),
        "active_quarter": active_quarter,
        "total_trends": len(trend_rows),
        "total_passable_trends": total_passable,
        "quarter_trends_count": quarter_passable,
        "quarter_products_count": len(prod_rows),
        "quarter_total_reviews": total_reviews_q,
        "categories": group_stats,
        "sources": by_source,
    }


def record_refresh_run(conn: sqlite3.Connection, started_at: str, active_quarter: str,
                       trends_before: int, trends_added: int, trends_updated: int,
                       products_before: int, products_added: int, products_updated: int,
                       stats: dict, source_status: dict) -> int:
    finished_at = now_iso()
    cur = conn.execute(
        """
        INSERT INTO refresh_runs (
            started_at, finished_at, quarter,
            trends_before, trends_added, trends_updated, trends_total, quarter_trends_count,
            products_before, products_added, products_updated, quarter_products_count,
            category_counts_json, source_status_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            started_at, finished_at, active_quarter,
            trends_before, trends_added, trends_updated, stats["total_trends"], stats["quarter_trends_count"],
            products_before, products_added, products_updated, stats["quarter_products_count"],
            json.dumps(stats["categories"], ensure_ascii=False),
            json.dumps(source_status, ensure_ascii=False),
        ),
    )
    run_id = cur.lastrowid
    stats["run_id"] = run_id
    stats["trends_added"] = trends_added
    stats["trends_updated"] = trends_updated
    stats["products_added"] = products_added
    stats["products_updated"] = products_updated
    _set_meta(conn, "latest_stats", stats)
    _set_meta(conn, "last_refresh", finished_at)
    _set_meta(conn, "updated_at", finished_at)
    _set_meta(conn, "source_status", source_status)
    return run_id


def load_full_state(static_boards: dict | None = None, groups: dict | None = None) -> dict:
    """Materialize state dictionary cleanly from `radar.sqlite3`."""
    from .workspace import GROUPS
    groups = groups or GROUPS
    with connect() as conn:
        trends = [
            _row_to_trend(r)
            for r in conn.execute("SELECT * FROM trends ORDER BY published DESC, heat DESC").fetchall()
        ]
        digests = {
            r["month"]: json.loads(r["payload_json"])
            for r in conn.execute("SELECT month, payload_json FROM digests").fetchall()
        }
        boards: dict[str, list[dict]] = {}
        for r in conn.execute(
            "SELECT * FROM quarterly_products ORDER BY quarter DESC, sales_index DESC, reviews DESC"
        ).fetchall():
            boards.setdefault(r["quarter"], []).append(_row_to_product(r))
        if static_boards:
            for q, rows in static_boards.items():
                boards.setdefault(q, [dict(x) for x in rows])

        active_q = current_quarter()
        latest_stats = _get_meta(conn, "latest_stats")
        if not latest_stats:
            latest_stats = compute_statistics(conn, active_q, groups)
            _set_meta(conn, "latest_stats", latest_stats)

        recent_runs = [
            {
                "id": r["id"],
                "started_at": r["started_at"],
                "finished_at": r["finished_at"],
                "quarter": r["quarter"],
                "trends_added": r["trends_added"],
                "trends_updated": r["trends_updated"],
                "trends_total": r["trends_total"],
                "quarter_trends_count": r["quarter_trends_count"],
                "products_added": r["products_added"],
                "products_updated": r["products_updated"],
                "quarter_products_count": r["quarter_products_count"],
            }
            for r in conn.execute("SELECT * FROM refresh_runs ORDER BY id DESC LIMIT 8").fetchall()
        ]

        return {
            "trends": trends,
            "digests": digests,
            "last_refresh": _get_meta(conn, "last_refresh"),
            "source_status": _get_meta(conn, "source_status", {}),
            "product_boards": boards,
            "board_updated_at": _get_meta(conn, "board_updated_at", {}),
            "updated_at": _get_meta(conn, "updated_at") or now_iso(),
            "stats": latest_stats,
            "refresh_runs": recent_runs,
        }
