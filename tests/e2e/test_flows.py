"""Click-through tests in a real browser. Run against a running app:

    E2E_BASE_URL=http://localhost:8000 pytest tests/e2e -q

Skipped when E2E_BASE_URL is not set (CI has no database with the replay data).
"""

import os

import pytest

BASE = os.environ.get("E2E_BASE_URL")
pytestmark = pytest.mark.skipif(not BASE, reason="set E2E_BASE_URL to run browser tests")


@pytest.fixture(scope="module")
def browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture()
def page(browser):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.set_default_timeout(60_000)
    yield pg
    ctx.close()


def test_every_page_loads_with_navigation(page):
    for path in ["/", "/alerts", "/priorities", "/whatif", "/model"]:
        page.goto(BASE + path, wait_until="networkidle")
        assert page.locator(".seg-main a").count() == 5, path
        assert page.locator(".rail-link").count() >= 5, path


def test_floor_lanes_tiles_and_filter(page):
    page.goto(BASE + "/", wait_until="networkidle")
    page.wait_for_selector(".tile")
    assert page.locator(".lane").count() == 3
    assert page.locator(".tile").count() == 10
    page.locator(".seg button", has_text="Healthy").click()
    page.wait_for_timeout(400)
    shown = page.locator(".tile:not(.hide)")
    assert shown.count() == page.locator(".tile.s-ok").count()
    page.locator(".seg button", has_text="All").click()
    page.wait_for_timeout(400)
    assert page.locator(".tile:not(.hide)").count() == 10


def test_machine_drawer_shows_reasons_and_trends(page):
    page.goto(BASE + "/", wait_until="networkidle")
    page.wait_for_selector(".tile")
    page.locator(".tile").first.click()
    page.get_by_text("Last readings").wait_for(state="visible")
    assert page.get_by_text("Why", exact=True).is_visible()
    page.get_by_label("Close").first.click()


def test_whatif_preset_changes_risk(page):
    page.goto(BASE + "/whatif", wait_until="networkidle")
    page.get_by_text("Likely failure").or_(page.get_by_text("No failure expected")).first.wait_for()
    before = page.locator(".pill").first.inner_text()
    page.get_by_role("button", name="Heavy load").click()
    from playwright.sync_api import expect

    expect(page.locator(".pill").first).not_to_have_text(before, timeout=20_000)


def test_model_page_shows_recall(page):
    page.goto(BASE + "/model", wait_until="networkidle")
    assert page.get_by_text("Recall").first.is_visible()
    assert page.locator("canvas").count() >= 2


def test_alerts_page_filters(page):
    page.goto(BASE + "/alerts", wait_until="networkidle")
    page.locator(".seg button", has_text="All").click()
    page.wait_for_timeout(800)
    assert page.get_by_text("Open", exact=True).first.is_visible()


def test_theme_toggle_and_about(page):
    page.goto(BASE + "/", wait_until="networkidle")
    page.get_by_label("Switch between light and dark theme").click()
    page.wait_for_selector("body.body--dark", timeout=10_000)
    page.get_by_label("About this project").first.click()
    page.get_by_text("Tech stack").wait_for(state="visible")
