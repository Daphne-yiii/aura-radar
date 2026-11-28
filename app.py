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

from backend import products, scheduler, store, workspace
from backend.config import (CATEGORIES, REGION_LABELS, SOURCES, TIER_COLORS,
                            USER_AGENT)
from backend.digest import build_digest
from backend.opportunity import create_lab
from backend.sources import refresh

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 60  # avoid stale static assets in dev
app.jinja_env.auto_reload = True
_refresh_lock = threading.Lock()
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
    ranks = workspace.PAIN_RANKS.get(category, ())
    pain_points = [p for p in CONSUMER_INSIGHTS.get("pain_points", [])
                   if p["rank"] in ranks][:workspace.PAIN_LIMIT]
    matrix = CONSUMER_PERSONAS.get("affinity_matrix", {}).get("matrix", [])
    affinity = next((row for row in matrix if row["category"] == persona_category), {})
    html = render_template("index.html",
                           section=section, sections=sections,
                           insights=CONSUMER_INSIGHTS,
                           personas=CONSUMER_PERSONAS, affinity=affinity,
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
        limit = min(max(int(request.args.get("limit", 200)), 1), 500)
    except (TypeError, ValueError):
        return jsonify(error="Limit must be a whole number from 1 to 500."), 422
    q = q.casefold()
    # Catalog quality gate (Sep 2026):
    # • Every catalog card must show a real product photo — emoji placeholders
    #   are no longer acceptable. /api/img will then proxy the URL.
    # • Social scraper output (TikTok / Rednote DDG) is only kept when it
    #   actually carries a product_image. Curated + paid feeds always pass.
    out = []
    for t in trends:
        ev = t.get("evidence") or {}
        if not ev.get("product_image"):
            continue
        if t.get("source") in ("TikTok", "Rednote") and t.get("tier") == "live":
            # Scraped social: only allow if a curated entry carried research data
            # (tier "paid" or "curated") or the entry was explicitly enriched.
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
        out.append(t)
    out.sort(key=lambda t: -t.get("heat", 0))
    return jsonify({"count": len(out), "trends": out[:limit]})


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
    data = products.board_summary(quarter, state["trends"], state)
    if members is not None:
        snapshot = products.BOARDS.get(quarter) or state.get("product_boards", {}).get(quarter)
        rows = [p for p in data["products"] if workspace.matches([p["category"]], members)] if snapshot else []
        data["products"] = [dict(p, rank=rank) for rank, p in enumerate(rows, 1)]
        data["total_reviews"] = sum(p["reviews"] for p in rows)
        data["avg_rating"] = round(sum(p["rating"] for p in rows) / len(rows), 2) if rows else None
        retail_keys = {r["key"] for p in rows for r in p["retailer_links"]}
        data["retailer_count"] = len(retail_keys)
        data["categories"] = {key: sum(p["category"] == key for p in rows) for key in members
                              if any(p["category"] == key for p in rows)}
        data["markets"] = {key: sum(p["market"] == key for p in rows) for key in {p["market"] for p in rows}}
        data["retailers"] = sorted(products.RETAILERS[key]["label"] for key in retail_keys)
    else:
        retail_keys = products.RETAILERS.keys()
    data["quarters"] = products.quarters_available(state)
    data["updated_at"] = state.get("board_updated_at", {}).get(data["quarter"]) \
        or state.get("updated_at")
    data["all_retailers"] = [
        {"key": k, "label": v["label"], "region": v["region"]}
        for k, v in products.RETAILERS.items() if k in retail_keys
    ]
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
    return jsonify(
        products=sorted(selected.values(), key=lambda item: (-item["index"], item["brand"])),
        categories=CATEGORIES,
        groups={key: members for key, (_, members, _) in workspace.GROUPS.items()},
        updated_at=state.get("board_updated_at", {}).get(max(boards, default=""))
        or state.get("updated_at"),
    )


@app.route("/api/refresh", methods=["POST"])
def api_refresh():
    if not _refresh_lock.acquire(blocking=False):
        return jsonify(error="A refresh is already running.", refresh=dict(_refresh_status)), 409
    _refresh_status.update(state="running", phase="starting", completed=0, total=11,
                           errors=[], error=None)

    def progress(source, completed, total):
        if source in ("collecting", "saving", "complete"):
            _refresh_status.update(phase=source, completed=completed, total=max(total, 1))
            return
        _refresh_status.update(phase="collecting", completed=completed, total=max(total, 1))

    def _bg():
        try:
            result = refresh(progress)
            failures = [name for name, status in result["status"].items() if not status.get("ok")]
            _refresh_status.update(state="partial" if failures else "complete",
                                   phase="complete", completed=_refresh_status["total"],
                                   errors=failures, error=None)
        except Exception as exc:
            _refresh_status.update(state="failed", phase="failed",
                                   error=f"{type(exc).__name__}: {str(exc)[:240]}")
        finally:
            _refresh_lock.release()
    threading.Thread(target=_bg, daemon=True).start()
    return jsonify({"ok": True, "message": "refresh started"})


@app.route("/api/refresh/status")
def api_refresh_status():
    return jsonify(dict(_refresh_status))


@app.route("/api/img")
def api_img():
    """Image proxy: strips Referer so hotlink-protected product photos render.

    Tries `curl_cffi` with a Chrome TLS impersonation first (handles image
    CDNs that 403 plain urllib3 fingerprints, e.g. cdn.trendhunterstatic.com)
    and falls back to plain `requests` if curl_cffi can't reach the URL or
    returns non-200 — that path works for CDNs that actively reject Chrome
    bot fingerprints but accept urllib3 (rare but observed).
    """
    url = request.args.get("url", "")
    if not url.startswith(("http://", "https://")):
        return Response(status=400)
    r = None
    try:
        from curl_cffi import requests as creq
        try:
            r = creq.get(url, impersonate="chrome124", timeout=15)
        except Exception:
            r = None
        if r is None or r.status_code != 200 or "image" not in r.headers.get("content-type", ""):
            try:
                fallback = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=10)
                if fallback.status_code == 200 and "image" in fallback.headers.get("content-type", ""):
                    r = fallback
            except requests.RequestException:
                pass
        if r is None or r.status_code != 200 or "image" not in r.headers.get("content-type", ""):
            return Response(status=502)
        if len(r.content) > 5 * 1024 * 1024:
            return Response(status=502)
        return Response(r.content, content_type=r.headers["content-type"],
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
