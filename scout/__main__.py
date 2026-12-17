import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import store
from .core import Brief
from .report import save


def main():
    p = argparse.ArgumentParser()
    p.add_argument("brief", nargs="?", type=Path, default=Path("samples/brief.json"))
    p.add_argument(
        "--mode", choices=["local", "student", "model", "team"], default="local"
    )
    p.add_argument("--live", action="store_true")
    p.add_argument("--retry", action="store_true")
    p.add_argument("--limit", type=int, choices=range(1, 61), default=60)
    p.add_argument("--one", action="store_true")
    p.add_argument("--profile", help="显式载入本地确认过的事实")
    a = p.parse_args()
    if a.mode in ("model", "team") and not a.live:
        p.error("模型模式需显式 --live，可能收费")
    brief = Brief.model_validate_json(a.brief.read_bytes())
    if a.one:
        brief.jobs = brief.jobs[:1]
    store.init()
    if a.profile:
        from .memory import recall

        brief = Brief.model_validate(
            brief.model_dump()
            | {"resume": "\n".join([brief.resume, *recall(a.profile)])}
        )
    key = store.submit(brief, a.mode)
    if a.retry:
        store.retry(key)
    if a.limit < 60:
        store.work(key, a.limit)
    else:
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(store.work, [key, key]))
    batch = store.status(key)
    path = Path(".runs") / key
    ok = save(batch, path)
    print(
        path,
        sum(r["state"] == "done" for r in batch["items"]),
        "/",
        len(batch["items"]),
    )
    if not ok:
        print("查看 audit.json。中断后重跑同一命令，失败项排错后加 --retry。")
    return int(any(r["state"] == "failed" for r in batch["items"]))


if __name__ == "__main__":
    raise SystemExit(main())
