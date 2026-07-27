import json
import re

import requests
from bs4 import BeautifulSoup

from . import common

BASE = "https://www.suruga-ya.jp"
# "ポケモンカードゲーム" category, used to keep results to the actual TCG
# and filter out unrelated merchandise (keychains, plushes, etc.).
CATEGORY = "501080033"

# Titles look like "011/080[RR]：(キラ)リザードンEX" or, without a rarity
# tag, "006/021：(キラ)リザードンex".
_TITLE_PARTS_RE = re.compile(r"^(?P<number>[^\[：]+?)(?:\[(?P<rarity>[^\]]+)\])?：(?P<name>.*)$")


def _split_title(title: str) -> tuple[str, str, str]:
    m = _TITLE_PARTS_RE.match(title)
    if not m:
        return "", "", title
    return (
        m.group("number").strip(),
        (m.group("rarity") or "").strip(),
        m.group("name").strip(),
    )


# suruga-ya's search-result HTML has broken/unclosed tags in places, which
# makes lxml's DOM auto-repair merge neighbouring ".item_box" cards into one
# subtree - a plain soup.select(".item_box") scope then lets select_one()
# for price/link silently grab a *different* item's data. Splitting the raw
# text on each item_box opening tag sidesteps that entirely.
_ITEM_SPLIT = re.compile(r'(?=<div\s+class="item_box)')
_TITLE_RE = re.compile(r'<a href="([^"]+)">\s*<h3 class="product-name">(.*?)</h3>', re.S)
# "中古"/"新品" (used/new) prefix a real, currently buyable price. "定価"
# is the original list price (a reference value, often a placeholder like
# ¥1 for promo cards that were never sold individually) and must be
# excluded - it is not something you can actually pay today.
_PRICE_RE = re.compile(r'<p class="price_teika">\s*(?:中古|新品)：.*?￥([\d,]+)', re.S)
_IMG_RE = re.compile(r'<img src="([^"]+)"')
_CATEGORY_RE = re.compile(r'<p class="condition background-kishu"[^>]*>\s*([^<]+?)\s*</p>')
_SIZE_PARAM_RE = re.compile(r"size=\w+")


def _full_size(image_url: str) -> str:
    # "l" (365x512) instead of the "ss"/"m" thumbnails (71x100 / 137x192).
    if not image_url:
        return image_url
    return _SIZE_PARAM_RE.sub("size=l", image_url)


def _parse_sell(html: str) -> list[dict]:
    items = []
    for chunk in _ITEM_SPLIT.split(html)[1:]:
        title_m = _TITLE_RE.search(chunk)
        price_m = _PRICE_RE.search(chunk)
        # No price_teika in this item's own chunk means "品切れ" (out of stock).
        if not title_m or not price_m:
            continue
        price = int(price_m.group(1).replace(",", ""))
        raw_name = BeautifulSoup(title_m.group(2), "lxml").get_text(strip=True)
        number, rarity, name = _split_title(raw_name)
        href = title_m.group(1)
        url = href if href.startswith("http") else (BASE + href if href else "")
        img_m = _IMG_RE.search(chunk)
        image = _full_size(img_m.group(1)) if img_m else ""
        cat_m = _CATEGORY_RE.search(chunk)
        set_name = cat_m.group(1).split("/")[-1].strip() if cat_m else ""
        items.append(
            {
                "name": name or raw_name,
                "number": number,
                "rarity": rarity,
                "set_name": set_name,
                "image": image,
                "price": price,
                "url": url,
            }
        )
    return items


def _parse_buy(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    items = []
    for row in soup.select("tr.listap"):
        title_tag = row.select_one("h3.product-name")
        checkbox = row.select_one("input.checkbox")
        if not title_tag or not checkbox:
            continue
        raw = checkbox.get("data-product")
        if not raw:
            continue
        try:
            info = json.loads(raw)
        except ValueError:
            continue
        price = info.get("kakaku")
        # -1 (or missing) means "quote by email", i.e. no fixed price to compare.
        if not price or price <= 0:
            continue
        raw_name = title_tag.get_text(strip=True)
        number, rarity, name = _split_title(raw_name)
        link_tag = title_tag.find_parent("a")
        href = link_tag["href"] if link_tag else ""
        url = href if href.startswith("http") else (BASE + href if href else "")
        img_tag = row.select_one("img")
        image = _full_size(img_tag.get("src", "")) if img_tag else ""
        cat_tag = row.select_one(".category")
        set_name = cat_tag.get_text(strip=True).split("/")[-1].strip() if cat_tag else ""
        items.append(
            {
                "name": name or raw_name,
                "number": number,
                "rarity": rarity,
                "set_name": set_name,
                "image": image,
                "price": price,
                "url": url,
            }
        )
    return items


def _error_message(exc: Exception) -> str:
    if isinstance(exc, requests.HTTPError) and exc.response is not None and exc.response.status_code == 403:
        return (
            "Suruga-ya sta rifiutando le richieste (403) da questo server: succede quando "
            "l'app gira su un hosting cloud (l'IP del datacenter viene bloccato da Cloudflare), "
            "mentre in locale sul tuo Mac funziona. Non è risolvibile lato codice senza un "
            "proxy a pagamento."
        )
    return str(exc)


def search(query: str) -> dict:
    result = {}

    sell_url = f"{BASE}/search"
    try:
        resp = common.get(sell_url, params={"category": CATEGORY, "search_word": query})
        resp.raise_for_status()
        result["sell"] = {"items": _parse_sell(resp.text), "source_url": resp.url, "error": None}
    except Exception as exc:
        result["sell"] = {"items": [], "source_url": sell_url, "error": _error_message(exc)}

    buy_url = f"{BASE}/kaitori/search_buy"
    try:
        resp = common.get(
            buy_url,
            params={
                "category": CATEGORY,
                "search_word": query,
                "rankBy": "purchase_price(int):descending",
            },
        )
        resp.raise_for_status()
        result["buy"] = {"items": _parse_buy(resp.text), "source_url": resp.url, "error": None}
    except Exception as exc:
        result["buy"] = {"items": [], "source_url": buy_url, "error": _error_message(exc)}

    return result
