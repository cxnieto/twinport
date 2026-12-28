# twinport

You rewrote an old web app. Does the new one do the same? twinport uses both at once, like a person would, and shows the shortest way to make them disagree.

![twinport lists the differences between an old PHP app and its rewrite, with the steps to see each one](docs/demo.gif)

```
POST /login_process.php
   status: 302 became 500
   location: 'index.php?error=1' became ''
   to see it: visit /index.php -> submit 0 (username='ana', password='xxxx… 73 letters')
```

That one is real. My PHP app accepted a 73-letter password because PHP quietly cuts it at 72 bytes. The Python library raises an error, so the rewritten login crashed.

## How it works

1. **Invents sessions** by looking at the old app: it follows its links, fills in its forms with ordinary and awkward values (`0`, 141 letters, `<b>`, a non-breaking space), repeats names, goes back and resubmits old forms.
2. **Plays each session three times**: twice on the old app and once on the new one. What the old app changes by itself, like form tokens, is noise and is ignored.
3. **Compares** status, redirects, cookie flags and the page by meaning: layout, attribute order and `&#039;` against `&#39;` do not count.
4. **Shrinks** each difference to the fewest steps that still show it.

It knows nothing about the language of either app. It only needs a URL, and a command that resets the data.

## The example: PHP to FastAPI

[`examples/bluex`](examples/bluex) has my microblogging app from university in PHP and its version in FastAPI. My first port looked finished. twinport found 11 differences in 100 sessions, with these causes ([the port](evals/first_port.py), [the output](evals/first-port.txt)):

- Passwords over 72 bytes crash login and sign-up.
- `"0"` is an empty value in PHP, so user "0" could register only in the new one.
- `delete_post.php` with `id=abc` answered 422 instead of redirecting.
- Opening a form's address directly answered 405 instead of redirecting.
- An expired form showed raw JSON instead of a message.

More rounds, after teaching it to press "back" and change query strings, found two more: an expired form sent after logging out, and `?error=` with no value. The finished port has 0 differences in 200 sessions (2,400 actions) with seeds it had not seen.

```powershell
git clone https://github.com/cxnieto/twinport
cd twinport
pip install -e ".[dev,example]"
twinport check examples/bluex/twinport.toml --sessions 100
```

It needs Python 3.11+ and PHP 8 with `pdo_sqlite` in your PATH. The example uses SQLite in both apps to avoid installing MySQL; the only PHP file I changed is `connection.php`.

## Would it notice if I broke something?

`python evals/regressions.py` breaks the finished port in 20 ways, one at a time, with 100 sessions each. It noticed **18 of 20**: missing escaping, a login that accepts any password, a logout that does nothing, a limit off by one, and so on.

It missed posts over 140 letters being accepted, and people deleting posts that are not theirs. Both need a rare combination that 100 random sessions did not hit. Zero differences means "I could not find any", not "there are none".

## Your own app

```toml
start = "/index.php"

[old]
url = "http://127.0.0.1:8091"
start = "php -S 127.0.0.1:8091 -t legacy"
reset = "python reset.py data/old.db"

[new]
url = "http://127.0.0.1:8092"
start = "python -m uvicorn app:app --port 8092"
reset = "python reset.py data/new.db"

[cookies]
PHPSESSID = "session"        # the same cookie with a new name
```

`twinport check app.toml --save found.json` writes the differences, and `twinport replay app.toml found.json` tells you which ones are fixed.

**With real use.** Random sessions miss what needs a rare combination. `twinport record app.toml real.json` opens the old app at another address and writes down what you, or a few testers, do in it. `twinport replay app.toml real.json` plays it against both:

```
different  visitor 1: 9 actions -> POST /login_process.php: status: 302 became 500
```

Passwords are replaced by others of the same length, and form tokens are not kept. The rest of what is typed is written as it is, so use test data. Each visitor is played alone, on fresh data.

`twinport serve app.toml` puts both apps behind one address. Add `moved = ["/feed.php", "/api/*"]` and those paths go to the new app while the rest stays on the old one.

## Limits

- **It does not translate code.** You, or a model, write the new version. This tells you if it is right.
- HTML apps with links and forms. It does not run JavaScript, so a single-page app needs another tool.
- Use a copy of the data. It submits every form it finds, including the ones that delete.
- `record` skips file uploads and requests made by JavaScript, and says how many.
- `serve` does not share logins between the two apps.
