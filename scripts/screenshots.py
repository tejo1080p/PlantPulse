"""Screenshots of the main pages at 1440x900 and 390x844, light (default) and dark, into docs/screenshots/.

Usage: python -m scripts.screenshots [base_url] [--only=floor,model]
"""

import pathlib
import sys

from playwright.sync_api import Page, sync_playwright

BASE = next((a for a in sys.argv[1:] if a.startswith("http")), "http://localhost:8000")
ONLY = next((a.split("=", 1)[1].split(",") for a in sys.argv[1:] if a.startswith("--only=")), None)
OUT = pathlib.Path("docs/screenshots")
SIZES = {"desktop": (1440, 900), "mobile": (390, 844)}
PAGES = {
    "floor": "/",
    "drawer": "/",
    "alerts": "/alerts",
    "priorities": "/priorities",
    "whatif": "/whatif",
    "model": "/model",
}


def prepare(page: Page, name: str) -> None:
    page.wait_for_timeout(1800)
    if name in ("floor", "drawer"):
        page.wait_for_selector(".tile", timeout=60_000)
        page.wait_for_timeout(8000)  # let a few readings arrive so the sparklines have a line
    if name == "drawer":
        page.wait_for_selector(".tile")
        for _ in range(3):
            page.locator(".tile").first.click()
            try:
                page.wait_for_selector(".side-panel", timeout=4000)
                break
            except Exception:
                continue
        page.wait_for_timeout(1500)
    if name == "whatif":
        page.get_by_role("button", name="Poor cooling").click()
        page.wait_for_timeout(1200)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for theme in ("light", "dark"):
            for size, (w, h) in SIZES.items():
                ctx = browser.new_context(viewport={"width": w, "height": h})
                page = ctx.new_page()
                page.goto(BASE + "/", wait_until="networkidle")
                if theme == "dark":
                    page.get_by_label("Switch between light and dark theme").click()
                    page.wait_for_timeout(500)
                for name, path in PAGES.items():
                    if ONLY and name not in ONLY:
                        continue
                    page.goto(BASE + path, wait_until="networkidle")
                    prepare(page, name)
                    file = OUT / f"{name}-{size}-{theme}.png"
                    page.evaluate("window.scrollTo(0, 0)")
                    page.screenshot(
                        path=str(file), full_page=(size == "desktop" and name in ("floor", "model", "whatif"))
                    )
                    print("saved", file)
                ctx.close()
        browser.close()


if __name__ == "__main__":
    main()
