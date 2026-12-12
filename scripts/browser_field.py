"""Opt-in local development smoke test. Read tune filenames only, no screenshots or providers."""

from pathlib import Path
import json
import socket
import threading
import time
import uvicorn
from playwright.sync_api import sync_playwright


def run():
    folder = Path("recordings").resolve()
    files = [
        (folder / row["file"]).resolve()
        for row in json.loads((folder / "manifest.json").read_text())
        if row["split"] == "tune"
    ]
    assert files and all(f.is_relative_to(folder) and f.is_file() for f in files)
    with socket.socket() as sock, sync_playwright() as p:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config("app.main:app", log_level="error"))
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        for _ in range(200):
            if server.started:
                break
            time.sleep(0.05)
        url = "http://127.0.0.1:" + str(sock.getsockname()[1])
        browser = p.chromium.launch()
        try:
            for i, file in enumerate(files):
                page = browser.new_page()
                page.route(
                    "**/*",
                    lambda route: route.continue_()
                    if route.request.url.startswith(url + "/")
                    else route.abort(),
                )
                page.goto(url)
                page.set_input_files("#file", file)
                assert not page.is_checked("#ai") and not page.is_checked("#publicData")
                page.click("#analyse")
                page.locator("#analyse:enabled").wait_for(timeout=1200000)
                assert page.is_visible("#results")
                page.locator("#player[src]").wait_for()
                assert page.locator(".lane").count() == 7
                page.click("#reportTab")
                assert page.is_visible("#summary")
                page.close()
                print("Completed", i + 1, flush=True)
        finally:
            browser.close()
            server.should_exit = True
            thread.join(3)


if __name__ == "__main__":
    run()
