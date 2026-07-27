import re
import threading
import time

from . import common

BASE = "https://www.hareruya2.com"
JSON_URL = "https://api.corp.hareruyamtg.com/user_data/hareruya2/json/products_all.json"
CACHE_TTL = 1800  # seconds - this is a ~9MB full-catalogue dump, not worth refetching every search

# Titles look like "MリザードンEX(RR){ドラゴン}〈055/080〉[XY2]" - name,
# rarity, element and set code are packed into one string; collection_number
# (card number) is a separate JSON field.
_TITLE_RE = re.compile(r"^(?P<name>[^(]+)\((?P<rarity>[^)]*)\)")

_lock = threading.Lock()
_cache: dict = {"products": None, "fetched_at": 0.0}


def _load_catalogue() -> list[dict]:
    with _lock:
        fresh = _cache["products"] is not None and (time.monotonic() - _cache["fetched_at"]) < CACHE_TTL
        if fresh:
            return _cache["products"]
    resp = common.get(JSON_URL, timeout=30)
    resp.raise_for_status()
    products = resp.json().get("products", [])
    with _lock:
        _cache["products"] = products
        _cache["fetched_at"] = time.monotonic()
    return products


def _clean_name(title: str) -> tuple[str, str]:
    m = _TITLE_RE.match(title)
    if not m:
        return title, ""
    return m.group("name").strip(), m.group("rarity").strip()


def search(query: str) -> dict:
    search_url = f"{BASE}/search?q={query}&type=product"
    try:
        products = _load_catalogue()
    except Exception as exc:
        err = {"items": [], "source_url": JSON_URL, "error": str(exc)}
        return {"sell": err, "buy": err}

    needle = query.lower()
    sell_items, buy_items = [], []
    for p in products:
        title = p.get("title", "")
        if needle not in title.lower():
            continue
        name, rarity = _clean_name(title)
        number = p.get("collection_number") or ""
        if number == "-":
            number = ""
        base_item = {
            "name": name,
            "number": number,
            "rarity": rarity,
            "set_name": p.get("set_name", ""),
            "image": p.get("image_url", ""),
            "url": search_url,
        }
        sell_price = p.get("sell_price")
        if sell_price:
            sell_items.append({**base_item, "price": sell_price})
        buy_price = p.get("buy_price")
        if buy_price:
            buy_items.append({**base_item, "price": buy_price})

    return {
        "sell": {"items": sell_items, "source_url": search_url, "error": None},
        "buy": {"items": buy_items, "source_url": search_url, "error": None},
    }
