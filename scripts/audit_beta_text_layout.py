"""Audit Beta Analytics text wrapping and clipping at the 1440 × 810 canvas."""

from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
PROTOTYPE = ROOT / "beta_testing" / "index.html"
OUTPUT = ROOT / "outputs" / "beta_testing_review" / "text_layout_audit.json"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def audit(page) -> list[dict[str, object]]:
    return page.evaluate(
        r"""() => {
          const visible=el=>{const s=getComputedStyle(el),r=el.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&r.width>0&&r.height>0;};
          const selector='h1,h2,h3,h4,p,label,button,select,th,td,span,strong,small,b';
          return [...document.querySelectorAll(selector)].filter(visible).filter(el=>{
            if(el.closest('.table-wrap') && el.matches('span,strong,small,b')) return false;
            return el.scrollWidth>el.clientWidth+1 || el.scrollHeight>el.clientHeight+1;
          }).map(el=>{const s=getComputedStyle(el),r=el.getBoundingClientRect();return {
            tag:el.tagName,classes:el.className,text:(el.innerText||el.textContent||'').trim().replace(/\s+/g,' ').slice(0,180),
            clientWidth:el.clientWidth,scrollWidth:el.scrollWidth,clientHeight:el.clientHeight,scrollHeight:el.scrollHeight,
            overflowX:s.overflowX,overflowY:s.overflowY,whiteSpace:s.whiteSpace,lineClamp:s.webkitLineClamp,
            left:Math.round(r.left),top:Math.round(r.top),width:Math.round(r.width),height:Math.round(r.height)
          };}).filter(item=>item.text);
        }"""
    )


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    report: dict[str, object] = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=CHROME)
        page = browser.new_page(viewport={"width": 1440, "height": 810}, device_scale_factor=1)
        page.goto(PROTOTYPE.as_uri())
        page.wait_for_selector(".evidence-table")
        report["Parent Needs & Answerability"] = audit(page)
        page.locator('[data-page="failures"]').click()
        report["Agent Performance & Failure Insights"] = audit(page)
        browser.close()
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
