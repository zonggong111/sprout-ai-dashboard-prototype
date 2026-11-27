"""Shared navigation adapter for browser tests of the five-page report."""

from playwright.sync_api import expect


VIEWS = {
    "Parent Portal Reach": ("Portal Reach & Engagement", None),
    "Sprout Usage": ("Sprout Usage & Journey", "Usage"),
    "Entry & Journey": ("Sprout Usage & Journey", "Journey"),
    "Topics & Trends": ("Parent Needs", "Topic Trends"),
    "Repeated Questions": ("Parent Needs", "Recurring Questions"),
    "Feedback Overview": ("Feedback & Quality", "Overview"),
    "Explore Feedback Cases": ("Feedback & Quality", "Cases"),
    "Operations & AI Quality": ("Operations & AI Quality", None),
}


def navigate_report(page, view):
    title, bookmark = VIEWS[view]
    page.get_by_test_id("stSidebar").get_by_role("button", name=title, exact=True).click()
    expect(page.get_by_role("heading", name=title, exact=True)).to_be_visible()
    integrated = title in {"Sprout Usage & Journey", "Parent Needs", "Feedback & Quality"}
    slug = "".join(char if char.isalnum() else "_" for char in view.lower())
    slug = "_".join(part for part in slug.split("_") if part)
    expect(page.locator(".st-key-main_page_canvas_integrated" if integrated else f".st-key-main_page_canvas_{slug}")).to_be_visible()
