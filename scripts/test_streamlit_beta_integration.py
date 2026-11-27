"""Browser verification for the live Streamlit Beta Testing integration."""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import sync_playwright


URL = "http://localhost:8503/?section=beta"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
OUTPUT = Path(__file__).resolve().parents[1] / "outputs" / "beta_testing_final_review" / "streamlit_beta_integration.png"
PAGE01_OUTPUT = OUTPUT.with_name("streamlit_beta_page01.png")
PAGE02_OUTPUT = OUTPUT.with_name("streamlit_beta_page02.png")
PAGE01_OUTCOME_OUTPUT = OUTPUT.with_name("streamlit_beta_page01_outcome_selected.png")
PAGE02_AGENT_OUTPUT = OUTPUT.with_name("streamlit_beta_page02_agent_selected.png")
PAGE02_DRIVER_OUTPUT = OUTPUT.with_name("streamlit_beta_page02_driver_selected.png")


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=CHROME)
        page = browser.new_page(viewport={"width": 1366, "height": 768})
        page.set_default_timeout(15_000)
        page.goto(URL, wait_until="domcontentloaded")
        print("Loaded live Streamlit URL", flush=True)

        page.get_by_role("button", name=re.compile("Main Dashboard")).wait_for()
        page.get_by_role("button", name=re.compile("Beta Testing")).wait_for()
        assert page.get_by_text("Two-page synthetic analytics visual proposal").is_visible()
        print("Verified outer section navigation", flush=True)

        iframe_count = page.locator("iframe").count()
        print(f"Iframes: {iframe_count}", flush=True)
        for index in range(iframe_count):
            iframe = page.locator("iframe").nth(index)
            print(
                index,
                "src=", iframe.get_attribute("src"),
                "srcdoc_length=", len(iframe.get_attribute("srcdoc") or ""),
                "title=", iframe.get_attribute("title"),
                flush=True,
            )
        page.screenshot(path=OUTPUT.with_name("streamlit_beta_debug.png"), full_page=True)

        frame = page.frame_locator("iframe")
        frame.locator("#page-title").wait_for()
        assert frame.locator("#page-title").inner_text() == "Parent Needs & Answerability"
        assert frame.locator(".nav-item").count() == 2
        iframe_geometry = page.locator("iframe").evaluate(
            """node => {
              const rect=node.getBoundingClientRect();
              const main=document.querySelector('[data-testid="stMain"]');
              return {width:rect.width,height:rect.height,mainClient:main.clientHeight,mainScroll:main.scrollHeight};
            }"""
        )
        assert iframe_geometry["height"] <= 810
        assert iframe_geometry["height"] <= iframe_geometry["width"] * .5625 + 2, iframe_geometry
        assert iframe_geometry["mainClient"] == iframe_geometry["mainScroll"] == 768, iframe_geometry
        page.evaluate("""() => {document.activeElement?.blur(); window.scrollTo(0,0); document.querySelectorAll('[data-testid="stMain"],section[data-testid="stSidebar"]').forEach(node=>node.scrollTo(0,0));}""")
        frame.locator("body").evaluate("""() => {document.activeElement?.blur(); window.scrollTo(0,0); document.querySelector('#report-stage')?.scrollTo(0,0); document.querySelector('.report-main')?.scrollTo(0,0);}""")
        page.screenshot(path=PAGE01_OUTPUT, full_page=False)
        print("Verified Page 01", flush=True)

        topic = frame.locator('[data-select-type="topic"][data-select-value="Healthy Eating"]')
        assert topic.locator(".bar-value").inner_text() == "10"
        topic.click()
        assert "10 matching records" in frame.locator(".filter-context").inner_text()
        print("Verified Page 01 interaction", flush=True)

        frame.locator("#reset-filters").click()
        outcome = frame.locator('[data-select-type="outcome"][data-select-value="Direct answer"]')
        outcome.click()
        assert "18 matching records" in frame.locator(".filter-context").inner_text()
        assert int(frame.locator('[data-select-type="topic"][data-select-value="Healthy Eating"] .bar-value').inner_text()) > 0
        assert "18 matching synthetic Question IDs" in frame.locator(".table-note").inner_text()
        page.screenshot(path=PAGE01_OUTCOME_OUTPUT, full_page=False)
        print("Verified Page 01 outcome interaction", flush=True)

        frame.locator("#reset-filters").click()
        frame.locator('[data-page="failures"]').click()
        assert frame.locator("#page-title").inner_text() == "Agent Performance & Failure Insights"
        page.evaluate("""() => {document.activeElement?.blur(); window.scrollTo(0,0); document.querySelectorAll('[data-testid="stMain"],section[data-testid="stSidebar"]').forEach(node=>node.scrollTo(0,0));}""")
        frame.locator("body").evaluate("""() => {document.activeElement?.blur(); window.scrollTo(0,0); document.querySelector('#report-stage')?.scrollTo(0,0); document.querySelector('.report-main')?.scrollTo(0,0);}""")
        page.screenshot(path=PAGE02_OUTPUT, full_page=False)
        agent = frame.locator('[data-select-type="agent"][data-select-value="Information Agent"]')
        expected_agent = re.search(r"(\d+)/(\d+)", agent.inner_text())
        assert expected_agent
        agent.click()
        assert f"{expected_agent.group(1)} matching records" in frame.locator(".filter-context").inner_text()
        page.screenshot(path=PAGE02_AGENT_OUTPUT, full_page=False)
        assert frame.locator("#test-type-filter").count() == 1
        assert frame.locator("#validation-filter").count() == 1
        assert frame.locator("#pattern-filter").count() == 1
        assert frame.locator("#failed-subtopic-filter").count() == 1
        print("Verified Page 02 interaction", flush=True)

        frame.locator("#reset-filters").click()
        driver = frame.locator('.driver-label[data-select-value="Personalisation issues"]')
        driver.click()
        assert "Personalisation issues" in frame.locator(".evidence-table tbody").inner_text()
        page.screenshot(path=PAGE02_DRIVER_OUTPUT, full_page=False)

        page.evaluate("document.activeElement?.blur(); window.scrollTo(0,0)")
        frame.locator("body").evaluate("document.activeElement?.blur(); window.scrollTo(0,0)")
        page.wait_for_timeout(100)
        page.screenshot(path=OUTPUT, full_page=False)

        page.get_by_role("button", name=re.compile("Main Dashboard")).click()
        page.get_by_role("button", name=re.compile("Portal Reach & Engagement")).wait_for()
        assert page.get_by_role("button", name=re.compile("Sprout Usage & Journey")).is_visible()

        page.get_by_role("button", name=re.compile("Beta Testing")).click()
        page.get_by_text("Two-page synthetic analytics visual proposal").wait_for()
        page.frame_locator("iframe").locator("#page-title").wait_for()

        browser.close()

    print("PASS: live Streamlit navigation and both Beta pages")
    print(f"URL: {URL}")
    print(f"Screenshot: {OUTPUT}")
    print(f"Page screenshots: {PAGE01_OUTPUT}, {PAGE01_OUTCOME_OUTPUT}, {PAGE02_OUTPUT}, {PAGE02_AGENT_OUTPUT}, {PAGE02_DRIVER_OUTPUT}")


if __name__ == "__main__":
    main()
