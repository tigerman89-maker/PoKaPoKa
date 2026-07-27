import os
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote, urlparse

import requests
from flask import Flask, Response, jsonify, render_template, request

from scrapers import cardrush, dorasuta, hareruya2, hobbystation, surugaya, yuyutei
from scrapers.common import DEFAULT_HEADERS

app = Flask(__name__)

# hobbystation-single.jp's image CDN checks the Referer header and 403s
# anything that isn't sent from their own site, so a browser can't hotlink
# them directly from this dashboard. Proxy those specific images through
# our own backend, which can set the right Referer. Host-allowlisted so
# this doesn't become an open fetch-any-url proxy.
PROXIED_IMAGE_HOSTS = {"www.hobbystation-single.jp"}


def _proxied_image_url(image_url: str) -> str:
    if image_url and urlparse(image_url).netloc in PROXIED_IMAGE_HOSTS:
        return f"/img-proxy?u={quote(image_url, safe='')}"
    return image_url

SOURCES = {
    "yuyutei": {"label": "Yuyu-tei", "fn": yuyutei.search},
    "surugaya": {"label": "Suruga-ya", "fn": surugaya.search},
    "cardrush": {"label": "CardRush", "fn": cardrush.search},
    "hareruya2": {"label": "Hareruya2", "fn": hareruya2.search},
    "hobbystation": {"label": "HobbyStation", "fn": hobbystation.search},
    "dorasuta": {"label": "Dorasuta", "fn": dorasuta.search},
}

EMPTY_SIDE = {"items": [], "source_url": None, "error": None}
MAX_RESULTS = 250


def _match_key(item: dict) -> str:
    """Best-effort identity for the same physical card across every site's
    own independent catalogue: number+rarity when we have it (e.g.
    "139/108|UR"), otherwise fall back to the name. Not a perfect join -
    sites format numbers/rarities slightly differently - but good enough to
    group most exact reprints instead of listing every site as if it were
    an unrelated card."""
    number = (item.get("number") or "").strip().upper()
    rarity = (item.get("rarity") or "").strip().upper()
    if number:
        return f"{number}|{rarity}"
    return f"name:{(item.get('name') or '').strip().upper()}"


def _build_catalogue(raw: dict) -> list[dict]:
    """Group every site's listings by physical card, keeping the best
    (cheapest sell / highest buy) price *per site* for that card."""
    catalogue: dict[str, dict] = {}

    def get_record(item: dict) -> dict:
        key = _match_key(item)
        rec = catalogue.get(key)
        if rec is None:
            rec = {
                "name": item.get("name", ""),
                "number": item.get("number", ""),
                "rarity": item.get("rarity", ""),
                "set_name": item.get("set_name", ""),
                "image": "",
                "sell": {},  # site label -> {price, url}
                "buy": {},
            }
            catalogue[key] = rec
        if not rec["image"] and item.get("image"):
            rec["image"] = _proxied_image_url(item["image"])
        if not rec["set_name"] and item.get("set_name"):
            rec["set_name"] = item["set_name"]
        return rec

    for site_key, src in SOURCES.items():
        data = raw[site_key]
        label = src["label"]
        for item in data.get("sell", EMPTY_SIDE)["items"]:
            rec = get_record(item)
            cur = rec["sell"].get(label)
            if cur is None or item["price"] < cur["price"]:
                rec["sell"][label] = {"price": item["price"], "url": item["url"]}
        for item in data.get("buy", EMPTY_SIDE)["items"]:
            rec = get_record(item)
            cur = rec["buy"].get(label)
            if cur is None or item["price"] > cur["price"]:
                rec["buy"][label] = {"price": item["price"], "url": item["url"]}

    return list(catalogue.values())


def _finalize(rec: dict) -> dict:
    sell = sorted(({"site": site, **v} for site, v in rec["sell"].items()), key=lambda x: x["price"])
    buy = sorted(({"site": site, **v} for site, v in rec["buy"].items()), key=lambda x: x["price"], reverse=True)
    return {
        "name": rec["name"],
        "number": rec["number"],
        "rarity": rec["rarity"],
        "set_name": rec["set_name"],
        "image": rec["image"],
        "sell": sell,
        "buy": buy,
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/img-proxy")
def img_proxy():
    url = request.args.get("u", "")
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.netloc not in PROXIED_IMAGE_HOSTS:
        return "", 400
    try:
        resp = requests.get(
            url,
            headers={**DEFAULT_HEADERS, "Referer": f"https://{parsed.netloc}/"},
            timeout=10,
        )
        resp.raise_for_status()
    except requests.RequestException:
        return "", 502
    return Response(
        resp.content,
        mimetype=resp.headers.get("Content-Type", "image/jpeg"),
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.route("/api/search")
def api_search():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"error": "missing query"}), 400

    with ThreadPoolExecutor(max_workers=len(SOURCES)) as pool:
        futures = {key: pool.submit(src["fn"], query) for key, src in SOURCES.items()}
        raw = {key: fut.result() for key, fut in futures.items()}

    sources = [
        {
            "key": key,
            "label": src["label"],
            "sell": raw[key].get("sell", EMPTY_SIDE),
            "buy": raw[key].get("buy", EMPTY_SIDE),
        }
        for key, src in SOURCES.items()
    ]

    catalogue = [_finalize(rec) for rec in _build_catalogue(raw)]
    sell_list = sorted((r for r in catalogue if r["sell"]), key=lambda r: r["sell"][0]["price"])
    buy_list = sorted((r for r in catalogue if r["buy"]), key=lambda r: r["buy"][0]["price"], reverse=True)

    return jsonify(
        {
            "query": query,
            "sources": sources,
            "ranked": {
                "sell": sell_list[:MAX_RESULTS],
                "buy": buy_list[:MAX_RESULTS],
            },
            "totals": {
                "sell": len(sell_list),
                "buy": len(buy_list),
            },
        }
    )


if __name__ == "__main__":
    # debug/reloader off by default: when launched in the background via
    # start.sh, the reloader would spawn a child process that a simple
    # PID file can't track, leaving an orphan server behind.
    debug = os.environ.get("FLASK_DEBUG") == "1"
    app.run(debug=debug, host="127.0.0.1", port=5050)
