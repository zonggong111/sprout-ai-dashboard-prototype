"""Exercise real Plotly clicks and the fixed detail view against local Streamlit."""

import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from report_navigation import navigate_report


def main():
    output = Path(__file__).resolve().parents[1] / "outputs" / "main_interaction_review"
    output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1366, "height": 768})
        page.goto(os.environ.get("SPROUT_URL", "http://localhost:8503/?section=main"))
        expect(page.get_by_test_id("stSidebar").locator('[class*="st-key-nav_report_"] button')).to_have_count(5)

        def navigate(name):
            navigate_report(page, name)

        def chart_bar(card, index):
            bar = page.locator(f".st-key-chart_card_{card} .barlayer .point path").nth(index)
            expect(bar).to_be_visible()
            page.locator(f".st-key-chart_card_{card} .main-svg").first.wait_for()
            page.wait_for_timeout(900)
            box = bar.bounding_box()
            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            page.mouse.move(x, y)
            page.mouse.click(x, y)

        def detail(label, filename, evidence):
            page.get_by_role("button", name=label, exact=True).first.click()
            expect(page.locator(".st-key-main_detail_body")).to_be_visible()
            expect(page.get_by_role("button", name="Back to overview")).to_be_visible()
            expect(page.locator(".st-key-main_detail_body").get_by_text(evidence, exact=True)).to_be_visible()
            if label == "Metric traceability":
                panel = page.locator(".st-key-main_detail_body").bounding_box()
                assert panel["y"] > page.viewport_size["height"] / 2, panel
            assert page.get_by_test_id("stMain").evaluate("(el) => el.scrollHeight <= el.clientHeight + 1")
            page.screenshot(path=output / filename)
            page.get_by_role("button", name="Back to overview").click()
            expect(page.locator(".st-key-main_detail_body")).to_have_count(0)

        def verify_date_scope(name, metric):
            navigate(name)
            value = page.get_by_test_id("stMetric").filter(has_text=metric).get_by_test_id("stMetricValue")
            baseline = value.inner_text()
            page.get_by_role("combobox", name="Period").click()
            page.get_by_role("option", name="Last 7 available days", exact=True).click()
            expect(value).not_to_have_text(baseline)
            page.get_by_role("radio", name="Day", exact=True).click()
            expect(page.get_by_role("radio", name="Day", exact=True)).to_be_checked()
            page.get_by_role("button", name="Clear All Filters").click()
            expect(value).to_have_text(baseline)

        navigate("Parent Portal Reach")
        point = page.locator(".st-key-chart_card_portal_usage_trend .scatterlayer .points path").nth(3)
        expect(point).to_be_visible()
        box = point.bounding_box()
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        expect(page.get_by_role("combobox", name="Period")).to_have_value("Custom")
        page.get_by_role("button", name="Clear All Filters").click()
        expect(page.get_by_role("combobox", name="Period")).to_have_value("Last 90 available days")
        verify_date_scope("Sprout Usage", "Unique Sprout users")
        navigate("Topics & Trends")
        chart_bar("topic_distribution", 9)
        expect(page.get_by_role("combobox", name="Topic trend")).to_have_value("Healthy Eating / Nutrition")
        expect(page.locator('.st-key-repeated_metrics').get_by_test_id('stMetricValue').first).to_have_text('4')
        expect(page.locator('.st-key-repeated_metrics').get_by_test_id('stMetricValue').nth(1)).to_have_text('18')
        page.get_by_role("radio", name="Month", exact=True).click()
        expect(page.get_by_role("radio", name="Month", exact=True)).to_be_checked()
        expect(page.locator('.st-key-chart_card_question_volume_trend .xtitle')).to_have_text('Month')
        expect(page.get_by_role("combobox", name="Question cluster")).to_be_visible()
        expect(page.get_by_role("combobox", name="Topic trend")).to_have_value("Healthy Eating / Nutrition")
        page.mouse.move(20,20)
        page.screenshot(path=output/'topic_filters_clusters.png')
        page.get_by_role("button", name="Clear All Filters").click()
        expect(page.get_by_role("combobox", name="Topic trend")).to_have_value("Top 3 topics")
        navigate("Entry & Journey")
        entries = page.get_by_test_id("stMetric").filter(has_text="Entered Sprout AI").get_by_test_id("stMetricValue")
        original_entries = entries.inner_text()
        chart_bar("entry_performance", 3)
        expect(entries).not_to_have_text(original_entries)
        page.get_by_role("button", name="Clear All Filters").click()
        expect(entries).to_have_text(original_entries)
        navigate("Repeated Questions")
        chart_bar("repeated_clusters", 1)
        expect(page.get_by_role("combobox", name="Question cluster")).to_have_value(
            "Is my child's height normal for their age?"
        )
        page.get_by_role("combobox", name="Question cluster").click()
        page.get_by_role("option", name="How active should my child be each day?", exact=True).click()
        expect(page.locator(".st-key-chart_card_repeated_cluster_review .grouped-item")).to_have_count(1)
        expect(page.locator('.st-key-chart_card_repeated_cluster_review')).to_contain_text('How active')
        expect(page.locator('.st-key-chart_card_repeated_cluster_review')).to_contain_text('How many minutes of physical activity should a primary school child get?')
        page.screenshot(path=output/'cluster_variants.png')
        detail("View all clusters and example phrasings", "clusters.png", "Example phrasings")
        navigate("Feedback Overview")
        chart_bar("feedback_balance", 0)
        expect(page.get_by_text("Positive selected", exact=True)).to_be_visible()
        chart_bar("feedback_balance", 1)
        expect(page.get_by_text("Most common reasons for negative feedback", exact=True)).to_be_visible()
        detail("Metric traceability", "traceability.png", "Stable prototype mapping aligned to the available reviewed metrics crosswalk. Shown and Partial use bundled synthetic data; Proposed and Requires Validation are not production claims.")
        chart_bar("feedback_reasons", 2)
        expect(page.locator(".st-key-integrated_cases")).to_be_visible()
        expect(page.get_by_role('combobox', name='Feedback reason', exact=True)).to_have_value('Not relevant')
        expect(page.locator('.st-key-feedback_case_list')).to_contain_text('Parent question')
        expect(page.locator('.st-key-feedback_case_list')).to_contain_text('AI response')
        page.mouse.move(20,20)
        page.screenshot(path=output/'feedback_reason_filters_evidence.png')
        detail("View full case", "feedback_case.png", "Parent asked")
        detail("Advanced matrix view", "feedback_matrix.png", "Question Category × Feedback Reason")
        verify_date_scope("Operations & AI Quality", "Total Token Usage")
        browser.close()
    print('PASS: real chart clicks, dependent counts/evidence, date/grain/reset, and detail navigation.')


if __name__ == "__main__":
    main()
