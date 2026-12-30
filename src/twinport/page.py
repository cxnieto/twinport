"""Turns an HTML response into comparable pieces, plus the links and forms a user could act on."""

import re
from html.parser import HTMLParser

VOID = {"input", "br", "hr", "img", "meta", "link", "source", "wbr"}
STAMP = re.compile(r"\b\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2})?")


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.parts, self.links, self.forms = [], [], []
        self.form = self.area = self.select = None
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
                "options": {},
                "buttons": set(),
            }
            self.forms.append(self.form)
        elif tag == "option" and self.select:
            self.offer(self.select, given.get("value", ""), "selected" in given or not self.form["options"].get(self.select))
        elif self.form is not None and given.get("name") and "disabled" not in given and tag in ("input", "textarea", "select", "button"):
            self.control(tag, given["name"], given)

    def offer(self, name, value, chosen):
        """One more value that a person can pick for this field."""
        self.form["options"].setdefault(name, []).append(value)
        self.form["fields"][name] = value if chosen else self.form["fields"].get(name)

    def control(self, tag, name, given):
        """What a browser would send. None is a field that is not sent, such as a box without its mark."""
        form, kind, value = self.form, given.get("type", "submit" if tag == "button" else "text").lower(), given.get("value", "")
        if tag == "select":
            self.select = name
            form["fields"][name] = None
        elif tag == "textarea":
            self.area = name
            form["fields"][name] = ""
        elif kind == "hidden":
            form["hidden"][name] = value
        elif kind in ("checkbox", "radio", "submit"):
            if kind == "checkbox":
                form["options"].setdefault(name, [None])
            if kind == "submit":
                form["buttons"].add(name)
            chosen = "checked" in given or kind == "submit" and len(form["buttons"]) == 1
            self.offer(name, value if "value" in given or kind == "submit" else "on", chosen)
        elif kind not in ("button", "reset", "image", "file"):
            form["fields"][name] = value
            if kind == "password":
                form["secret"].add(name)

    def handle_endtag(self, tag):
        if tag not in VOID:
            self.parts.append((f"</{tag}>", ()))
        if tag == "textarea":
            self.area = None
        elif tag in ("select", "form"):
            self.select = None
        if tag == "form":
            self.form = None

    def handle_data(self, data):
        if self.area and self.form:
            self.form["fields"][self.area] += data if self.form["fields"][self.area] else data.removeprefix("\n")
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
