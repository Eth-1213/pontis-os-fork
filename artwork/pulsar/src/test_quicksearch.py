"""Touch and keyboard checks for the standalone QuickSearch prototype."""
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

html = Path(__file__).resolve().parents[1] / "QuickSearch.html"


def check(page):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_content(html.read_text())
    assert not page.locator('[aria-label="Lanceur"], #qs-preview').count()
    page.locator(".qs-trigger").tap()
    field = page.locator("#qs-input")
    results = page.locator("#qs-list")
    names = page.locator(".qs-name")
    layout = "el => getComputedStyle(el).display"
    assert results.evaluate(layout) == "block"
    assert page.locator("#qs-filters button").all_text_contents() == [
        "Applications", "Fichiers"
    ]
    for term, expected in [("firfeox", "Firefox"), ("2*(3,5+1)", "9"), ("12 km en m", "12000 m")]:
        field.fill(term)
        assert names.first.inner_text() == expected
    field.fill("notes")
    for button, expected in [("apps", "Notes"), ("files", "Notes de projet.md")]:
        page.locator("#qs-" + button).tap()
        assert results.evaluate(layout) == "grid"
        assert names.all_text_contents() == [expected]
        field.fill("")
        assert names.count() >= 8
        page.locator("#qs-back").tap()
        assert results.evaluate(layout) == "block"
        assert field.input_value() == "notes"
    page.locator("#qs-files").tap()
    field.press("Enter")
    assert page.locator("section .inner h2").inner_text() == "Notes de projet.md"
    page.wait_for_function("!flight")
    page.locator('.pin[aria-label="Apps"]').tap()
    assert results.evaluate(layout) == "grid"
    page.locator(".qs-name", has_text="Firefox").tap()
    assert page.evaluate("v") == 5
    page.keyboard.press("Control+k")
    field.press("Escape")
    assert not page.locator("#qs").is_visible()
    assert page.evaluate("v") == 5
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for width, height in [(1024, 768), (390, 780)]:
            page = browser.new_page(viewport={"width": width, "height": height}, has_touch=True)
            page.set_default_timeout(4000)
            check(page)
            page.close()
        browser.close()
