"""Source registry + quarter-locked SQLite collection orchestrator."""
import threading

from .. import database, products, store, workspace
from ..classify import effective_heat
from . import (curated, gtrends, makeup_catalog, nielsen, openbeauty, press,
               social, trendhunter)

refresh_lock = threading.Lock()


def _safe(name, fn):
    try:
        items = fn() or []
        return name, items
    except Exception as exc:  # never let one source kill the refresh
        return name, {"error": str(exc)}


def collect_jobs():
    return (
        "Mintel", "Allure", "Vogue Beauty", "Elle Beauty", "Fashionista",
        "Popsugar", "Refinery29", "WWD", "Happi", "Cosmetics Business",
        "Manufacturing Chemist", "NielsenIQ", "Google Trends", "TikTok",
        "Rednote", "TrendHunter", "Open Beauty Facts", "Makeup Catalog",
    )


def _next_run_offset() -> int:
    try:
        with database.connect() as conn:
            row = conn.execute("SELECT COUNT(*) FROM refresh_runs").fetchone()
            return int(row[0]) if row else 0
    except Exception:
        return 0


def collect_all(on_progress=None, run_offset=None, include_products=False):
    """Run every live crawler; optionally return separate product shelf items."""
    offset = _next_run_offset() if run_offset is None else run_offset
    product_items = []
    prod_lock = threading.Lock()

    def run_obf():
        tr, pr = openbeauty.collect(target_per_group=105, run_offset=offset)
        with prod_lock:
            product_items.extend(pr)
        return tr

    def run_makeup():
        tr, pr = makeup_catalog.collect(max_per_type=16, run_offset=offset)
        with prod_lock:
            product_items.extend(pr)
        return tr

    jobs = {
        "Mintel": lambda: press.collect("Mintel"),
        "Allure": lambda: press.collect("Allure"),
        "Vogue Beauty": lambda: press.collect("Vogue Beauty"),
        "Elle Beauty": lambda: press.collect("Elle Beauty"),
        "Fashionista": lambda: press.collect("Fashionista"),
        "Popsugar": lambda: press.collect("Popsugar"),
        "Refinery29": lambda: press.collect("Refinery29"),
        "WWD": lambda: press.collect("WWD"),
        "Happi": lambda: press.collect("Happi"),
        "Cosmetics Business": lambda: press.collect("Cosmetics Business"),
        "Manufacturing Chemist": lambda: press.collect("Manufacturing Chemist"),
        "NielsenIQ": nielsen.collect,
        "Google Trends": gtrends.collect,
        "TikTok": social.collect_tiktok,
        "Rednote": social.collect_rednote,
        "TrendHunter": trendhunter.collect,
        "Open Beauty Facts": run_obf,
        "Makeup Catalog": run_makeup,
    }
    results, threads = [], []
    lock = threading.Lock()

    def run(name, fn):
        out = _safe(name, fn)
        with lock:
            results.append(out)
            if on_progress:
                on_progress(name, len(results), len(jobs))

    for name, fn in jobs.items():
        t = threading.Thread(target=run, args=(name, fn), daemon=True)
        t.start()
        threads.append(t)
    for t in threads:
        t.join(timeout=65)

    items, status = [], {}
    for name, out in results:
        if isinstance(out, dict):
            status[name] = {"ok": False, "count": 0, "error": out["error"][:120]}
            continue
        status[name] = {"ok": True, "count": len(out)}
        items.extend(out)

    seed = curated.collect()
    status["Curated Research"] = {"ok": True, "count": len(seed)}
    items.extend(seed)
    if include_products:
        return items, product_items, status
    return items, status


def _run_refresh(on_progress=None):
    started_at = database.now_iso()
    active_q = database.current_quarter()
    store._ensure_ready()

    if on_progress:
        on_progress("collecting", 0, len(collect_jobs()))

    with database.connect() as conn:
        trends_before = conn.execute("SELECT COUNT(*) FROM trends").fetchone()[0]
        products_before = conn.execute(
            "SELECT COUNT(*) FROM quarterly_products WHERE quarter = ?", (active_q,)
        ).fetchone()[0]
        has_historical = conn.execute(
            "SELECT COUNT(*) FROM trends WHERE quarter != ?", (active_q,)
        ).fetchone()[0] > 0
        run_offset = conn.execute("SELECT COUNT(*) FROM refresh_runs").fetchone()[0]

    items, product_items, status = collect_all(
        on_progress, run_offset=run_offset, include_products=True
    )

    if on_progress:
        on_progress("saving", len(status), len(status))

    with database.connect() as conn:
        trends_added, trends_updated = database.upsert_quarter_trends(
            conn,
            items,
            active_quarter=active_q,
            run_id=run_offset + 1,
            allow_historical_seed=not has_historical,
        )
        products_added, products_updated = database.upsert_quarter_products(
            conn,
            product_items,
            active_quarter=active_q,
            run_id=run_offset + 1,
        )

        # Backfill photos & re-score heat ONLY inside the active calendar quarter.
        q_rows = conn.execute(
            "SELECT * FROM trends WHERE quarter = ?", (active_q,)
        ).fetchall()
        q_trends = [database._row_to_trend(r) for r in q_rows]

        from .ogimage import enrich_missing
        enriched = enrich_missing(q_trends, limit=40)
        status["Photo Backfill"] = {"ok": True, "count": enriched}

        for t in q_trends:
            new_heat = effective_heat(t)
            ev = t.get("evidence") or {}
            has_img = 1 if ev.get("product_image") else 0
            conn.execute(
                """
                UPDATE trends
                SET evidence_json = ?, has_image = ?, heat = ?
                WHERE id = ? AND quarter = ?
                """,
                (database.json.dumps(ev, ensure_ascii=False), has_img, new_heat, t["id"], active_q),
            )

        # Refresh active-quarter live score & board timestamp (past quarters untouched)
        all_rows = conn.execute("SELECT * FROM trends").fetchall()
        all_trends = [database._row_to_trend(r) for r in all_rows]
        from ..digest import build_digest
        from datetime import datetime, timezone
        month = datetime.now(timezone.utc).strftime("%Y-%m")
        d = build_digest(month, all_trends)
        if d:
            conn.execute(
                """
                INSERT INTO digests (month, payload_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(month) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    updated_at = excluded.updated_at
                """,
                (month, database.json.dumps(d, ensure_ascii=False), database.now_iso()),
            )

        board_stamps = database._get_meta(conn, "board_updated_at", {})
        if not isinstance(board_stamps, dict):
            board_stamps = {}
        board_stamps[active_q] = database.now_iso()
        database._set_meta(conn, "board_updated_at", board_stamps)

        stats = database.compute_statistics(conn, active_q, workspace.GROUPS)
        run_id = database.record_refresh_run(
            conn,
            started_at=started_at,
            active_quarter=active_q,
            trends_before=trends_before,
            trends_added=trends_added,
            trends_updated=trends_updated,
            products_before=products_before,
            products_added=products_added,
            products_updated=products_updated,
            stats=stats,
            source_status=status,
        )

    if on_progress:
        on_progress("complete", len(status), len(status))

    return {
        "run_id": run_id,
        "added": trends_added,
        "updated": trends_updated,
        "products_added": products_added,
        "products_updated": products_updated,
        "total": stats["total_trends"],
        "enriched": enriched,
        "stats": stats,
        "status": status,
    }


def refresh(on_progress=None, _lock_held=False):
    """Full refresh cycle serialized by `refresh_lock`."""
    if _lock_held:
        return _run_refresh(on_progress)
    with refresh_lock:
        return _run_refresh(on_progress)

