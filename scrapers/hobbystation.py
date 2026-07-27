import re

from . import common

BASE = "https://www.hobbystation-single.jp"

# Product codes look like "PK-SV2a-201SAR" (prefix-setcode-number+rarity) or
# "PK-SM-P-397P" (setcode itself can contain hyphens) - greedy match up to
# the last hyphen before the trailing digits+letters splits it correctly
# in both cases.
_CODE_RE = re.compile(r"PK-([A-Za-z0-9\-]+)")
_CODE_SPLIT_RE = re.compile(r"^(.+)-(\d+)([A-Za-z]*)$")
_NAME_RE = re.compile(r'list_product_Name_pc">(.*?)</div>', re.S)
_PRICE_RE = re.compile(r'class="packageDetail">\s*([\d,]+)円', re.S)
_IMG_RE = re.compile(r'<img src="(/html/upload/save_image/[^"]+)"')
_DETAIL_URL_RE = re.compile(r'(https://www\.hobbystation-single\.jp/pk/product/detail/\d+)')


def _strip_tags(fragment: str) -> str:
    return re.sub(r"<[^>]+>", "", fragment).strip()


def _list_items_html(html: str) -> list[str]:
    marker = '<ul class="searchRsultList">'
    start = html.find(marker)
    if start == -1:
        return []
    end = html.find("</ul>", start)
    list_html = html[start:end] if end != -1 else html[start:]
    return list_html.split("<li>")[1:]


def _parse_list(html: str, want_detail_link: bool) -> list[dict]:
    items = []
    for chunk in _list_items_html(html):
        if "icon_soldout" in chunk:
            continue
        price_m = _PRICE_RE.search(chunk)
        name_m = _NAME_RE.search(chunk)
        if not price_m or not name_m:
            continue
        name = _strip_tags(name_m.group(1))
        if not name:
            continue
        price = int(price_m.group(1).replace(",", ""))

        set_code, number, rarity = "", "", ""
        code_m = _CODE_RE.search(chunk)
        if code_m:
            split_m = _CODE_SPLIT_RE.match(code_m.group(1))
            if split_m:
                set_code, number, rarity = split_m.groups()

        img_m = _IMG_RE.search(chunk)
        image = BASE + img_m.group(1) if img_m else ""

        url = ""
        if want_detail_link:
            url_m = _DETAIL_URL_RE.search(chunk)
            url = url_m.group(1) if url_m else ""

        items.append(
            {
                "name": name,
                "number": number,
                "rarity": rarity,
                "set_name": set_code,
                "image": image,
                "price": price,
                "url": url,
            }
        )
    return items


def search(query: str) -> dict:
    result = {}
    # match_type=1 is "部分一致" (substring match) - required by the form;
    # without it the site silently ignores search_word and returns its
    # default (unfiltered, priciest-first) listing instead of an error.
    params = {"search_word": query, "match_type": "1"}

    sell_url = f"{BASE}/pk/product/list"
    try:
        resp = common.get(sell_url, params=params)
        resp.raise_for_status()
        items = _parse_list(resp.text, want_detail_link=True)
        for it in items:
            if not it["url"]:
                it["url"] = resp.url
        result["sell"] = {"items": items, "source_url": resp.url, "error": None}
    except Exception as exc:
        result["sell"] = {"items": [], "source_url": sell_url, "error": str(exc)}

    buy_url = f"{BASE}/pk/kaitori/product/list"
    try:
        resp = common.get(buy_url, params=params)
        resp.raise_for_status()
        items = _parse_list(resp.text, want_detail_link=False)
        for it in items:
            it["url"] = resp.url
        result["buy"] = {"items": items, "source_url": resp.url, "error": None}
    except Exception as exc:
        result["buy"] = {"items": [], "source_url": buy_url, "error": str(exc)}

    return result
