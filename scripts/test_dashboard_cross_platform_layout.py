"""Verify whole-canvas fit behavior at common OS-scale and browser-zoom viewports."""

from __future__ import annotations

import json
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
URL = "http://localhost:8503/?section=main"
OUTPUT = ROOT / "outputs" / "cross_platform_layout_review"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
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
VIEWPORTS = [
    {"name": "mac_chrome_1920x1080_dpr2", "width": 1920, "height": 1080, "dpr": 2},
    {"name": "windows_100pct_1920x1080", "width": 1920, "height": 1080, "dpr": 1},
    {"name": "windows_display_125pct", "width": 1536, "height": 864, "dpr": 1.25},
    {"name": "laptop_1366x768", "width": 1366, "height": 768, "dpr": 1},
    {"name": "browser_zoom_80pct_equivalent", "width": 2400, "height": 1350, "dpr": 1},
    {"name": "browser_zoom_125pct_equivalent", "width": 1536, "height": 864, "dpr": 1},
]


def main_state(page) -> dict:
    return page.evaluate(
        """() => {
          const main=document.querySelector('[data-testid="stMain"]');
          const root=document.querySelector('[data-testid="stAppViewContainer"]');
          const canvas=document.querySelector('[class*="st-key-main_page_canvas_"]');
          const mainRect=main.getBoundingClientRect(),r=canvas.getBoundingClientRect();
          const charts=[...canvas.querySelectorAll('[data-testid="stPlotlyChart"]')].map(wrapper=>{
            const chart=wrapper.querySelector('.js-plotly-plot');
            const box=wrapper.getBoundingClientRect(),layout=chart?._fullLayout;
            return {width:box.width,height:box.height,layoutWidth:layout?.width||0,
              layoutHeight:layout?.height||0,visible:box.width>0&&box.height>0};
          });
          return {
            viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio},
            document:{width:document.documentElement.clientWidth,height:document.documentElement.clientHeight,
              scrollWidth:document.documentElement.scrollWidth,scrollHeight:document.documentElement.scrollHeight},
            main:{x:mainRect.x,y:mainRect.y,width:main.clientWidth,height:main.clientHeight,
              scrollWidth:main.scrollWidth,scrollHeight:main.scrollHeight},
            canvas:{x:r.x,y:r.y,width:r.width,height:r.height,ratio:r.width/r.height},
            fit:getComputedStyle(root).getPropertyValue('--main-report-fit').trim(),
            charts
          };
        }"""
    )


def assert_main_fit(state: dict, profile: dict, page_name: str) -> None:
    assert state["viewport"]["width"] == profile["width"], (profile, state)
    assert state["viewport"]["height"] == profile["height"], (profile, state)
    assert state["viewport"]["dpr"] == profile["dpr"], (profile, state)
    assert abs(state["canvas"]["ratio"] - 16 / 9) < 0.02, (profile, page_name, state)
    assert state["main"]["scrollWidth"] <= state["main"]["width"] + 1, (profile, page_name, state)
    assert state["main"]["scrollHeight"] <= state["main"]["height"] + 1, (profile, page_name, state)
    assert state["document"]["scrollWidth"] <= state["document"]["width"] + 1, (profile, page_name, state)
    assert state["document"]["scrollHeight"] <= state["document"]["height"] + 1, (profile, page_name, state)
    assert state["canvas"]["x"] >= state["main"]["x"] - 1, (profile, page_name, state)
    assert state["canvas"]["x"] + state["canvas"]["width"] <= (
        state["main"]["x"] + state["main"]["width"] + 2
    ), (profile, page_name, state)
    assert state["canvas"]["y"] >= state["main"]["y"] - 1, (profile, page_name, state)
    assert state["canvas"]["y"] + state["canvas"]["height"] <= (
        state["main"]["y"] + state["main"]["height"] + 2
    ), (profile, page_name, state)
    if page_name == "Explore Feedback Cases":
        assert not state["charts"], (profile, page_name, state)
    else:
        assert state["charts"], (profile, page_name, state)
        assert all(chart["visible"] and chart["layoutWidth"] > 0 and chart["layoutHeight"] > 0
                   for chart in state["charts"]), (profile, page_name, state)
        assert all(abs(chart["layoutWidth"] - chart["width"]) <= 2
                   and abs(chart["layoutHeight"] - chart["height"]) <= 2
                   for chart in state["charts"]), (profile, page_name, state)


def beta_state(page) -> dict:
    return page.locator("iframe").evaluate(
        """frame=>{
          const d=frame.contentDocument,w=frame.contentWindow;
          const stage=d.querySelector('#report-stage'),canvas=d.querySelector('.report-canvas');
          const sr=stage.getBoundingClientRect(),cr=canvas.getBoundingClientRect();
          return {outer:{width:frame.clientWidth,height:frame.clientHeight},
            viewport:{width:w.innerWidth,height:w.innerHeight,dpr:w.devicePixelRatio},
            document:{width:d.documentElement.clientWidth,height:d.documentElement.clientHeight,
              scrollWidth:d.documentElement.scrollWidth,scrollHeight:d.documentElement.scrollHeight,
              bodyWidth:d.body.scrollWidth,bodyHeight:d.body.scrollHeight},
            outerMain:(()=>{const main=parent.document.querySelector('[data-testid="stMain"]');
              const r=main.getBoundingClientRect();return {x:r.x,width:main.clientWidth,
                height:main.clientHeight,scrollWidth:main.scrollWidth,scrollHeight:main.scrollHeight};})(),
            outerFrame:{x:frame.getBoundingClientRect().x,width:frame.clientWidth,
              height:frame.clientHeight},
            stage:{width:sr.width,height:sr.height,ratio:sr.width/sr.height},
            canvas:{width:cr.width,height:cr.height,ratio:cr.width/cr.height},
            transform:w.getComputedStyle(canvas).transform};
        }"""
    )


def assert_beta_fit(state: dict, profile: dict, page_name: str) -> None:
    assert state["viewport"]["dpr"] == profile["dpr"], (profile, page_name, state)
    assert abs(state["stage"]["ratio"] - 16 / 9) < 0.01, (profile, page_name, state)
    assert abs(state["canvas"]["ratio"] - 16 / 9) < 0.01, (profile, page_name, state)
    assert state["stage"]["width"] <= state["document"]["width"] + 1, (profile, page_name, state)
    assert state["stage"]["height"] <= state["document"]["height"] + 1, (profile, page_name, state)
    assert state["document"]["scrollWidth"] <= state["document"]["width"] + 1, (profile, page_name, state)
    assert state["document"]["bodyWidth"] <= state["document"]["width"] + 1, (profile, page_name, state)
    assert state["outerFrame"]["x"] >= state["outerMain"]["x"] - 1, (profile, page_name, state)
    assert state["outerFrame"]["x"] + state["outerFrame"]["width"] <= (
        state["outerMain"]["x"] + state["outerMain"]["width"] + 1
    ), (profile, page_name, state)
    assert state["outerMain"]["scrollWidth"] <= state["outerMain"]["width"] + 1, (
        profile, page_name, state
    )
    assert state["outerMain"]["scrollHeight"] <= state["outerMain"]["height"] + 1, (
        profile, page_name, state
    )


def assert_horizontal_date_labels(page, chart_key: str, max_labels: int = 4) -> None:
    labels = page.locator(
        f".st-key-chart_card_{chart_key} .xtick text"
    ).evaluate_all("elements => elements.map(element => element.getAttribute('transform') || '')")
    assert 3 <= len(labels) <= max_labels, (chart_key, labels)
    angles = [
        float(match.group(1))
        for transform in labels
        if (match := re.search(r"rotate\((-?\d+(?:\.\d+)?)", transform))
    ]
    assert all(abs(angle) <= 10 for angle in angles), (chart_key, angles)


def run_profile(browser, profile: dict) -> list[dict]:
    context = browser.new_context(
        viewport={"width": profile["width"], "height": profile["height"]},
        device_scale_factor=profile["dpr"],
    )
    page = context.new_page()
    page.set_default_timeout(30_000)
    page.goto(URL, wait_until="domcontentloaded")
    expect(page.get_by_role("heading", name=PAGES[0], exact=True)).to_be_visible()
    results: list[dict] = []

    for index, page_name in enumerate(PAGES):
        if index:
            page.get_by_role("button", name=re.compile(re.escape(page_name) + r"$")).click()
            expect(page.get_by_role("heading", name=page_name, exact=True)).to_be_visible()
        page.wait_for_timeout(300)
        if page_name == PAGES[0]:
            page.locator(
                '[class*="st-key-main_page_canvas_"] [data-testid="stPlotlyChart"]'
            ).first.wait_for()
        state = main_state(page)
        assert_main_fit(state, profile, page_name)
        if page_name == "Entry & Journey":
            assert_horizontal_date_labels(page, "conversation_activity")
        elif page_name == "Topics & Trends":
            assert_horizontal_date_labels(page, "question_volume_trend")
        elif page_name == "Operations & AI Quality":
            assert_horizontal_date_labels(page, "technical_response_time")
        page.screenshot(
            path=OUTPUT / f"{profile['name']}_main_{index + 1:02d}.png",
            full_page=False,
            scale="css",
        )
        results.append({"profile": profile["name"], "section": "Main", "page": page_name, **state})

    page.get_by_role("button", name=re.compile("Beta Testing")).click()
    expect(page.get_by_text("Two-page synthetic analytics visual proposal")).to_be_visible()
    frame = page.frame_locator("iframe")
    frame.locator("#page-title").wait_for()
    for page_name, page_key, index in [
        ("Parent Needs & Answerability", "questions", 1),
        ("Agent Performance & Failure Insights", "failures", 2),
    ]:
        if page_key == "failures":
            frame.locator('[data-page="failures"]').click()
            expect(frame.locator("#page-title")).to_have_text(page_name)
        page.wait_for_timeout(300)
        state = beta_state(page)
        assert_beta_fit(state, profile, page_name)
        page.screenshot(
            path=OUTPUT / f"{profile['name']}_beta_{index:02d}.png",
            full_page=False,
            scale="css",
        )
        results.append({"profile": profile["name"], "section": "Beta", "page": page_name, **state})

    context.close()
    print(f"PASS {profile['name']}: 8 Main pages and both Beta pages")
    return results


def run_resize_smoke(browser) -> list[dict]:
    page = browser.new_page(viewport={"width": 1366, "height": 768})
    page.set_default_timeout(30_000)
    page.goto(URL, wait_until="domcontentloaded")
    expect(page.get_by_role("heading", name=PAGES[0], exact=True)).to_be_visible()
    page.locator(
        '[class*="st-key-main_page_canvas_"] [data-testid="stPlotlyChart"]'
    ).first.wait_for()
    results = []

    for viewport in [
        {"width": 1366, "height": 768},
        {"width": 1920, "height": 1080},
        {"width": 1536, "height": 864},
    ]:
        page.set_viewport_size(viewport)
        page.wait_for_timeout(500)
        profile = {"name": f"resize_{viewport['width']}x{viewport['height']}", **viewport, "dpr": 1}
        state = main_state(page)
        assert_main_fit(state, profile, PAGES[0])
        results.append({"profile": profile["name"], "section": "Main resize", **state})

    page.get_by_role("button", name=re.compile("Beta Testing")).click()
    expect(page.get_by_text("Two-page synthetic analytics visual proposal")).to_be_visible()
    page.frame_locator("iframe").locator("#page-title").wait_for()
    for viewport in [
        {"width": 1366, "height": 768},
        {"width": 1920, "height": 1080},
        {"width": 1536, "height": 864},
    ]:
        page.set_viewport_size(viewport)
        page.wait_for_timeout(500)
        profile = {"name": f"resize_{viewport['width']}x{viewport['height']}", **viewport, "dpr": 1}
        state = beta_state(page)
        assert_beta_fit(state, profile, "Parent Needs & Answerability")
        results.append({"profile": profile["name"], "section": "Beta resize", **state})

    page.close()
    print("PASS: live resize transitions across laptop, 1920×1080, and 125% equivalent")
    return results


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=CHROME)
        results = [
            result
            for profile in VIEWPORTS
            for result in run_profile(browser, profile)
        ]
        results.extend(run_resize_smoke(browser))
        browser.close()
    (OUTPUT / "layout_audit.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"PASS: {len(results)} page states; screenshots and audit: {OUTPUT}")


if __name__ == "__main__":
    main()
