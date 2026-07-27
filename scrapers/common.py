import requests

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

DEFAULT_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept-Language": "ja,en-US;q=0.8,en;q=0.6",
}


def get(url: str, *, timeout: float = 15, **kwargs) -> requests.Response:
    """GET with a browser-like UA."""
    return requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout, **kwargs)
