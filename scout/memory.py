"""User-entered, expiring resume evidence. Never auto-save model suggestions."""

import argparse
import time

from .store import db, init


def remember(profile, text, days):
    if (
        not text.strip()
        or len(text) > 300
        or len(text.splitlines()) != 1
        or not 1 <= days <= 365
    ):
        raise ValueError("需要单行事实和 1 至 365 天有效期")
    with db() as q:
        q(
            "INSERT INTO facts VALUES(?,?,?) ON CONFLICT(profile,text) DO UPDATE SET expires=excluded.expires",
            profile,
            text,
            time.time() + days * 86400,
        )


def recall(profile):
    with db() as q:
        return [
            r["text"]
            for r in q(
                "SELECT text FROM facts WHERE profile=? AND expires>? ORDER BY text",
                profile,
                time.time(),
            ).fetchall()
        ]


def forget(profile):
    with db() as q:
        q("DELETE FROM facts WHERE profile=?", profile)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("profile")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--add")
    g.add_argument("--forget", action="store_true")
    p.add_argument("--days", type=int, default=30)
    a = p.parse_args()
    init()
    if a.add:
        remember(a.profile, a.add, a.days)
    if a.forget:
        forget(a.profile)
    print(recall(a.profile))
