"""Plays the same sessions against the old and the new app and reduces every difference to its shortest form."""

import os
import shlex
import socket
import subprocess
import time
import tomllib
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from .compare import differences, noise
from .explore import invent
from .session import Action, Player


class App:
    """One implementation: how to start it, how to reset its data and where it listens."""

    def __init__(self, name, spec, folder):
        self.name, self.url, self.folder = name, spec["url"], folder
        self.start_command, self.reset_command = spec.get("start"), spec.get("reset")
        self.env = os.environ | {k: str(v) for k, v in spec.get("env", {}).items()}
        self.process, self.rename = None, {}

    def run(self, command, wait=True):
        args = shlex.split(command)
        if wait:
            return subprocess.run(args, cwd=self.folder, env=self.env, check=True, capture_output=True)
        return subprocess.Popen(args, cwd=self.folder, env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def __enter__(self):
        self.reset()
        if self.start_command:
            self.process = self.run(self.start_command, wait=False)
        where = urlsplit(self.url)
        for _ in range(200):
            with socket.socket() as s:
                if s.connect_ex((where.hostname, where.port or 80)) == 0:
                    return self
            time.sleep(0.05)
        self.__exit__()
        raise RuntimeError(f"the {self.name} app did not start at {self.url}")

    def __exit__(self, *_):
        if self.process:
            self.process.terminate()
            self.process.wait()

    def reset(self):
        if self.reset_command:
            self.run(self.reset_command)

    def play(self, actions):
        self.reset()
        player = Player(self.url)
        try:
            steps = []
            for action in actions:
                seen = player.play(action)
                steps.append(seen or [])
            return steps
        finally:
            player.close()


@dataclass
class Finding:
    actions: list
    where: str
    details: list
    seed: int

    @property
    def key(self):
        """Two findings with the same key are the same problem seen twice."""
        return self.where, tuple(d.split(":")[0] for d in self.details[:1]), self.details[0]


def load(path):
    config = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    folder = Path(path).resolve().parent
    logins = [
        Action("visit" if "visit" in s else "submit", s.get("visit", s.get("submit")), tuple(s.get("values", {}).items()))
        for s in config.get("login", [])
    ]
    old, new = App("old", config["old"], folder), App("new", config["new"], folder)
    old.rename = config.get("cookies", {})
    return old, new, config | {"login": logins}


def first_difference(old, new, actions):
    """(index, where, details) of the first step that differs, or None."""
    before, again, after = old.play(actions), old.play(actions), new.play(actions)
    ignore = noise([s for step in before for s in step], [s for step in again for s in step])
    for i, (a, b) in enumerate(zip(before, after, strict=True)):
        if len(a) != len(b) and not any(differences(x, y, ignore, old.rename) for x, y in zip(a, b, strict=False)):
            return i, f"{actions[i]}", [f"steps: {len(a)} responses became {len(b)}"]
        for x, y in zip(a, b, strict=False):
            found = differences(x, y, ignore, old.rename)
            if found:
                return i, f"{x.method} {x.path}", found
    return None


def shrink(old, new, actions, found):
    """Removes every action that is not needed to see the same difference."""
    index, where, details = found
    actions = actions[: index + 1]
    i = len(actions) - 2
    while i >= 0:
        shorter = actions[:i] + actions[i + 1 :]
        again = first_difference(old, new, shorter)
        if again and again[1] == where and again[2][0] == details[0]:
            actions, details = shorter[: again[0] + 1], again[2]
            i = min(i, len(actions) - 1)
        i -= 1
    return actions, where, details


def check(old, new, sessions=100, length=12, seed=0, start="/", logins=(), report=lambda *_: None, stop_at=None):
    findings, steps = {}, 0
    for number in range(sessions):
        old.reset()
        actions = invent(old.url, seed + number, length, start, logins)
        steps += len(actions)
        found = first_difference(old, new, actions)
        if found and first_difference(old, new, actions):
            key = (found[1], found[2][0])
            if key not in findings:
                findings[key] = Finding(*shrink(old, new, actions, found), seed + number)
        report(number + 1, len(findings))
        if stop_at and len(findings) >= stop_at:
            break
    unique = {}
    for finding in findings.values():
        unique.setdefault(finding.key, finding)
    return list(unique.values()), steps
