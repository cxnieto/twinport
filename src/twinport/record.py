"""Stands in front of the old app while people use it, and writes down what they do as sessions that can be played again."""

import json
import re
import uuid
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urljoin, urlsplit

from .page import Page

COOKIE = "twinport_visitor"


def short(url):
    parts = urlsplit(url)
    return (parts.path or "/") + (f"?{parts.query}" if parts.query else "")


class Recorder:
    """What is typed in a password field is replaced by another text of the same length, always the same for the same one."""

    def __init__(self, out, keep_passwords=False):
        self.out, self.keep = Path(out), keep_passwords
        self.visitors, self.secrets, self.skipped = {}, {}, 0

    def __call__(self, headers, method, path, body, answer):
        found = re.search(rf"{COOKIE}=(\w+)", headers.get("cookie", ""))
        name = found[1] if found else uuid.uuid4().hex[:12]
        me = self.visitors.setdefault(name, {"actions": [], "url": "/", "page": Page(""), "next": None})
        # Styles, pictures and scripts are not something that a person does.
        if method == "POST" or "text/html" in headers.get("accept", ""):
            self.see(me, headers, method, path, body)
            kind, moved = answer.headers.get("content-type", ""), answer.headers.get("location")
            me["url"], me["page"] = path, Page(answer.text if "html" in kind else "")
            me["next"] = short(urljoin(str(answer.url), moved)) if moved else None
            self.write()
        return [] if found else [("set-cookie", f"{COOKIE}={name}; Path=/; HttpOnly; SameSite=Lax")]

    def see(self, me, headers, method, path, body):
        if method == "GET":
            if path != me["next"]:  # the player follows redirects by itself
                me["actions"].append(["visit", path, {}, []])
            return
        if "urlencoded" not in headers.get("content-type", ""):
            self.skipped += 1
            return
        sent = dict(parse_qsl(body.decode("utf-8", "replace"), keep_blank_values=True))
        forms = [
            (sum(sent.get(k) == v for k, v in f["hidden"].items()), -i)
            for i, f in enumerate(me["page"].forms)
            if f["method"] == method and short(urljoin(f"http://x{me['url']}", f["action"] or me["url"])) == path
        ]
        if not forms:
            self.skipped += 1
            return
        index = -max(forms)[1]
        form = me["page"].forms[index]
        given = form["hidden"] | form["fields"]
        # A token is different in each visit, so what the page had filled in is left for the page to fill in.
        values = {k: self.hide(v) if k in form["secret"] else v for k, v in sent.items() if given.get(k) != v}
        me["actions"].append(["submit", index, values, [k for k in given if k not in sent]])

    def hide(self, value):
        if self.keep or not value:
            return value
        if value not in self.secrets:
            self.secrets[value] = f"{len(self.secrets) + 1}secret".ljust(len(value), "x")[: max(len(value), 1)]
        return self.secrets[value]

    def write(self):
        data = [
            {"where": f"visitor {i}", "details": [f"{len(v['actions'])} actions"], "actions": v["actions"]}
            for i, v in enumerate((v for v in self.visitors.values() if v["actions"]), 1)
        ]
        self.out.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")


def record(app, port, out, keep_passwords=False):
    from .front import handler

    recorder = Recorder(out, keep_passwords)
    with app:
        server = ThreadingHTTPServer(("127.0.0.1", port), handler(app.url, app.url, [], recorder))
        print(f"Use the old app at http://127.0.0.1:{port} and press Ctrl+C at the end")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            server.server_close()
    count = sum(len(v["actions"]) for v in recorder.visitors.values())
    print(f"\n{count} actions in {out}" + (f". {recorder.skipped} could not be written down" if recorder.skipped else ""))
    return 0 if count else 1
