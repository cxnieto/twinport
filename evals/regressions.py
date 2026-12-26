"""Breaks the finished port in 20 ways, one at a time, and counts how many twinport notices."""

import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

from twinport.check import check, load

ROOT = Path(__file__).resolve().parents[1]
APP, FEED, CREATE, LOGIN, REGISTER, BASE = "app.py", *(f"templates/{n}.html" for n in ("feed", "create", "login", "register", "base"))
BREAKS = [
    ("no length limit", APP, "or len(content) > 140", ""),
    ("limit off by one", APP, "len(content) > 140", "len(content) >= 140"),
    ("anyone can delete any post", APP, ' AND user_id = ?", (to_int(id), request.session["user_id"])', '", (to_int(id),)'),
    ("oldest first", APP, "ORDER BY posts.created_at DESC", "ORDER BY posts.created_at"),
    ("my feed shows everyone", APP, 'WHERE user_id = ? ORDER BY created_at DESC"', 'WHERE user_id > 0 * ? ORDER BY created_at DESC"'),
    ("text is not escaped", FEED, "{{ post.content }}", "{{ post.content | safe }}"),
    ("text is not trimmed", APP, "    content = trim(content)\n", ""),
    ("unicode spaces are trimmed", APP, 'text.strip(" \\t\\n\\r\\0\\x0b")', "text.strip()"),
    ("'0' is a valid post", APP, 'text in ("", "0")', 'text == ""'),
    ("form tokens are not checked", APP, "        raise Expired\n", "        pass\n"),
    ("login accepts any password", APP, 'if user and bcrypt.checkpw(secret(password), user["password"].encode()):', "if user:"),
    (
        "names are case-sensitive at login",
        APP,
        "SELECT * FROM users WHERE username = ?",
        "SELECT * FROM users WHERE username = ? COLLATE BINARY",
    ),
    ("duplicate names crash", APP, "SELECT id FROM users WHERE username = ?", "SELECT id FROM users WHERE username = ? COLLATE BINARY"),
    ("long passwords crash", APP, ".encode()[:72]", ".encode()"),
    ("logout does nothing", APP, "    request.session.clear()\n", ""),
    (
        "signed-in people see the login page",
        APP,
        '    if "user_id" in request.session:\n        return go("feed.php")\n    return page(request, "login.html"',
        '    return page(request, "login.html"',
    ),
    ("register does not sign in", APP, "    log_in(request, cursor.lastrowid, username)\n", ""),
    ("wrong message for a mismatch", REGISTER, '"mismatch": "Las contraseñas no coinciden."', '"mismatch": "El usuario ya existe."'),
    ("delete button on every post", FEED, "{% if session.user_id == post.user_id %}", "{% if session.user_id %}"),
    ("menu hides My feed", BASE, '<a href="my_feed.php">My feed</a>', ""),
]


def main(sessions):
    results = []
    for name, file, before, after in BREAKS:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "bluex"
            shutil.copytree(ROOT / "examples/bluex", folder, ignore=shutil.ignore_patterns("data", "__pycache__"))
            path = folder / "bluex" / file
            source = path.read_text(encoding="utf-8")
            assert before in source, name
            path.write_text(source.replace(before, after, 1), encoding="utf-8")
            old, new, config = load(folder / "twinport.toml")
            start = time.perf_counter()
            with old, new:
                found, _ = check(old, new, sessions, 12, 1000, config["start"], config["login"], stop_at=1)
            results.append({"break": name, "found": bool(found), "seconds": round(time.perf_counter() - start, 1)})
            results[-1] |= {"steps": len(found[0].actions), "says": found[0].details[0]} if found else {}
            print(results[-1], flush=True)
    print(f"{sum(r['found'] for r in results)} of {len(results)}")
    (ROOT / "evals/results.json").write_text(json.dumps(results, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 100)
