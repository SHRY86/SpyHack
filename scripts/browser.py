"""Chromium end-to-end test with simulated microphone and disposable screenshots."""

from pathlib import Path
import socket
import os
import json
from unittest.mock import patch
import httpx
import threading
import time
import uvicorn
from playwright.sync_api import sync_playwright, expect
from tests.test_media import wav


def exercise(page, url):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "request",
        lambda r: errors.append(r.url)
        if r.url.startswith("http") and not r.url.startswith(url)
        else None,
    )
    shots = Path("data/cache")
    shots.mkdir(exist_ok=True, parents=True)

    def shot(name):
        page.screenshot(path=shots / (name + ".png"))
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), name

    page.goto(url)
    shot("upload")
    assert page.title()=="GoldenEar · Dial Another Day"
    assert page.locator(".mark").evaluate("e=>e.naturalWidth>0")
    page.check("#offline")
    for key in ("ai","publicData","flights"):
        assert page.is_disabled("#"+key)
    page.uncheck("#offline")
    assert 0 == (
        page.locator(
            "#upload button,#upload select,#upload input:not([type=file])"
        ).evaluate_all("(els)=>els.filter(e=>e.offsetHeight<40).length")
    )
    page.click("#reportTab")
    shot("empty")
    page.click("#uploadTab")
    page.click("#analyse")
    expect(page.locator("#status")).to_contain_text("Choose")
    page.set_input_files(
        "#file", {"name": "tone.wav", "mimeType": "audio/wav", "buffer": wav()}
    )

    def delayed(file, claims, online, ai, progress, **options):
        for i in range(20):
            progress(i, "Running locally")
            time.sleep(0.1)
        return {}

    with patch("app.stream.analyse", delayed):
        page.click("#analyse")
        expect(page.locator("#status")).to_contain_text("Running locally")
        page.click("#cancel")
        expect(page.locator("#status")).to_contain_text("Cancelled")
        expect(page.locator("#analyse")).to_be_enabled()
    page.fill("#who", "<img src=x>")
    page.click("#analyse")
    expect(page.locator("#verdicts")).to_contain_text("CAN'T TELL")
    assert not page.locator("#verdicts img").count()
    expect(page.locator("#sources")).to_contain_text("Off · local interpretation")
    # The browser still goes through the real API. Block all provider traffic with fixtures.
    fake_plan = {
        "claims": [
            {
                "quote": "It is raining",
                "source": "notes",
                "check": "weather",
                "supporting": ["WX"],
                "opposing": [],
                "explanation": "local variation",
            }
        ]
    }
    response = httpx.Response(
        200,
        request=httpx.Request("POST", "https://example.org/chat"),
        json={"choices": [{"message": {"content": json.dumps(fake_plan)}}]},
    )
    weather = dict(
        hourly=dict(
            time=["2024-01-01T01:00"], rain=[1], precipitation=[1], snowfall=[0]
        )
    )
    with (
        patch.dict(
            os.environ,
            LLM_API_KEY="fake-browser-key",
            LLM_MODEL="test",
            LLM_ENDPOINT="https://example.org/chat",
        ),
        patch("app.assistant.httpx.post", return_value=response) as api,
        patch("app.sources.get_json", return_value=weather) as met,
    ):
        page.fill("#where", "Leeds")
        page.fill("#notes", "It is raining")
        page.fill("#when", "2024-01-01T00:05")
        page.check("#ai")
        page.check("#publicData")
        page.click("#analyse")
        expect(page.locator("#verdicts")).to_contain_text("LIKELY")
        expect(page.locator("#verdicts")).to_contain_text("AI reviewed")
        expect(page.locator("#ai")).not_to_be_checked()
        assert "fake-browser-key" not in page.content()
        assert api.call_count == met.call_count == 1
    page.click("#demo")
    expect(page.locator("#resultTitle")).to_contain_text(
        "Generated demo", timeout=20000
    )
    expect(page.locator("#verdicts")).to_contain_text("SUPPORTED")
    shot("evidence")
    page.click("#tabAudio")
    page.locator("#events button").first.click()
    for _ in range(50):
        if page.locator("#player").evaluate("(el)=>el.currentTime>0"):
            break
        page.wait_for_timeout(100)
    assert page.locator("#player").evaluate("(el)=>el.currentTime>0")
    assert page.locator(".lane").count() == 7
    page.locator(".lane button").last.click()
    expect(page.locator("#highlight")).to_be_visible()
    page.locator("#zoom").press("ArrowRight")
    expect(page.locator("#pan")).to_be_enabled()
    page.locator("#wave").click(position={"x": 160, "y": 20})
    page.locator("#viewer").evaluate("(el)=>el.scrollIntoView()")
    page.locator("#db").press("ArrowRight")
    page.locator("#spectrum").hover()
    expect(page.locator("#probe")).to_contain_text("dBFS")
    expect(page.locator("#dbValue")).to_have_text("74 dB")
    shot("explorer")
    page.locator("#events button").filter(has_text="Music · agreed").first.click()
    expect(page.locator("#alternatives")).to_contain_text("PANNS")
    page.fill("#correction", "Reviewer heard chimes")
    page.locator("#correctForm button").click()
    expect(page.locator("#verdicts")).to_contain_text("disputed during review")
    page.click("#viewer summary")
    page.click("#separate")
    expect(page.locator("#preview")).to_be_visible()
    page.click("#reportTab")
    page.fill("#feedback", "Called back independently")
    page.click("#reviewTable summary")
    assert page.locator("#matrix tr").count() > 0
    grade = page.locator("#matrix select")
    grade.nth(0).select_option(index=1)
    grade.nth(1).select_option(index=2)
    grade.nth(4).select_option("Fits")
    page.click("#reviewTable summary")
    page.evaluate("window.print = () => {}")
    page.click("#print")
    page.emulate_media(media="print")
    expect(page.locator("#sheet")).to_contain_text("SHA-256")
    import re

    assert (
        len(re.findall(rb"/Type\s*/Page\b", page.pdf(prefer_css_page_size=True))) == 1
    )
    page.emulate_media(media="screen")
    with page.expect_download() as download:
        page.click("#download")
    text = download.value.path().read_text()
    assert all(
        s in text
        for s in (
            "SHA-256",
            "GENERATED DEMO",
            "Called back",
            "B3 ·",
            "Competing hypotheses",
            "SUPPORTED",
            "Secrecy",
            "Reviewer heard chimes",
            "Disputed by reviewer",
        )
    )
    shot("report")
    page.click("#liveTab")
    expect(page.locator("#start")).to_be_disabled()
    page.check("#consent")
    page.click("#start")
    expect(page.locator("#updates")).to_contain_text("0:0", timeout=12000)
    shot("live")
    page.click("#stop")
    page.locator(".liveSpec").click(position={"x":4,"y":60})
    page.get_by_label("Seconds shown").press("ArrowRight")
    page.get_by_text("Replay from cursor", exact=True).click()
    page.get_by_text("Stop replay", exact=True).click()
    page.get_by_placeholder("Filter log").fill("no-such-entry-1234")
    assert not page.locator(".liveLog li").count()
    page.get_by_placeholder("Filter log").fill("")
    for kind in ["JSON", "CSV"]:
        with page.expect_download() as log_file:
            page.get_by_text("Export "+kind,exact=True).click()
        assert log_file.value.path().stat().st_size>30
    page.click("#reportTab")
    expect(page.locator("#summary")).to_contain_text("PCM16")
    page.click("#uploadTab")
    page.click("#liveTab")
    page.select_option("#source", "tab")
    page.evaluate("navigator.mediaDevices.getDisplayMedia=undefined")
    page.check("#consent")
    page.click("#start")
    expect(page.locator("#updates")).to_contain_text("unavailable")
    expect(page.locator("#uploadTab")).to_be_enabled()
    page.evaluate(
        "()=>{navigator.mediaDevices.getDisplayMedia=({audio})=>navigator.mediaDevices.getUserMedia({audio})}"
    )
    page.check("#consent")
    page.click("#start")
    expect(page.locator("#updates")).to_contain_text("0:0", timeout=12000)
    page.click("#stop")
    page.click("#uploadTab")
    page.set_viewport_size({"width": 390, "height": 844})
    shot("mobile")
    assert not errors, errors


def run(check=exercise):
    with socket.socket() as sock, sync_playwright() as p:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config("app.main:app", log_level="warning"))
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        for _ in range(200):
            if server.started:
                break
            time.sleep(0.05)
        browser = p.chromium.launch(
            args=[
                "--use-fake-device-for-media-stream",
                "--use-fake-ui-for-media-stream",
            ]
        )
        try:
            page = browser.new_page(viewport={"width": 1366, "height": 850})
            check(page, "http://127.0.0.1:" + str(sock.getsockname()[1]))
            print("Browser passed", browser.version)
        finally:
            browser.close()
            server.should_exit = True
            thread.join(timeout=3)


if __name__ == "__main__":
    run()
