"""Compares what two implementations answered, ignoring what the old one changes by itself."""

import difflib

from .page import flat


def noise(first, second):
    """Places that differ when the same implementation plays the same session twice, such as tokens."""
    names = set()
    for a, b in zip(first, second, strict=False):
        left, right = dict(flat(a.page)), dict(flat(b.page))
        names |= {place[1:] for place in left if place in right and left[place] != right[place] and place[2]}
    return names


def differences(old, new, ignore=frozenset(), rename=None):
    """Readable differences for one step. Empty if both answered the same."""
    out = []
    redirect = 300 <= old.status < 400 and 300 <= new.status < 400
    for name in ("status", "location") if redirect else ("status", "location", "kind"):
        if getattr(old, name) != getattr(new, name):
            out.append(f"{name}: {getattr(old, name)!r} became {getattr(new, name)!r}")
    before = {(rename or {}).get(k, k): v for k, v in old.cookies.items()}
    for cookie in sorted(set(before) & set(new.cookies)):
        if before[cookie] != new.cookies[cookie]:
            out.append(f"cookie {cookie}: {before[cookie]} became {new.cookies[cookie]}")
    if redirect or (old.status >= 500 and new.status >= 500):
        return out
    left, right = (["  ".join((p[1], p[2], v)) for p, v in flat(s.page) if p[1:] not in ignore] for s in (old, new))
    if left != right:
        changes = [d for d in difflib.ndiff(left, right) if d[0] in "+-"]
        out += [f"page: {'only in the old one' if d[0] == '-' else 'only in the new one'}: {' '.join(d[2:].split())}" for d in changes[:6]]
        if len(changes) > 6:
            out.append(f"page: and {len(changes) - 6} more lines")
    if "html" not in old.kind and old.body != new.body and old.kind == new.kind:
        out.append(f"body: {old.body[:80]!r} became {new.body[:80]!r}")
    return out
