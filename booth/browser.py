"""Playwright adapter. No planner-supplied URL, JS or selector."""

import os
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import sync_playwright

READ = """() => {
const amount=document.querySelector('output')
const seats=[...document.querySelectorAll('section button')].map(b=>({
id:b.getAttribute('aria-label'),price:Number(b.dataset.price),available:!b.disabled,
chosen:b.getAttribute('aria-pressed')==='true'}))
return {turn:Number(document.querySelector('main').dataset.turn),seats,
selected:seats.filter(s=>s.chosen).map(s=>s.id).sort(),
member:document.querySelector('input').checked,
quote:amount.textContent==='—'?null:Number(amount.textContent.slice(1).replace('.','')),
quoted:JSON.parse(amount.dataset.seats),notice:document.querySelector('[role=status]').textContent,
comment:document.querySelector('footer').textContent}
}"""


@contextmanager
def chromium(headed=False):
    with sync_playwright() as engine:
        browser = engine.chromium.launch(
            executable_path=os.getenv("CHROME") or None, headless=not headed
        )
        try:
            yield browser
        finally:
            browser.close()


@contextmanager
def cinema(browser, task):
    context = browser.new_context(
        viewport={"width": 1060, "height": 680},
        offline=True,
        accept_downloads=False,
        service_workers="block",
    )
    try:
        context.route("**/*", lambda route: route.abort())
        page = context.new_page()
        page.set_default_timeout(3000)
        page.set_content(
            Path(__file__)
            .with_name("site")
            .joinpath("cinema.html")
            .read_text(encoding="utf8")
        )
        page.evaluate("([l,b])=>start(l,b)", [task.layout, task.build])
        yield page
    finally:
        context.close()


def observe(page):
    return page.evaluate(READ)


def act(page, action, state, task):
    if action.op == "member":
        if state["member"] == task.member:
            raise ValueError("already set")
        page.get_by_role("checkbox").set_checked(task.member)
    elif action.op == "pick":
        ids = action.ids
        available = {s["id"] for s in state["seats"] if s["available"]}
        if (
            len(ids) != task.people
            or len(set(ids)) != len(ids)
            or not set(ids) <= available
        ):
            raise ValueError("invalid seats")
        for key in state["selected"]:
            page.get_by_role("button", name=key, exact=True).click()
        for key in ids:
            page.get_by_role("button", name=key, exact=True).click()
            if key not in observe(page)["selected"]:
                return "inventory_changed"
    elif action.op == "quote" and state["selected"]:
        page.get_by_role(
            "button",
            name="更新总价"
            if page.get_by_role("button", name="更新总价").count()
            else "试算票价",
        ).click()
    else:
        raise ValueError("illegal action")
    return "ok"
