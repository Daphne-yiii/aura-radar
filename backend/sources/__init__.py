"""Source registry + collection orchestrator with three-tier fallback:
paid (official API w/ key) -> live (public web) -> curated (researched seed)."""
import threading

from .. import store
from . import curated, gtrends, nielsen, press, social, trendhunter


def _safe(name, fn):
    try:
        items = fn() or []
        return name, items
    except Exception as exc:  # never let one source kill the refresh
        return name, {"error": str(exc)}


def collect_all(on_progress=None):
    """Run every source, return (items, source_status)."""
    jobs = {
        "Mintel": lambda: press.collect("Mintel"),
        "Allure": lambda: press.collect("Allure"),
        "WWD": lambda: press.collect("WWD"),
        "Cosmetics Business": lambda: press.collect("Cosmetics Business"),
        "Global Cosmetics News": lambda: press.collect("Global Cosmetics News"),
        "Manufacturing Chemist": lambda: press.collect("Manufacturing Chemist"),
        "NielsenIQ": nielsen.collect,
        "Google Trends": gtrends.collect,
        "TikTok": social.collect_tiktok,
        "Rednote": social.collect_rednote,
        "TrendHunter": trendhunter.collect,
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
        t.join(timeout=60)

    items, status = [], {}
    for name, out in results:
        if isinstance(out, dict):  # error
            status[name] = {"ok": False, "count": 0, "error": out["error"][:120]}
            continue
        status[name] = {"ok": True, "count": len(out)}
        items.extend(out)

    # curated seed always merges in (dedup happens at store level)
    seed = curated.collect()
    status["Curated Research"] = {"ok": True, "count": len(seed)}
    items.extend(seed)
    return items, status


def refresh(on_progress=None):
    """Full refresh cycle: collect -> dedup -> enrich photos -> persist -> digest."""
    if on_progress:
        on_progress("collecting", 0, len(collect_jobs()))
    state = store.load_state()
    items, status = collect_all(on_progress)
    if on_progress:
        on_progress("saving", len(status), len(status))
    added = store.upsert_trends(state, items)
    store.record_refresh(state, status)

    # attach real source photos to trends still missing one (og:image backfill)
    from .ogimage import enrich_missing
    enriched = enrich_missing(state["trends"], limit=40)
    status["Photo Backfill"] = {"ok": True, "count": enriched}

    from ..digest import build_digest
    from datetime import datetime, timezone
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    d = build_digest(month, state["trends"])
    if d:
        store.set_digest(state, month, d)
    store.save_state(state)
    if on_progress:
        on_progress("complete", len(status), len(status))
    return {"added": added, "total": len(state["trends"]),
            "enriched": enriched, "status": status}


def collect_jobs():
    return (
        "Mintel", "Allure", "WWD", "Cosmetics Business", "Global Cosmetics News",
        "Manufacturing Chemist", "NielsenIQ", "Google Trends", "TikTok", "Rednote", "TrendHunter",
    )
