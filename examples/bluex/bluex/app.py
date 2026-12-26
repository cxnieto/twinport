"""BlueX in FastAPI. Answers like the PHP version, checked with twinport."""

import os
import re
import secrets
import sqlite3
from pathlib import Path

import bcrypt
from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

HERE = Path(__file__).parent
app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key=os.environ.get("SECRET_KEY") or secrets.token_hex(32), same_site="lax")
app.mount("/Style", StaticFiles(directory=HERE / "static"))
app.mount("/js", StaticFiles(directory=HERE / "static"))
templates = Jinja2Templates(HERE / "templates")


def connect():
    db = sqlite3.connect(os.environ["BLUEX_DB"], check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    try:
        yield db
    finally:
        db.close()


def page(request, name, **values):
    request.session.setdefault("csrf", secrets.token_hex(32))
    return templates.TemplateResponse(request, name, {"session": request.session, **values})


def go(url):
    return RedirectResponse(url, status_code=302)


class Expired(Exception):
    pass


class Anonymous(Exception):
    pass


@app.exception_handler(Anonymous)
def anonymous(*_):
    return go("index.php")


@app.exception_handler(Expired)
def expired(*_):
    return HTMLResponse("La sesión expiró. Vuelve atrás y recarga la página.", 403)


def check_token(request: Request, csrf: str = Form("")):
    if not secrets.compare_digest(request.session.get("csrf", "").encode(), csrf.encode()):
        raise Expired


def signed_in(request: Request):
    if "user_id" not in request.session:
        raise Anonymous


def trim(text):
    return text.strip(" \t\n\r\0\x0b")


def empty(text):
    return text in ("", "0")


def to_int(text):
    number = re.match(r"\s*[+-]?\d+", text)
    return int(number[0]) if number else 0


def secret(password):
    """bcrypt only uses 72 bytes. PHP cuts the rest, the Python library raises."""
    return trim(password).encode()[:72]


def log_in(request, user_id, username):
    request.session.update(user_id=user_id, username=username, csrf=secrets.token_hex(32))


@app.get("/")
@app.get("/index.php")
def login_page(request: Request, error: str | None = None):
    if "user_id" in request.session:
        return go("feed.php")
    return page(request, "login.html", error=error)


@app.get("/register.php")
def register_page(request: Request, error: str | None = None):
    if "user_id" in request.session:
        return go("feed.php")
    return page(request, "register.html", error=error)


@app.post("/register_process.php", dependencies=[Depends(check_token)])
def register(request: Request, username: str = Form(""), password: str = Form(""), password2: str = Form(""), db=Depends(connect)):
    username, password, password2 = trim(username), trim(password), trim(password2)
    if empty(username) or empty(password) or empty(password2):
        return go("register.php?error=empty")
    if password != password2:
        return go("register.php?error=mismatch")
    if db.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone():
        return go("register.php?error=exists")
    hashed = bcrypt.hashpw(secret(password), bcrypt.gensalt(10)).decode()
    cursor = db.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, hashed))
    db.commit()
    log_in(request, cursor.lastrowid, username)
    return go("feed.php")


@app.post("/login_process.php", dependencies=[Depends(check_token)])
def login(request: Request, username: str = Form(""), password: str = Form(""), db=Depends(connect)):
    user = db.execute("SELECT * FROM users WHERE username = ?", (trim(username),)).fetchone()
    if user and bcrypt.checkpw(secret(password), user["password"].encode()):
        log_in(request, user["id"], user["username"])
        return go("feed.php")
    return go("index.php?error=1")


@app.get("/logout.php")
def logout(request: Request):
    request.session.clear()
    return go("index.php")


@app.get("/feed.php")
def feed(request: Request, db=Depends(connect)):
    sql = "SELECT posts.*, users.username FROM posts JOIN users ON posts.user_id = users.id ORDER BY posts.created_at DESC"
    return page(request, "feed.html", title="Feed", posts=db.execute(sql).fetchall())


@app.get("/my_feed.php", dependencies=[Depends(signed_in)])
def my_feed(request: Request, db=Depends(connect)):
    sql = "SELECT posts.*, users.username FROM posts JOIN users ON posts.user_id = users.id WHERE user_id = ? ORDER BY created_at DESC"
    return page(request, "feed.html", title="My Feed", posts=db.execute(sql, (request.session["user_id"],)).fetchall())


@app.get("/create_tuit.php", dependencies=[Depends(signed_in)])
def create_page(request: Request):
    return page(request, "create.html")


@app.post("/post_process.php", dependencies=[Depends(signed_in), Depends(check_token)])
def create(request: Request, content: str = Form(""), db=Depends(connect)):
    content = trim(content)
    if empty(content) or len(content) > 140:
        return go("create_tuit.php")
    db.execute("INSERT INTO posts (user_id, content) VALUES (?, ?)", (request.session["user_id"], content))
    db.commit()
    return go("feed.php")


@app.post("/delete_post.php", dependencies=[Depends(signed_in), Depends(check_token)])
def delete(request: Request, id: str = Form("0"), db=Depends(connect)):
    db.execute("DELETE FROM posts WHERE id = ? AND user_id = ?", (to_int(id), request.session["user_id"]))
    db.commit()
    return go("feed.php")


@app.get("/login_process.php")
@app.get("/register_process.php")
def not_a_page():
    return go("feed.php")


@app.get("/post_process.php")
@app.get("/delete_post.php")
def not_a_page_either(request: Request):
    return go("feed.php" if "user_id" in request.session else "index.php")
