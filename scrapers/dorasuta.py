from urllib.parse import quote

BLOCKED_NOTE = (
    "Dorasuta è protetto da una verifica anti-bot di Cloudflare (attiva anche "
    "su /robots.txt) e non è possibile leggerne i prezzi in automatico senza "
    "aggirare quella protezione, cosa che questo strumento non fa. Usa il "
    "link qui a fianco per controllare a mano."
)


def search(query: str) -> dict:
    manual_url = f"https://www.google.com/search?q=site:dorasuta.jp+{quote(query)}"
    entry = {"items": [], "source_url": manual_url, "error": BLOCKED_NOTE}
    return {"sell": entry, "buy": entry}
