import json

from bs4 import BeautifulSoup

from . import common

BASE = "https://cardrush.media"

SELL_BLOCKED_NOTE = (
    "Il negozio di vendita cardrush-pokemon.jp è protetto da una verifica "
    "anti-bot di Cloudflare e non è consultabile in automatico."
)


def search(query: str) -> dict:
    url = f"{BASE}/pokemon/buying_prices"
    params = {
        "displayMode": "リスト",
        "limit": 50,
        "name": query,
        "page": 1,
        "sort[key]": "amount",
        "sort[order]": "desc",
    }
    try:
        resp = common.get(url, params=params)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")
        script = soup.find("script", id="__NEXT_DATA__")
        data = json.loads(script.string)
        raw_items = data["props"]["pageProps"]["buyingPrices"]

        items = []
        for it in raw_items:
            price = it.get("amount")
            if not price:
                continue
            name = it.get("name", "")
            if it.get("extra_difference"):
                name = f"{name}({it['extra_difference']})"
            image = ((it.get("ocha_product") or {}).get("image_source")) or ""
            items.append(
                {
                    "name": name,
                    "number": it.get("model_number", ""),
                    "rarity": it.get("rarity", ""),
                    "set_name": it.get("pack_name") or it.get("pack_code", ""),
                    "image": image,
                    "price": price,
                    "url": resp.url,
                }
            )
        buy = {"items": items, "source_url": resp.url, "error": None}
    except Exception as exc:
        buy = {"items": [], "source_url": url, "error": str(exc)}

    return {
        "buy": buy,
        "sell": {"items": [], "source_url": None, "error": SELL_BLOCKED_NOTE},
    }
