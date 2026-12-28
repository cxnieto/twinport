"""Turns an HTML response into comparable pieces, plus the links and forms a user could act on."""

import re
from html.parser import HTMLParser

VOID = {"input", "br", "hr", "img", "meta", "link", "source", "wbr"}
STAMP = re.compile(r"\b\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2})?")


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.parts, self.links, self.forms, self.fields = [], [], [], {}
        self.form = self.select = None
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        given = {k: v if v is not None else "" for k, v in attrs}
        self.parts.append((f"<{tag}>", tuple(sorted(given.items()))))
        if tag == "a" and given.get("href"):
            self.links.append(given["href"])
        elif tag == "form":
            self.form = {
                "action": given.get("action", ""),
                "method": given.get("method", "get").upper(),
                "fields": {},
                "hidden": {},
                "secret": set(),
            }
            self.forms.append(self.form)
        elif self.form is not None and given.get("name") and tag in ("input", "textarea", "select"):
            kind = "hidden" if given.get("type") == "hidden" else "fields"
            self.form[kind][given["name"]] = given.get("value", "")
            if given.get("type") == "password":
                self.form["secret"].add(given["name"])

    def handle_endtag(self, tag):
        if tag not in VOID:
            self.parts.append((f"</{tag}>", ()))
        if tag == "form":
            self.form = None

    def handle_data(self, data):
        text = STAMP.sub("<time>", " ".join(data.split()))
        if text:
            self.parts.append(("text", text))


def flat(page):
    """(place, value) pairs. The place does not depend on values, so noise can be recognized by place."""
    out = []
    for i, (kind, value) in enumerate(page.parts):
        if isinstance(value, tuple):
            label = dict(value).get("name") or dict(value).get("id") or ""
            out.append(((i, kind, ""), kind))
            out += [((i, kind, f"{label}@{name}"), v) for name, v in value]
        else:
            out.append(((i, kind, ""), value))
    return out
