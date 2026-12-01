"""Aura Radar — real-time beauty & personal care trend intelligence.

Flask entry point. Run:  python app.py   (serves on http://127.0.0.1:5001)
"""
import json
import os
import re
import socket
import threading
from pathlib import Path

import requests
from flask import Flask, Response, jsonify, render_template, request

from backend import category_intel, products, scheduler, store, workspace
from backend.config import (CATEGORIES, REGION_LABELS, SOURCES, TIER_COLORS,
                            USD_TO_CNY_RATE, USER_AGENT)
from backend.digest import build_digest
from backend.opportunity import create_lab
from backend.sources import collect_jobs, refresh, refresh_lock
from backend.sources.http_client import (ascii_ca_bundle, get_session,
                                         is_safe_public_url, read_cached_image,
                                         write_cached_image)

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 60  # avoid stale static assets in dev
app.jinja_env.auto_reload = True
_refresh_status = {"state": "idle", "phase": "idle", "completed": 0, "total": 0,
                   "errors": [], "error": None}

DATA_DIR = Path(__file__).parent / "data"


def _load_insights():
    """Static consumer-insights payload. Edited by research, no live feed."""
    try:
        return json.loads((DATA_DIR / "consumer_insights.json").read_text(encoding="utf-8"))
    except Exception:
        return {"error": "consumer_insights.json missing or invalid"}


def _load_personas():
    """Static consumer-persona payload. Same lifecycle as insights."""
    try:
        return json.loads((DATA_DIR / "consumer_personas.json").read_text(encoding="utf-8"))
    except Exception:
        return {"error": "consumer_personas.json missing or invalid"}


CONSUMER_INSIGHTS = _load_insights()
CONSUMER_PERSONAS = _load_personas()
app.register_blueprint(create_lab(CONSUMER_INSIGHTS, CONSUMER_PERSONAS))


# ------------------------------------------------------------------ boot ----
def _bootstrap():
    state = store.load_state()
    if not state["trends"]:  # first run: synchronous initial harvest
        try:
            refresh()
        except Exception:
            pass
    scheduler.start()


# ------------------------------------------------------------------ pages ---
@app.route("/")
@app.route("/research/<section>")
def index(section=None):
    sections = {
        "trends": "Trends", "pain-points": "Pain Points",
        "personas": "Consumer Personas", "products": "Retail Products",
    }
    if section is not None and section not in sections:
        return Response("Research section not found.", status=404)
    category = request.args.get("category", "skincare")
    if category not in workspace.GROUPS:
        return Response("Select a valid category.", status=422)
    label, _, persona_category = workspace.GROUPS[category]
    state = store.load_state()
    q_prods = state.get("product_boards", {}).get(products.current_quarter()) or products.BOARDS.get(products.current_quarter(), [])
    pain_points = category_intel.category_pain_points(
        category, CONSUMER_INSIGHTS, state.get("trends", []), q_prods
    )
    matrix = CONSUMER_PERSONAS.get("affinity_matrix", {}).get("matrix", [])
    affinity = next((row for row in matrix if row["category"] == persona_category), {})
    persona_cards = category_intel.category_personas(
        category, CONSUMER_PERSONAS, affinity, q_prods
    )
    tier_cards = category_intel.spending_tier_personas(category, q_prods)
    html = render_template("index.html",
                           section=section, sections=sections,
                           insights=CONSUMER_INSIGHTS,
                           personas=CONSUMER_PERSONAS, affinity=affinity,
                           persona_cards=persona_cards,
                           tier_cards=tier_cards,
                           category=category, category_label=label,
                           groups=workspace.GROUPS, pain_points=pain_points,
                           pain_limit=workspace.PAIN_LIMIT)
    return Response(html, mimetype="text/html",
                    headers={"Cache-Control": "no-store, must-revalidate"})


@app.route("/favicon.ico")
def favicon():
    return Response(status=302, headers={"Location": "/static/img/favicon.ico?v=13"})


# ------------------------------------------------------------------- api ----
@app.route("/api/consumer-insights")
def api_consumer_insights():
    return jsonify(CONSUMER_INSIGHTS)


@app.route("/api/consumer-personas")
def api_consumer_personas():
    return jsonify(CONSUMER_PERSONAS)


@app.route("/api/evidence/<scope>")
def api_evidence(scope):
    if scope not in ("insights", "personas"):
        return jsonify(error="Unknown evidence collection."), 404
    payload = CONSUMER_INSIGHTS if scope == "insights" else CONSUMER_PERSONAS
    state = store.load_state()
    sources = []
    for source in payload.get("sources", []):
        url = source.get("url", "")
        if not url.startswith(("https://", "http://")):
            continue
        sources.append({
            "name": source.get("name", "Untitled source"),
            "url": url,
            "type": source.get("link_type", "Source page"),
            "sample_size": source.get("sample_size"),
            "published_at": source.get("published_at"),
        })
    return jsonify(
        title="Beauty Consumer Pulse" if scope == "insights" else "Consumer Personas",
        updated_at=payload.get("last_refreshed"),
        last_updated=state.get("last_refresh"),
        methodology=payload.get("methodology", ""),
        records=sources,
    )


@app.route("/api/status")
def api_status():
    state = store.load_state()
    months = store.months_available(state)
    return jsonify({
        "last_refresh": state["last_refresh"],
        "updated_at": state["updated_at"],
        "total_trends": len(state["trends"]),
        "active_quarter": products.current_quarter(),
        "stats": state.get("stats") or {},
        "refresh_runs": state.get("refresh_runs") or [],
        "months": months,
        "source_status": state["source_status"],
        "sources": SOURCES,
        "categories": CATEGORIES,
        "regions": REGION_LABELS,
        "tier_colors": TIER_COLORS,
        "refresh": dict(_refresh_status),
    })


@app.route("/api/trends")
def api_trends():
    state = store.load_state()
    trends = state["trends"]
    region = request.args.get("region", "ALL")
    category = request.args.get("category", "ALL")
    month = request.args.get("month")
    q = (request.args.get("q") or "").strip()
    signal_type = (request.args.get("signal_type") or "all").strip().lower()
    if signal_type not in ("all", "editorial", "catalog"):
        return jsonify(error="Select a valid signal type."), 422
    if len(q) > 120:
        return jsonify(error="Search text must be 120 characters or fewer."), 422
    if region not in ("ALL", *REGION_LABELS):
        return jsonify(error="Select a valid region."), 422
    try:
        members = workspace.category_members(category)
    except ValueError:
        return jsonify(error="Select a valid category."), 422
    if month and not re.fullmatch(r"\d{4}-(?:0[1-9]|1[0-2])", month):
        return jsonify(error="Select a valid month."), 422
    try:
        limit = min(max(int(request.args.get("limit", 250)), 1), 2000)
    except (TypeError, ValueError):
        return jsonify(error="Limit must be a whole number from 1 to 2000."), 422
    q = q.casefold()
    _CATALOG_SOURCES = {"Open Beauty Facts", "Makeup Catalog"}
    out = []
    editorial_count = 0
    catalog_count = 0
    for t in trends:
        ev = t.get("evidence") or {}
        if not ev.get("product_image"):
            continue
        if t.get("source") in ("TikTok", "Rednote") and t.get("tier") == "live":
            if not ev.get("quote"):
                continue
        if region and region != "ALL" and region not in t["regions"]:
            continue
        if not workspace.matches(t.get("categories", []), members):
            continue
        if month and month != "ALL" and (t.get("published") or "")[:7] != month:
            continue
        if q and q not in (t["title"] + " " + t["summary"]).lower():
            continue
        is_cat = t.get("source") in _CATALOG_SOURCES
        if is_cat:
            catalog_count += 1
        else:
            editorial_count += 1
        if signal_type == "editorial" and is_cat:
            continue
        if signal_type == "catalog" and not is_cat:
            continue
        out.append(t)
    out.sort(key=lambda t: (-t.get("heat", 0), t.get("source") in _CATALOG_SOURCES))
    return jsonify({
        "count": len(out),
        "editorial_count": editorial_count,
        "catalog_count": catalog_count,
        "trends": out[:limit],
    })


@app.route("/api/digest/<month>")
def api_digest(month):
    try:
        members = workspace.category_members(request.args.get("category", "ALL"))
    except ValueError:
        return jsonify(error="Select a valid category."), 422
    state = store.load_state()
    if members is not None:
        digest = build_digest(month, [t for t in state["trends"]
                                     if workspace.matches(t.get("categories", []), members)])
        return jsonify(digest) if digest else (jsonify(error="No trend signals for this category and month."), 404)
    digest = store.get_digest(state, month)
    if not digest:  # build on demand
        digest = build_digest(month, state["trends"])
        if digest:
            store.set_digest(state, month, digest)
            store.save_state(state)
    if not digest:
        return jsonify({"error": "no data for this month"}), 404
    return jsonify(digest)


@app.route("/api/products/top")
def api_products_top():
    """Quarterly Top-10 board aggregated across 8 retail platforms."""
    state = store.load_state()
    quarter = (request.args.get("quarter") or "").strip() or None
    try:
        members = workspace.category_members(request.args.get("category", "ALL"))
    except ValueError:
        return jsonify(error="Select a valid category."), 422
    if quarter and not re.fullmatch(r"[0-9]{4}-Q[1-4]", quarter):
        return jsonify(error="Select a valid quarter."), 422
    quarter = quarter or products.current_quarter()
    data = products.board_summary(quarter, state["trends"], state, members=members)
    if members is not None:
        retail_keys = {r["key"] for p in data["products"] for r in p["retailer_links"]}
        data["retailer_count"] = len(retail_keys)
    else:
        retail_keys = products.RETAILERS.keys()
    data["quarters"] = products.quarters_available(state)
    data["updated_at"] = state.get("board_updated_at", {}).get(data["quarter"]) \
        or state.get("updated_at")
    data["all_retailers"] = [
        {"key": k, "label": v["label"], "region": v["region"]}
        for k, v in products.RETAILERS.items() if k in retail_keys
    ]
    for p in data["products"]:
        p["intel"] = category_intel.analyze_product(p, CONSUMER_INSIGHTS)
    data["image_base"] = "/static/img/"
    return jsonify(data)


@app.route("/competitive-tool")
def competitive_tool():
    category = request.args.get("category", "ALL")
    if category not in ("ALL", *workspace.GROUPS):
        return Response("Select a valid category.", status=422)
    return render_template("competitive_tool.html", groups=workspace.GROUPS, category=category)


@app.route("/api/competitive/products")
def api_competitive_products():
    state = store.load_state()
    boards = dict(products.BOARDS)
    boards.update(state.get("product_boards", {}))
    selected = {}
    for quarter in sorted(boards, reverse=True):
        for product in products.build_board(quarter, [], state):
            price_text = str(product.get("price", ""))
            currency = product.get("currency") or (
                "CNY" if price_text.lstrip().startswith(("¥", "￥")) else "USD"
            )
            price_match = re.search(r"\d[\d,]*(?:\.\d+)?", price_text)
            key = (product.get("brand"), product.get("name"),
                   product.get("category"), currency)
            if key in selected or not price_match:
                continue
            selected[key] = {
                "id": f"{len(selected)}",
                "brand": product.get("brand", "Unknown brand"),
                "name": product.get("name", "Untitled product"),
                "category": product.get("category", "other"),
                "market": product.get("market", "Unknown market"),
                "currency": currency,
                "price": float(price_match.group().replace(",", "")),
                "price_label": price_text,
                "rating": float(product.get("rating", 0)),
                "reviews": int(product.get("reviews", 0)),
                "index": float(product.get("index", 0)),
                "momentum": float(product.get("momentum", 0)),
                "quarter": quarter,
                "image": product.get("image", ""),
                "image_source": product.get("image_source", ""),
                "highlights": product.get("highlights", []),
                "review": product.get("review", ""),
                "review_source": product.get("review_source", ""),
                "retailer_links": product.get("retailer_links", []),
            }
    per_cat_cap = 25
    cat_seen = {}
    items = sorted(selected.values(), key=lambda item: (-item["index"], item["brand"]))
    capped = []
    for item in items:
        c = item["category"]
        if cat_seen.get(c, 0) >= per_cat_cap:
            continue
        cat_seen[c] = cat_seen.get(c, 0) + 1
        item["intel"] = category_intel.analyze_product(item, CONSUMER_INSIGHTS)
        capped.append(item)
    return jsonify(
        products=capped,
        categories=CATEGORIES,
        groups={key: members for key, (_, members, _) in workspace.GROUPS.items()},
        fx_rates={"USD_to_CNY": USD_TO_CNY_RATE},
        updated_at=state.get("board_updated_at", {}).get(max(boards, default=""))
        or state.get("updated_at"),
    )


@app.route("/api/refresh", methods=["POST"])
def api_refresh():
    if not refresh_lock.acquire(blocking=False):
        return jsonify(error="A refresh is already running.", refresh=dict(_refresh_status)), 409
    _refresh_status.update(state="running", phase="starting", completed=0, total=len(collect_jobs()),
                           errors=[], error=None, stats=None, run_id=None)

    def progress(source, completed, total):
        if source in ("collecting", "saving", "complete"):
            _refresh_status.update(phase=source, completed=completed, total=max(total, 1))
            return
        _refresh_status.update(phase="collecting", completed=completed, total=max(total, 1))

    def _bg():
        try:
            result = refresh(progress, _lock_held=True)
            failures = [name for name, status in result["status"].items() if not status.get("ok")]
            ok_live = sum(1 for name, status in result["status"].items() if status.get("ok") and status.get("count", 0) > 0)
            state_name = "complete" if ok_live >= 3 else ("partial" if failures else "complete")
            _refresh_status.update(state=state_name,
                                   phase="complete", completed=_refresh_status["total"],
                                   errors=failures if state_name == "partial" else [],
                                   warnings=failures, error=None,
                                   stats=result.get("stats"), run_id=result.get("run_id"))
        except Exception as exc:
            _refresh_status.update(state="failed", phase="failed",
                                   error=f"{type(exc).__name__}: {str(exc)[:240]}")
        finally:
            refresh_lock.release()
    threading.Thread(target=_bg, daemon=True).start()
    return jsonify({"ok": True, "message": "refresh started"})


@app.route("/api/refresh/status")
def api_refresh_status():
    return jsonify(dict(_refresh_status))


@app.route("/api/img")
def api_img():
    """Image proxy: strips Referer, guards against SSRF, and caches locally."""
    url = request.args.get("url", "")
    if not is_safe_public_url(url):
        return Response(status=400)
    cached = read_cached_image(url)
    if cached is not None:
        data, ctype = cached
        return Response(data, content_type=ctype,
                        headers={"Cache-Control": "public, max-age=86400"})
    r = None
    try:
        from curl_cffi import requests as creq
        try:
            r = creq.get(url, impersonate="chrome124", verify=ascii_ca_bundle(), timeout=15)
        except Exception:
            r = None
        if r is None or r.status_code != 200 or "image" not in r.headers.get("content-type", ""):
            try:
                fallback = get_session().get(url, headers={"User-Agent": USER_AGENT}, timeout=10)
                if fallback.status_code == 200 and "image" in fallback.headers.get("content-type", ""):
                    r = fallback
            except requests.RequestException:
                pass
        if r is None or r.status_code != 200 or "image" not in r.headers.get("content-type", ""):
            return Response(status=502)
        if len(r.content) > 5 * 1024 * 1024:
            return Response(status=502)
        ctype = r.headers["content-type"]
        write_cached_image(url, r.content, ctype)
        return Response(r.content, content_type=ctype,
                        headers={"Cache-Control": "public, max-age=86400"})
    except Exception:
        return Response(status=502)


# ------------------------------------------------------------------ main ----
_bootstrap()

def _listen_port(default: int = 5001) -> int:
    """5001 by default; an OS-assigned port when the OS refuses it.

    Windows (often via endpoint-security agents) can reject explicit ports with
    WinError 10013 even when the port is free — binding to 0 is always allowed,
    so ask the OS to pick one in that case.
    """
    port = int(os.environ.get("AURA_PORT", default))
    try:
        with socket.socket() as s:
            s.bind(("127.0.0.1", port))
    except OSError:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        print(f"[aura] port {default} is blocked by the OS; using {port}")
    return port


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=_listen_port(), debug=False, threaded=True)
