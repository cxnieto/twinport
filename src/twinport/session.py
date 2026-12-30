"""A session is a list of user actions. The same list can be played against any implementation."""

from dataclasses import dataclass, field
from urllib.parse import urljoin, urlsplit

import httpx

from .page import Page


def brief(value: str | None) -> str:
    """A long value as its start and its length, because the length is usually the reason of the difference."""
    if value is None:
        return "not sent"
    return repr(value if len(value) <= 40 else f"{value[:4]}… {len(value)} letters")


@dataclass(frozen=True)
class Action:
    """`visit` a URL, follow the n-th `link`, `submit` the n-th form with some values replaced, or press `back`."""

    kind: str
    target: str | int
    values: tuple = ()
    drop: tuple = ()

    def __str__(self):
        extra = ", ".join([f"{k}={brief(v)}" for k, v in self.values] + [f"without {d}" for d in self.drop])
        return f"{self.kind} {self.target}" + (f" ({extra})" if extra else "")


@dataclass
class Seen:
    action: str
    method: str
    path: str
    status: int
    location: str
    kind: str
    cookies: dict
    page: Page = field(repr=False)
    body: str = field(repr=False)


def cookie_flags(response):
    out = {}
    for header in response.headers.get_list("set-cookie"):
        name, *flags = [p.strip() for p in header.split(";")]
        key, _, value = name.partition("=")
        kept = {f.lower() for f in flags if f.lower().split("=")[0] in ("httponly", "secure", "samesite", "path")}
        out[key] = ("cleared" if value in ("", "deleted") else "set", *sorted(kept))
    return out


class Player:
    def __init__(self, base):
        self.base = base.rstrip("/")
        self.http = httpx.Client(base_url=self.base, timeout=15, trust_env=False, limits=httpx.Limits(max_keepalive_connections=0))
        self.url, self.page, self.history = "/", Page(""), []

    def play(self, action):
        method, url, data = "GET", self.url, None
        if action.kind == "back":
            if len(self.history) < 2:
                return None
            self.url, self.page = self.history.pop(-2)
            return []
        if action.kind == "visit":
            url = action.target
        elif action.kind == "link":
            if action.target >= len(self.page.links):
                return None
            url = urljoin(self.url, self.page.links[action.target])
        else:
            if action.target >= len(self.page.forms):
                return None
            form = self.page.forms[action.target]
            method, url = form["method"], urljoin(self.url, form["action"] or self.url)
            filled = form["hidden"] | form["fields"] | dict(action.values)
            data = {k: v for k, v in filled.items() if v is not None and k not in action.drop}
        if not self.inside(url):
            return None
        seen = self.send(action, method, url, data)
        for _ in range(5):
            if not seen[-1].location or urlsplit(seen[-1].location).netloc:
                break
            seen += self.send(action, "GET", urljoin(self.url, seen[-1].location), None)
        self.history.append((self.url, self.page))
        return seen

    def inside(self, url):
        """Other sites, mail addresses and scripts are not part of the app, and nothing is sent to them."""
        to, home = urlsplit(url), urlsplit(self.base)
        return not to.scheme and not to.netloc or (to.scheme, to.netloc) == (home.scheme, home.netloc)

    def send(self, action, method, url, data):
        response = self.http.request(method, url, params=data if method == "GET" and data else None, data=data if method != "GET" else None)
        location = response.headers.get("location", "").removeprefix(self.base)
        kind = response.headers.get("content-type", "").split(";")[0]
        self.url = url
        self.page = Page(response.text if "html" in kind else "")
        path = urlsplit(url).path + (f"?{urlsplit(url).query}" if urlsplit(url).query else "")
        return [Seen(str(action), method, path, response.status_code, location, kind, cookie_flags(response), self.page, response.text)]

    def close(self):
        self.http.close()
