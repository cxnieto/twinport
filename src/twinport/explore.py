"""Invents sessions by using the old app: what it links to and which forms it shows."""

import random
from urllib.parse import urljoin, urlsplit

from .session import Action, Player

TEXTS = ["hello", "", " ", "0", "  padded  ", "\u00a0", "ñandú 🦆", "<b>bold</b>", 'it\'s "quoted" & done', "a" * 140, "é" * 140, "b" * 141]
TEXTS += ["line one\r\nline two", "null", "-1", "\t"]
NAMES = ["ana", "Ana", "luis", "0", "eva ", "<i>x</i>", "o'neil", "josé"]
SECRETS = ["clave1", "clave1 ", "0", "x" * 72, "x" * 73, "ñ" * 40, ""]


def value_for(name, rng, memory):
    """Same names and passwords come back often, so sessions reach logins, duplicates and wrong passwords."""
    low = name.lower()
    pool = SECRETS if "pass" in low else NAMES if any(k in low for k in ("user", "name", "mail")) else TEXTS
    key = "secret" if pool is SECRETS else low
    if key in memory and rng.random() < 0.75:
        return memory[key]
    memory[key] = rng.choice(pool)
    return memory[key]


def next_action(page, known, rng, memory):
    roll = rng.random()
    if page.forms and roll < 0.55:
        index = rng.randrange(len(page.forms))
        form = page.forms[index]
        values = tuple((f, rng.choice(form["options"][f]) if f in form["options"] else value_for(f, rng, memory)) for f in form["fields"])
        drop = ()
        if rng.random() < 0.08:
            names = [*form["fields"], *form["hidden"]]
            drop = (rng.choice(names),) if names else ()
        elif form["hidden"] and rng.random() < 0.08:
            values += ((rng.choice(list(form["hidden"])), rng.choice(["1", "2", "999", "abc", ""])),)
        return Action("submit", index, values, drop)
    if page.links and roll < 0.85:
        return Action("link", rng.randrange(len(page.links)))
    if roll < 0.9:
        return Action("back", "")
    url = rng.choice(sorted(known))
    if "?" in url and rng.random() < 0.5:
        url = url.rpartition("=")[0] + "=" + rng.choice(["", "0", "zzz", "%3Cb%3E"])
    return Action("visit", url)


def invent(base, seed, length, start="/", logins=()):
    """Plays a random session against `base` and returns its actions. `known` grows with every URL seen."""
    rng, memory, player = random.Random(seed), {}, Player(base)
    known, actions = {start}, [Action("visit", start)]
    if logins and rng.random() < 0.5:
        actions += logins
    try:
        for action in actions:
            player.play(action)
        while len(actions) < length:
            if "?" in player.url:
                known.add(player.url)
            for link in [*player.page.links, *(f["action"] for f in player.page.forms if f["action"])]:
                to = urlsplit(urljoin(player.url, link))
                if player.inside(to.geturl()) and to.path:
                    known.add(to.path + (f"?{to.query}" if to.query else ""))
            action = next_action(player.page, known, rng, memory)
            if player.play(action) is None:
                continue
            actions.append(action)
    finally:
        player.close()
    return actions
