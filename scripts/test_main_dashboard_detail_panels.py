"""Verify fixed-canvas detail buttons across the live Main Dashboard."""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
URL = "http://localhost:8503/?section=main"
OUTPUT = ROOT / "outputs" / "main_dashboard_final_review"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
VIEWPORT = {"width": 1366, "height": 768}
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


def screenshot(page, name: str) -> None:
    page.locator('[data-testid="stMain"]').evaluate("node => node.scrollTo(0, 0)")
    page.wait_for_timeout(150)
    page.screenshot(path=OUTPUT / name, full_page=True)


def report_state(page) -> dict:
    return page.evaluate(
        """() => {
          const main=document.querySelector('[data-testid="stMain"]');
          const canvas=document.querySelector('[class*="st-key-main_page_canvas_"]');
          const rect=element=>{const r=element.getBoundingClientRect();return {
            x:r.x,y:r.y,width:r.width,height:r.height
          };};
          const canvasRect=canvas.getBoundingClientRect();
          const mainRect=main.getBoundingClientRect();
          return {
            viewport:{width:innerWidth,height:innerHeight},
            documentHeight:document.documentElement.scrollHeight,
            documentScrollY:scrollY,
            mainClientHeight:main.clientHeight,
            mainScrollHeight:main.scrollHeight,
            mainScrollTop:main.scrollTop,
            mainWidth:main.clientWidth,
            canvas:rect(canvas),
            canvasAspectRatio:canvasRect.width/canvasRect.height,
            canvasWidthRatio:canvasRect.width/mainRect.width,
            canvasClientHeight:canvas.clientHeight,
            canvasScrollHeight:canvas.scrollHeight
          };
        }"""
    )


def assert_unchanged_canvas(before: dict, after: dict) -> None:
    assert after["documentHeight"] == before["documentHeight"], (before, after)
    assert after["documentScrollY"] == before["documentScrollY"], (before, after)
    assert after["mainClientHeight"] == before["mainClientHeight"], (before, after)
    assert after["mainScrollHeight"] == before["mainScrollHeight"], (before, after)
    assert after["mainScrollTop"] == before["mainScrollTop"], (before, after)
    assert after["canvas"] == before["canvas"], (before, after)
    assert after["canvasClientHeight"] == before["canvasClientHeight"], (before, after)


def assert_horizontal_date_labels(page, chart_key: str) -> None:
    labels = page.locator(
        f".st-key-chart_card_{chart_key} .xtick text"
    ).evaluate_all("elements => elements.map(element => element.getAttribute('transform') || '')")
    assert len(labels) >= 3, (chart_key, labels)
    angles = [
        float(match.group(1))
        for transform in labels
        if (match := re.search(r"rotate\((-?\d+(?:\.\d+)?)", transform))
    ]
    assert all(abs(angle) <= 10 for angle in angles), (chart_key, angles)


def open_and_close(page, trigger, *, screenshot_name: str | None = None) -> dict:
    expect(trigger).to_be_visible()
    page.wait_for_timeout(250)
    before = report_state(page)
    chart_selector = (
        '[class*="st-key-main_page_canvas_"] [data-testid="stPlotlyChart"]:visible'
    )
    charts_before = page.locator(chart_selector).evaluate_all(
        "elements => elements.filter(element => !element.closest('[class*=\"st-key-report_detail_panel_\"]')).length"
    )
    label = trigger.inner_text().strip()
    trigger.click()
    close_trigger = page.get_by_role("button", name=f"Close {label}", exact=True)
    expect(close_trigger).to_be_visible()
    page.wait_for_timeout(400)
    panel = page.locator('[class*="st-key-report_detail_panel_"]')
    panel.wait_for()
    after_open = report_state(page)
    assert_unchanged_canvas(before, after_open)

    panel_rect = panel.bounding_box()
    button_rect = close_trigger.bounding_box()
    assert panel_rect and button_rect
    assert panel_rect["y"] + panel_rect["height"] <= button_rect["y"] + 2, (
        label,
        panel_rect,
        button_rect,
    )
    assert panel_rect["height"] <= 230, panel_rect
    charts_after = page.locator(chart_selector).evaluate_all(
        "elements => elements.filter(element => !element.closest('[class*=\"st-key-report_detail_panel_\"]')).length"
    )
    assert charts_after == charts_before, (label, charts_before, charts_after)

    if screenshot_name:
        screenshot(page, screenshot_name)

    table_scroller = panel.locator(".dvn-scroller.stDataFrameGlideDataEditor")
    if table_scroller.count():
        overflow = table_scroller.evaluate("node => getComputedStyle(node).overflowY")
        assert overflow in {"auto", "scroll"}, overflow

    close_trigger.click()
    expect(page.get_by_role("button", name=label, exact=True)).to_be_visible()
    expect(panel).to_have_count(0)
    assert_unchanged_canvas(before, report_state(page))
    return after_open


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=CHROME)
        page = browser.new_page(viewport=VIEWPORT, device_scale_factor=1)
        page.set_default_timeout(30_000)
        page.goto(URL, wait_until="domcontentloaded")
        expect(page.get_by_role("heading", name="Parent Portal Reach", exact=True)).to_be_visible()
        page.wait_for_timeout(800)
        baseline = report_state(page)
        assert baseline["viewport"] == VIEWPORT, baseline
        assert baseline["mainClientHeight"] == baseline["mainScrollHeight"] == VIEWPORT["height"], baseline
        assert baseline["documentHeight"] == VIEWPORT["height"], baseline
        assert abs(baseline["canvasAspectRatio"] - 16 / 9) < 0.02, baseline
        assert baseline["canvasWidthRatio"] >= 0.97, baseline
        screenshot(page, "canvas_01_parent_portal_reach_1366x768.png")

        validation = page.get_by_role("button", name="Metrics awaiting source validation", exact=True)
        open_and_close(
            page,
            validation,
            screenshot_name="parent_portal_source_validation_open_laptop.png",
        )
        traceability = page.get_by_role("button", name="Metric traceability", exact=True)
        traceability_state = open_and_close(
            page,
            traceability,
            screenshot_name="parent_portal_metric_traceability_open_laptop.png",
        )
        metric_table = page.locator(
            '[class*="st-key-report_detail_panel_"] .dvn-scroller.stDataFrameGlideDataEditor'
        )
        traceability.click()
        metric_table.wait_for()
        table_state = metric_table.evaluate(
            """node => {
              const max=node.scrollHeight-node.clientHeight;
              node.scrollTop=Math.min(110,max);
              return {client:node.clientHeight,scroll:node.scrollHeight,top:node.scrollTop,
                overflow:getComputedStyle(node).overflowY};
            }"""
        )
        assert table_state["scroll"] > table_state["client"], table_state
        assert table_state["top"] > 0 and table_state["overflow"] in {"auto", "scroll"}, table_state
        assert report_state(page)["mainScrollHeight"] == baseline["mainScrollHeight"]
        screenshot(page, "parent_portal_metric_traceability_scrolled_laptop.png")
        page.get_by_role("button", name="Close Metric traceability", exact=True).click()

        checked: list[str] = []
        for page_index, page_name in enumerate(PAGES[1:], start=2):
            page.get_by_role("button", name=re.compile(re.escape(page_name) + r"$")).click()
            expect(page.get_by_role("heading", name=page_name, exact=True)).to_be_visible()
            page.locator('[class*="st-key-report_detail_open_"]').first.wait_for()
            page.wait_for_timeout(500)
            before_page = report_state(page)
            assert_unchanged_canvas(baseline, before_page)
            assert abs(before_page["canvasAspectRatio"] - 16 / 9) < 0.02, before_page
            assert before_page["canvasWidthRatio"] >= 0.97, before_page
            slug = re.sub(r"[^a-z0-9]+", "_", page_name.lower()).strip("_")
            screenshot(page, f"canvas_{page_index:02d}_{slug}_1366x768.png")
            if page_name == "Entry & Journey":
                assert_horizontal_date_labels(page, "conversation_activity")
            elif page_name == "Topics & Trends":
                assert_horizontal_date_labels(page, "question_volume_trend")
            elif page_name == "Operations & AI Quality":
                assert_horizontal_date_labels(page, "technical_response_time")
            wrappers = page.locator('[class*="st-key-report_detail_open_"]')
            keys = wrappers.evaluate_all(
                """elements => elements.map(element =>
                  [...element.classList].find(name => name.startsWith("st-key-report_detail_open_"))
                ).filter(Boolean)"""
            )
            labels: set[str] = set()
            full_case_checked = False
            for key in dict.fromkeys(keys):
                trigger = page.locator(f".{key} button")
                if not trigger.count():
                    continue
                label = trigger.inner_text().strip()
                if label in labels:
                    continue
                if label == "View full case" and full_case_checked:
                    continue
                labels.add(label)
                if label == "View full case":
                    full_case_checked = True
                open_and_close(page, trigger)
                checked.append(f"{page_name}: {label}")
            assert labels, f"No detail buttons found on {page_name}"

        browser.close()

    print("PASS: fixed 16:9 canvas and internally scrollable details at 1366 × 768")
    print(f"Metric Traceability state: {traceability_state}")
    print(f"Metric Traceability table scroll: {table_state}")
    print("Detail buttons checked:")
    for label in checked:
        print(f"- {label}")
    print(f"Screenshots: {OUTPUT}")


if __name__ == "__main__":
    main()
