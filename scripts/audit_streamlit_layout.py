"""Audit page fit and text overflow at the 1440 × 810 reference viewport."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
URL = os.environ.get("SPROUT_DASHBOARD_URL", "http://localhost:8503/?section=main")
PHASE = os.environ.get("SPROUT_AUDIT_PHASE", "before")
OUTPUT = ROOT / "outputs" / "main_dashboard_fit_audit" / PHASE
VIEWPORT_WIDTH = int(os.environ.get("SPROUT_VIEWPORT_WIDTH", "1440"))
VIEWPORT_HEIGHT = int(os.environ.get("SPROUT_VIEWPORT_HEIGHT", "810"))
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
VISIBLE_CHARTS = [4, 2, 3, 2, 1, 2, 0, 4]


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    audit: dict[str, dict[str, object]] = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        )
        page = browser.new_page(
            viewport={"width": VIEWPORT_WIDTH, "height": VIEWPORT_HEIGHT}, device_scale_factor=1
        )
        page.set_default_timeout(30_000)
        page.goto(URL, wait_until="domcontentloaded")
        expect(page.get_by_role("heading", name=PAGES[0], exact=True)).to_be_visible()

        for index, name in enumerate(PAGES, start=1):
            if index > 1:
                page.get_by_role("button", name=re.compile(re.escape(name) + "$"), exact=False).click()
                expect(page.get_by_role("heading", name=name, exact=True)).to_be_visible()
            rendered_charts = page.locator('[data-testid="stPlotlyChart"]:visible:has(.main-svg)')
            expect(rendered_charts).to_have_count(VISIBLE_CHARTS[index - 1], timeout=30_000)
            page.locator('[data-testid="stMain"]').evaluate("node => node.scrollTo(0,0)")
            page.wait_for_timeout(500)
            result = page.evaluate(
                r"""() => {
                  const main=document.querySelector('[data-testid="stMain"]');
                  const content=document.querySelector('[data-testid="stMainBlockContainer"]') || main;
                  const visible=el=>{const s=getComputedStyle(el),r=el.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&r.width>0&&r.height>0;};
                  const candidates=[...document.querySelectorAll('h1,h2,h3,h4,p,label,button,th,td,[data-testid="stMetricLabel"],[data-testid="stMetricValue"]')].filter(visible);
                  const topBlock=content.querySelector(':scope > [data-testid="stVerticalBlock"]') || content.querySelector('[data-testid="stVerticalBlock"]');
                  const topLevel=topBlock?[...topBlock.children].map((el,index)=>({
                    index,classes:el.className,testid:el.getAttribute('data-testid'),
                    text:(el.innerText||'').trim().replace(/\\s+/g,' ').slice(0,100),
                    height:Math.ceil(el.getBoundingClientRect().height)
                  })):[];
                  const pageCanvas=document.querySelector('[class*="st-key-main_page_canvas_"]');
                  const canvasRect=pageCanvas?.getBoundingClientRect();
                  const canvasChildren=pageCanvas?[...pageCanvas.children].map((el,index)=>({
                    index,classes:el.className,testid:el.getAttribute('data-testid'),
                    text:(el.innerText||'').trim().replace(/\\s+/g,' ').slice(0,100),
                    height:Math.ceil(el.getBoundingClientRect().height)
                  })):[];
                  const overflow=candidates.filter(el=>el.scrollWidth>el.clientWidth+1||el.scrollHeight>el.clientHeight+1).map(el=>({
                    tag:el.tagName,text:(el.innerText||'').trim().replace(/\\s+/g,' ').slice(0,140),
                    clientWidth:el.clientWidth,scrollWidth:el.scrollWidth,clientHeight:el.clientHeight,scrollHeight:el.scrollHeight
                  })).filter(item=>item.text);
                  const cardDiagnostics=[...document.querySelectorAll('[class*="st-key-chart_card_"]')].map(card=>{
                    const r=card.getBoundingClientRect();return {
                      classes:card.className,top:Math.round(r.top),bottom:Math.round(r.bottom),height:Math.round(r.height),
                      children:[...card.children].map((node,index)=>{const b=node.getBoundingClientRect();return {index,testid:node.getAttribute('data-testid'),text:(node.innerText||'').trim().replace(/\s+/g,' ').slice(0,70),top:Math.round(b.top),bottom:Math.round(b.bottom),height:Math.round(b.height)};})
                    };
                  });
                  const outsideCanvas=pageCanvas?[...pageCanvas.querySelectorAll('h1,h2,h3,h4,p,label,button,[data-testid="stCaptionContainer"]')]
                    .filter(visible).filter(el=>{const r=el.getBoundingClientRect();return r.bottom>canvasRect.bottom+1||r.right>canvasRect.right+1;})
                    .map(el=>{const r=el.getBoundingClientRect();return {
                      tag:el.tagName,text:(el.innerText||'').trim().replace(/\s+/g,' ').slice(0,140),
                      top:Math.round(r.top),bottom:Math.round(r.bottom),canvasBottom:Math.round(canvasRect.bottom),
                      parentClasses:el.parentElement?.className||'',grandparentClasses:el.parentElement?.parentElement?.className||'',
                      ancestors:(()=>{const rows=[];let node=el;for(let i=0;i<9&&node;i++,node=node.parentElement){const b=node.getBoundingClientRect();rows.push({tag:node.tagName,testid:node.getAttribute('data-testid'),classes:node.className,top:Math.round(b.top),bottom:Math.round(b.bottom),height:Math.round(b.height)});}return rows;})(),
                      cardChildren:(()=>{const card=el.closest('[class*="st-key-chart_card_"]');return card?[...card.children].map(node=>{const b=node.getBoundingClientRect(),s=getComputedStyle(node);return {tag:node.tagName,testid:node.getAttribute('data-testid'),classes:node.className,text:(node.innerText||'').trim().replace(/\s+/g,' ').slice(0,80),top:Math.round(b.top),bottom:Math.round(b.bottom),height:Math.round(b.height),computedHeight:s.height,inlineStyle:node.getAttribute('style')||''};}):[];})()
                    };}).filter(item=>item.text):[];
                  return {
                    mainClientHeight:main.clientHeight,mainScrollHeight:main.scrollHeight,
                    contentHeight:Math.ceil(content.getBoundingClientRect().height),
                    plotlyCharts:document.querySelectorAll('[data-testid="stPlotlyChart"]').length,
                    tables:document.querySelectorAll('[data-testid="stDataFrame"],table').length,
                    metrics:document.querySelectorAll('[data-testid="stMetric"]').length,
                    overflow:overflow.slice(0,100),outsideCanvas:outsideCanvas.slice(0,100),cardDiagnostics,topLevel,canvasChildren
                  };
                }"""
            )
            audit[name] = result
            page.screenshot(path=OUTPUT / f"{index:02d}_{slug(name)}.png", full_page=False)

        browser.close()

    (OUTPUT / "audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
