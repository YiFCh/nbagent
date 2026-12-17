import os
import socket
import threading
import time

import uvicorn

from booth import app
from booth.browser import chromium


def test_console(monkeypatch, tmp_path):
    monkeypatch.setattr(app, "root", tmp_path)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(app.app, log_level="error", ws="none"))
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        try:
            with chromium() as b:
                page = b.new_page(viewport={"width": 1390, "height": 1090})
                for _ in range(100):
                    if server.started:
                        break
                    time.sleep(0.03)
                page.goto(f"http://127.0.0.1:{sock.getsockname()[1]}")
                page.locator("#go").click()
                page.get_by_text("发现价格偏差", exact=False).first.wait_for()
                page.wait_for_function("document.querySelector('img').naturalWidth > 0")
                assert "55.02" in page.locator("#desc").inner_text()
                if os.getenv("CAPTURE_SAMPLE") == "1":
                    page.screenshot(path="evidence/console.png", full_page=True)
                page.locator("#steps button").first.click()
                assert "search" in page.locator("#effect").inner_text()
                page.reload()
                page.locator("summary").click()
                page.locator("#history button").first.click()
                assert "58.02" in page.locator("#desc").inner_text()
        finally:
            server.should_exit = True
            thread.join(timeout=5)
