import http.server
import json
import threading

import pytest

from twinport.check import App, first_difference, shrink
from twinport.compare import differences, noise
from twinport.front import handler
from twinport.page import Page
from twinport.record import Recorder
from twinport.session import Action, Seen


def seen(body, status=200, location="", cookies=None):
    return Seen("visit /", "GET", "/", status, location, "text/html", cookies or {}, Page(body), body)


def test_layout_and_time_do_not_matter():
    assert not differences(seen("<p>hi\n  there</p> <i>2026-01-01 10:00:00</i>"), seen("<p>hi there</p><i>2026-02-02 11:11:11</i>"))


def test_escaping_is_compared_by_meaning():
    assert not differences(seen("<p>it&#039;s</p>"), seen("<p>it&#39;s</p>"))
    assert differences(seen("<p>&lt;b&gt;</p>"), seen("<p><b></p>"))


def test_what_the_old_app_changes_by_itself_is_noise():
    form = '<form action="x" method="post"><input type="hidden" name="csrf" value="{}"><input type="hidden" name="id" value="{}"></form>'
    ignore = noise([seen(form.format("aaa", 1))], [seen(form.format("bbb", 1))])
    assert not differences(seen(form.format("aaa", 1)), seen(form.format("zzz", 1)), ignore)
    assert differences(seen(form.format("aaa", 1)), seen(form.format("zzz", 2)), ignore)


def test_cookie_flags_are_compared_and_names_can_change():
    old, new = seen("", cookies={"PHPSESSID": ("set", "httponly")}), seen("", cookies={"session": ("set",)})
    assert differences(old, new, rename={"PHPSESSID": "session"})
    assert not differences(old, seen("", cookies={"session": ("set", "httponly")}), rename={"PHPSESSID": "session"})


@pytest.fixture
def site():
    servers = []

    def start(reply):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                body = reply(self.path).encode()
                self.send_response(200)
                self.send_header("content-type", "text/html")
                self.send_header("content-length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_):
                pass

        return serve(Handler)

    def serve(kind):
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), kind)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return f"http://127.0.0.1:{server.server_port}"

    start.handler = serve
    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


def test_a_difference_is_reduced_to_the_steps_that_matter(site, tmp_path):
    old = App("old", {"url": site(lambda path: "<a href='/a'>a</a>")}, tmp_path)
    new = App("new", {"url": site(lambda path: "<b>x</b>" if path == "/bad" else "<a href='/a'>a</a>")}, tmp_path)
    actions = [Action("visit", "/"), Action("link", 0), Action("visit", "/bad"), Action("visit", "/")]
    found = first_difference(old, new, actions)
    assert found[0] == 2
    assert shrink(old, new, actions, found)[0] == [Action("visit", "/bad")]


def test_the_front_sends_each_path_to_its_app(site):
    import httpx

    front = site.handler(handler(site(lambda p: "old"), site(lambda p: "new"), ["/feed", "/api/*"]))
    with httpx.Client(trust_env=False) as client:
        assert [client.get(front + p).text for p in ("/", "/feed", "/feed?x=1", "/api/1")] == ["old", "new", "new", "new"]


def test_long_values_are_told_by_their_length():
    said = str(Action("submit", 0, (("username", "ana"), ("password", "x" * 73))))
    assert said == "submit 0 (username='ana', password='xxxx… 73 letters')"


FORM = """<a href="/x">x</a><form action="/other" method="post"></form>
<form action="/login" method="post"><input type="hidden" name="csrf" value="{}"><input name="user">
<input type="password" name="word"><input type="checkbox" name="stay" value="1"></form>"""


class Answer:
    url = "http://old.test/login"

    def __init__(self, text="", location=None):
        self.text = text
        self.headers = {"content-type": "text/html"} | ({"location": location} if location else {})


def test_what_a_person_does_becomes_a_session(tmp_path):
    recorder = Recorder(tmp_path / "real.json")
    html = {"accept": "text/html", "content-type": "application/x-www-form-urlencoded"}
    [(_, cookie)] = recorder(html, "GET", "/login?a=1", b"", Answer(FORM.format("t1")))
    me = html | {"cookie": cookie.split(";")[0]}
    assert recorder({"accept": "image/png", "cookie": me["cookie"]}, "GET", "/logo.png", b"", Answer()) == []
    recorder(me, "POST", "/login", b"csrf=t1&user=ana&word=clave123", Answer(location="/home?ok=1"))
    recorder(me, "GET", "/home?ok=1", b"", Answer("<p>hi</p>"))
    recorder(me, "GET", "/x", b"", Answer())
    recorder(me, "POST", "/upload", b"zz", Answer())
    text = (tmp_path / "real.json").read_text("utf-8")
    [visitor] = json.loads(text)
    assert "clave123" not in text and "t1" not in text and recorder.skipped == 1
    assert visitor["actions"] == [
        ["visit", "/login?a=1", {}, []],
        ["submit", 1, {"user": "ana", "word": "1secretx"}, ["stay"]],
        ["visit", "/x", {}, []],
    ]


def test_the_same_password_is_replaced_in_the_same_way(tmp_path):
    recorder = Recorder(tmp_path / "real.json")
    a, b, c = recorder.hide("one long password"), recorder.hide("two"), recorder.hide("one long password")
    assert a == c != b and len(a) == 17 and len(b) == 3
