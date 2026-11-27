"""Capture one first-viewport screenshot for every Main Dashboard page."""

from __future__ import annotations

import os
import re
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from report_navigation import navigate_report


ROOT = Path(__file__).resolve().parents[1]
URL = os.environ.get("SPROUT_DASHBOARD_URL", "http://localhost:8503/?section=main")
PHASE = os.environ.get("SPROUT_CAPTURE_PHASE", "after")
OUTPUT = ROOT / "outputs" / "main_dashboard_review" / PHASE
PAGES = [
    "Parent Portal Reach",
    "Sprout Usage",
    "Entry & Journey",
    "Topics & Trends",
    "Repeated Questions",
    "Feedback Overview",
    "Explore Feedback Cases",
    "Operations & AI Quality",
]


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        )
        page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        page.set_default_timeout(30_000)
        page.goto(URL, wait_until="domcontentloaded")
        expect(page.get_by_role("heading", name="Portal Reach & Engagement", exact=True)).to_be_visible()
        metric_inventory: dict[str, list[dict[str, str]]] = {}

        if PHASE == "after":
            sidebar_colour = page.locator('section[data-testid="stSidebar"]').evaluate(
                "node => getComputedStyle(node).backgroundColor"
            )
            assert sidebar_colour == "rgb(24, 54, 79)", sidebar_colour
            period_select = page.locator('.st-key-global_filter_toolbar [data-testid="stSelectbox"]').first
            period_select.click()
            page.get_by_text("Last 7 available days", exact=True).click()
            expect(page.get_by_text(re.compile(r"02 Aug.*08 Aug 2026"))).to_be_visible()
            page.get_by_role("button", name="Clear All Filters", exact=True).click()
            expect(page.get_by_role("combobox", name="Period")).to_have_value("Last 90 available days")

        for index, name in enumerate(PAGES, start=1):
            if index > 1:
                navigate_report(page, name)
            expect(page.get_by_test_id("stMetricValue")).to_have_count(
                [5, 5, 5, 0, 3, 5, 0, 8][index - 1]
            )
            page.locator('[data-testid="stMain"]').evaluate("node => node.scrollTo(0, 0)")
            page.wait_for_timeout(350)
            page.screenshot(path=OUTPUT / f"{index:02d}_{slug(name)}.png", full_page=False)
            metric_inventory[name] = page.locator('[data-testid="stMetric"]').evaluate_all(
                """nodes => nodes.map(node => ({
                    label: node.querySelector('[data-testid="stMetricLabel"]')?.innerText.trim() || '',
                    value: node.querySelector('[data-testid="stMetricValue"]')?.innerText.trim() || ''
                }))"""
            )

        browser.close()

    (OUTPUT / "metric_inventory.json").write_text(
        json.dumps(metric_inventory, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Captured {len(PAGES)} Main Dashboard pages in {OUTPUT}")


if __name__ == "__main__":
    main()
