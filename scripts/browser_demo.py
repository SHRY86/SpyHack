"""Optional development check using a local demo call. No transcript or names in output."""

from pathlib import Path

from playwright.sync_api import expect
from scripts.browser import run


def exercise(page, url):
    external = []
    errors = []
    page.on("pageerror", lambda exc: errors.append(getattr(exc, "name", "page error")))

    def guard(route):
        if route.request.url.startswith((url + "/", "blob:" + url + "/")):
            route.continue_()
        else:
            external.append(True)
            route.abort()

    page.route("**/*", guard)
    page.goto(url)
    page.check("#offline")
    assert page.is_disabled("#ai") and page.is_disabled("#publicData")
    sample = next(Path("recordings").glob("call_synthetic.*"))
    page.set_input_files("#file", sample)
    page.click("#analyse")
    page.locator("#results").wait_for(timeout=420000)
    assert page.locator(".risk .level").inner_text() == "HIGH"
    assert page.locator(".claimTable .b-false").count() > 0
    assert page.locator(".whereCard .level").inner_text() == "NOT DETERMINED"
    # Only capture the layout, keeping quotes and uploaded file names out of screenshots.
    page.screenshot(
        path="data/cache/call-view.png", mask=[page.locator("#resultTitle,.quote")]
    )
    page.locator(".claimTable button").first.click()
    assert page.locator("#player").evaluate("p => !p.paused")
    page.locator("#player").evaluate("p => p.pause()")
    assert page.locator(".vcell").count() > 0
    page.locator("#transcriptPanel input").fill("unlikely-to-match-xyz")
    assert not page.locator(".transcript .line:visible").count()
    page.locator("#transcriptPanel input").fill("")
    for ext in ("TXT", "SRT"):
        with page.expect_download() as download:
            page.get_by_text("Export " + ext, exact=True).click()
        assert download.value.path().stat().st_size > 10
    page.click("#tabSounds")
    page.wait_for_selector("#audiosetClasses option", state="attached")
    assert page.locator("#audiosetClasses option").count() >= 527
    page.fill(".soundForm input", "someone speaking")
    page.click(".soundForm button")
    page.wait_for_selector(".searchOut p", timeout=30000)
    page.click("#tabPlace")
    expect(page.locator("#areas")).to_contain_text("Not enough")
    page.click("#tabTranscript")
    edit = page.locator(".transcript .ghost").first
    edit.click()
    page.locator(".words").first.fill("A corrected line.")
    edit.click()
    page.get_by_text("Re-check corrections", exact=True).click()
    expect(page.locator(".risk .summary")).to_contain_text("Re-checked")
    page.click("#reportTab")
    assert "A corrected line." in page.locator("#summary").inner_text()
    assert not errors and not external, (errors, len(external))


if __name__ == "__main__":
    run(exercise)
