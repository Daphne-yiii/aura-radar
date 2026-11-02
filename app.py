"""Aura Radar — real-time beauty & personal care trend intelligence.

Flask entry point. Run:  python app.py   (serves on http://127.0.0.1:5001)
"""
import json
import os
import socket
import threading
from pathlib import Path

import requests
from flask import Flask, Response, jsonify, render_template, request

from backend import products, scheduler, store
from backend.config import (CATEGORIES, REGION_LABELS, SOURCES, TIER_COLORS,
                            USER_AGENT)
from backend.digest import build_digest
from backend.sources import refresh

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 60  # avoid stale static assets in dev
app.jinja_env.auto_reload = True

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
def index():
    html = render_template("index.html",
                           insights=CONSUMER_INSIGHTS,
                           personas=CONSUMER_PERSONAS)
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
    })


@app.route("/api/trends")
def api_trends():
    state = store.load_state()
    trends = state["trends"]
    region = request.args.get("region")
    category = request.args.get("category")
    month = request.args.get("month")
    q = (request.args.get("q") or "").lower()
    limit = min(int(request.args.get("limit", 200)), 500)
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
        if category and category != "ALL" and category not in t["categories"]:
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
    state = store.load_state()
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
    data = products.board_summary(quarter, state["trends"], state)
    data["quarters"] = products.quarters_available(state)
    data["updated_at"] = state.get("board_updated_at", {}).get(data["quarter"]) \
        or state.get("updated_at")
    data["all_retailers"] = [
        {"key": k, "label": v["label"], "region": v["region"]}
        for k, v in products.RETAILERS.items()
    ]
    data["image_base"] = "/static/img/"
    return jsonify(data)


@app.route("/api/refresh", methods=["POST"])
def api_refresh():
    def _bg():
        try:
            refresh()
        except Exception:
            pass
    threading.Thread(target=_bg, daemon=True).start()
    return jsonify({"ok": True, "message": "refresh started"})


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
