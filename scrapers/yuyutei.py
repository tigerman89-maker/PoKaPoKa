import re

from bs4 import BeautifulSoup

from . import common

BASE = "https://yuyu-tei.jp"

_SET_LABEL_RE = re.compile(r'<label\s+for="(\w+)VersPhone"[^>]*>\[(\w+)\]\s*([^<]+)</label>')


def _set_name_map(html: str) -> dict[str, str]:
    """code (as used in /poc/card/<code>/...) -> full expansion name."""
    return {code.lower(): name.strip() for code, _display, name in _SET_LABEL_RE.findall(html)}


def _parse(html: str) -> list[dict]:
    set_names = _set_name_map(html)
    soup = BeautifulSoup(html, "lxml")
    items = []
    for card in soup.select(".card-product"):
        name_tag = card.select_one("h4")
        price_tag = card.find("strong")
        if not name_tag or not price_tag:
            continue
        m = re.search(r"[\d,]+", price_tag.get_text())
        if not m:
            continue
        price = int(m.group().replace(",", ""))

        img = card.select_one("img.card")
        alt_parts = img.get("alt", "").split() if img else []
        rarity = alt_parts[1] if len(alt_parts) >= 2 else ""
        # swap the 100x140 thumbnail for the 200x280 variant the same CDN serves
        image = img.get("src", "").replace("/100_140/", "/200_280/") if img else ""

        number_tag = card.select_one("span.d-block.border.border-dark")
        number = number_tag.get_text(strip=True) if number_tag else ""

        link_tag = card.select_one("a[href*='/poc/card/']")
        href = link_tag["href"] if link_tag else ""
        url = href if href.startswith("http") else (BASE + href if href else "")

        set_code = ""
        m_set = re.search(r"/poc/card/([^/]+)/", href)
        if m_set:
            set_code = m_set.group(1)
        set_name = set_names.get(set_code.lower(), "")

        items.append(
            {
                "name": name_tag.get_text(strip=True),
                "number": number,
                "rarity": rarity,
                "set_code": set_code.upper(),
                "set_name": set_name,
                "image": image,
                "price": price,
                "url": url,
            }
        )
    return items


def _fetch(kind: str, query: str) -> dict:
    url = f"{BASE}/{kind}/poc/s/search"
    try:
        resp = common.get(url, params={"search_word": query})
        resp.raise_for_status()
        items = _parse(resp.text)
        return {"items": items, "source_url": resp.url, "error": None}
    except Exception as exc:  # network/parsing failures shouldn't crash the search
        return {"items": [], "source_url": url, "error": str(exc)}


def search(query: str) -> dict:
    return {
        "sell": _fetch("sell", query),
        "buy": _fetch("buy", query),
    }
