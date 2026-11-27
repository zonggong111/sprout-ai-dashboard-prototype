"""Verify simultaneous chart availability and fixed page geometry."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

NAMES = ["Portal Reach & Engagement", "Sprout Usage & Journey", "Parent Needs",
         "Feedback & Quality", "Operations & AI Quality"]
CHARTS = [4, 5, 3, 2, 4]

def main():
    output = Path(__file__).resolve().parents[1] / "outputs" / "integrated_review"
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        for width, height in [(1440,810), (1440,900), (1366,768), (1920,1080)]:
            page = browser.new_page(viewport={"width":width,"height":height})
            page.goto("http://localhost:8503/?section=main")
            for index, name in enumerate(NAMES):
                page.get_by_test_id("stSidebar").get_by_role("button",name=name,exact=True).click()
                expect(page.get_by_role("heading",name=name,exact=True)).to_be_visible()
                page.get_by_role('button',name='Clear All Filters',exact=True).click()
                expect(page.locator('[data-testid="stPlotlyChart"]:visible')).to_have_count(CHARTS[index])
                expect(page.get_by_test_id("stException")).to_have_count(0)
                page.wait_for_timeout(1200)
                assert page.get_by_test_id("stMain").evaluate("e=>e.scrollHeight<=e.clientHeight+1"),name
                assert page.locator('[class*="st-key-bookmark_"]').count()==0
                outside = page.locator('[data-testid="stPlotlyChart"]').evaluate_all('''es=>es.flatMap(e=>{
                    const card=e.closest('[class*="st-key-chart_card_"]');
                    const a=e.getBoundingClientRect(),b=card.getBoundingClientRect();
                    return a.bottom>b.bottom+2 || a.right>b.right+2 ? [card.className] : [];
                })''')
                assert not outside, (name,outside)
                page.screenshot(path=output/f"{width}x{height}_{index+1}.png")
            page.close()
        browser.close()
    print("Passed five simultaneous analytical pages at four viewports.")

if __name__=="__main__":
    main()
