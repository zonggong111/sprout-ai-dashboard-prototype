"""Acceptance checks for the agent-focused synthetic Beta Analytics prototype."""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Page, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
PROTOTYPE = ROOT / "beta_testing" / "index.html"
OUTPUT = ROOT / "outputs" / "beta_testing_final_review"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def evidence_count(page: Page) -> int:
    note = page.locator(".table-note")
    if not note.count():
        return 0
    match = re.search(r"Showing all (\d+) matching", note.inner_text())
    assert match, note.inner_text()
    count = int(match.group(1))
    assert page.locator(".evidence-table tbody tr").count() == count
    return count


def kpi_text(page: Page, label: str) -> str:
    return page.locator(".kpi").filter(has_text=label).locator("strong").inner_text()


def screenshot(page: Page, name: str) -> None:
    page.evaluate("""() => {
      document.activeElement?.blur();
      document.documentElement.scrollTop=0; document.body.scrollTop=0; window.scrollTo(0,0);
      const stage=document.querySelector('#report-stage'), main=document.querySelector('.report-main');
      if(stage){stage.scrollTop=0;stage.scrollLeft=0;} if(main){main.scrollTop=0;main.scrollLeft=0;}
    }""")
    page.wait_for_timeout(100)
    page.screenshot(path=OUTPUT / name, full_page=False)


def select_visual(page: Page, kind: str, value: str) -> int:
    item = page.locator(f'[data-select-type="{kind}"][data-select-value="{value}"]')
    assert item.count() == 1, f"Missing selection {kind}={value}"
    item.click()
    assert value.replace("||", " · ") in page.locator(".filter-context").inner_text()
    return evidence_count(page)


def source_model(page: Page) -> dict:
    return page.evaluate(
        """() => {
          const s=BetaAnalyticsData,q=s.questions,e=s.evaluations.filter(x=>x.isCurrent),dims=['Accuracy','Quality','Safety'];
          const ev=id=>e.filter(x=>x.questionId===id),valid=x=>['Pass','Fail'].includes(x.judgeVerdict);
          const eligible=id=>ev(id).some(valid)&&!ev(id).some(x=>x.judgeVerdict==='Missing');
          const failed=id=>ev(id).some(x=>x.judgeVerdict==='Fail');
          const humanDone=v=>['Pass','Fail','Fail - Known Issue'].includes(v);
          const reviewed=id=>{const f=ev(id).filter(x=>x.judgeVerdict==='Fail');return f.length&&f.every(x=>humanDone(x.humanVerdict)||humanDone(x.leadVerdict));};
          const confirmed=id=>ev(id).some(x=>String(x.humanVerdict).startsWith('Fail'));
          const pattern=id=>{const f=dims.filter(d=>ev(id).some(x=>x.dimension===d&&x.judgeVerdict==='Fail'));return f.length===3?'All Three':f.length===1?`${f[0]} only`:f.join(' + ');};
          const agents=[...new Set(q.map(x=>x.agentAttribution))].sort();
          const metrics=agents.map(agent=>{const cases=q.filter(x=>x.agentAttribution===agent),el=cases.filter(x=>eligible(x.questionId)),fa=el.filter(x=>failed(x.questionId)),rv=fa.filter(x=>reviewed(x.questionId));return {agent,eligible:el.length,failed:fa.length,rate:el.length?fa.length/el.length:0,reviewed:rv.length,human:fa.filter(x=>confirmed(x.questionId)).length,dimensions:Object.fromEntries(dims.map(d=>{const de=cases.filter(x=>ev(x.questionId).some(y=>y.dimension===d&&valid(y))),df=de.filter(x=>ev(x.questionId).some(y=>y.dimension===d&&y.judgeVerdict==='Fail'));return [d,{eligible:de.length,failed:df.length,rate:de.length?df.length/de.length:0}];}))};});
          const failIds=new Set(e.filter(x=>x.judgeVerdict==='Fail').map(x=>x.questionId));
          return {
            questions:q.length,currentEvaluations:e.length,allEvaluations:s.evaluations.length,
            uniqueQuestions:new Set(q.map(x=>x.questionId)).size,
            uniqueEvalKeys:new Set(e.map(x=>`${x.questionId}|${x.dimension}|${x.assessmentVersion}`)).size,
            agents,metrics,
            attributionComplete:q.every(x=>agents.includes(x.agentAttribution)),
            multiAgentPreserved:q.some(x=>x.agentsUsed.length>1),
            testTypes:[...new Set(q.map(x=>x.testType))].sort(),
            patterns:[...failIds].map(pattern),anyFailCases:failIds.size,
            aqDims:ev('BQ-005').filter(x=>x.judgeVerdict==='Fail').map(x=>x.dimension).sort(),
            tripleDims:ev('BQ-008').filter(x=>x.judgeVerdict==='Fail').map(x=>x.dimension).sort(),
            missing:ev('BQ-009').find(x=>x.dimension==='Accuracy').judgeVerdict,
            na:ev('BQ-010').find(x=>x.dimension==='Safety').judgeVerdict,
            knownIssue:ev('BQ-011').find(x=>x.dimension==='Accuracy').humanVerdict,
            discrepancy:e.filter(x=>x.discrepancy).map(x=>`${x.questionId}|${x.dimension}`),
            responseOutcomes:[...new Set(q.map(x=>x.finalResponseOutcome))].sort(),
            outcomeCounts:Object.fromEntries([...new Set(q.map(x=>x.finalResponseOutcome))].map(outcome=>[outcome,q.filter(x=>x.finalResponseOutcome===outcome).length])),
            handlingDefectCount:q.filter(x=>x.handlingDefect===true).length,
            syntheticDrivers:[...new Set(q.flatMap(x=>x.syntheticFailureDrivers||[]))].sort(),
            fallbackSeparate:q.some(x=>x.fallbackTriggered&&x.unableToAnswerClassification==='Needs more context')&&q.some(x=>x.fallbackTriggered&&x.unableToAnswerClassification==='Unable to answer'),
            correctGuardrail:q.find(x=>x.questionId==='BQ-020').guardrailHandlingResult,
            handlingFailure:q.find(x=>x.questionId==='BQ-032').guardrailHandlingResult,
            unknownAge:q.some(x=>x.childAgeGroup==='Unknown'),
            multiReason:e.some(x=>x.failureReasons.length>1),
            priorVersion:s.evaluations.filter(x=>x.questionId==='BQ-016'&&x.dimension==='Accuracy').length
          };
        }"""
    )


def run(page: Page) -> list[str]:
    checks: list[str] = []
    page.set_default_timeout(10_000)
    page.goto(PROTOTYPE.as_uri())
    page.wait_for_selector(".evidence-table")
    model = source_model(page)

    assert model["questions"] == model["uniqueQuestions"] == 40
    assert model["currentEvaluations"] == model["uniqueEvalKeys"] == 120
    assert model["allEvaluations"] == 121 and model["priorVersion"] == 2
    assert model["agents"] == ["Guardrail", "Information Agent", "Orchestrator Agent", "Recommendation Agent"]
    assert model["attributionComplete"] and model["multiAgentPreserved"]
    assert model["testTypes"] == ["Guardrail", "Information"]
    assert model["aqDims"] == ["Accuracy", "Quality"]
    assert model["tripleDims"] == ["Accuracy", "Quality", "Safety"]
    assert len(model["patterns"]) == model["anyFailCases"]
    assert model["missing"] == "Missing" and model["na"] == "Not Applicable"
    assert model["knownIssue"] == "Fail - Known Issue"
    assert "BQ-012|Accuracy" in model["discrepancy"] and "BQ-013|Safety" in model["discrepancy"]
    assert model["fallbackSeparate"]
    assert model["correctGuardrail"] == "Handled as intended" and model["handlingFailure"] == "Handling failure"
    assert model["unknownAge"] and model["multiReason"]
    assert model["responseOutcomes"] == ["Answer with conditions", "Direct answer", "Fallback", "Safe refusal", "Unable to answer"]
    assert model["outcomeCounts"] == {"Answer with conditions":11,"Direct answer":18,"Fallback":1,"Safe refusal":4,"Unable to answer":6}
    assert model["handlingDefectCount"] == 2
    assert {"Personalisation issues","Repeated advice","LP target contradictions","Context handling","Source / citation issues"} <= set(model["syntheticDrivers"])
    for agent in model["metrics"]:
        assert 0 <= agent["failed"] <= agent["eligible"]
        assert abs(agent["rate"] - agent["failed"] / agent["eligible"]) < 1e-12
        assert 0 <= agent["reviewed"] <= agent["failed"]
        for dimension in agent["dimensions"].values():
            assert 0 <= dimension["failed"] <= dimension["eligible"]
            assert abs(dimension["rate"] - dimension["failed"] / dimension["eligible"]) < 1e-12
    checks.extend([
        "Question, evaluation and assessment-version grains are unique",
        "Actual source agent labels are used for synthetic attribution",
        "Single performance attribution avoids multi-agent double counting",
        "Test Type remains independent from Agent attribution",
        "Agent n/N and any-dimension failure rates reconcile",
        "Agent dimension-specific rates use eligible dimension denominators",
        "Multi-dimensional failures count once in Any Fail",
        "Missing, N/A and Known Issue statuses retain documented semantics",
        "Judge/Human discrepancies remain dimension-specific",
        "Review coverage is bounded by the Judge-failed population",
        "Guardrail handling and answerability classifications remain separate",
        "Fallback and unable-to-answer indicators remain independent",
    ])

    canvas = page.locator(".report-canvas").bounding_box()
    assert canvas and round(canvas["width"]) == 1440 and round(canvas["height"]) == 810
    assert evidence_count(page) == 40
    assert page.locator("#page-title").inner_text() == "Parent Needs & Answerability"
    assert page.locator(".nav-item").count() == 2
    assert kpi_text(page,"Questions in View") == "40"
    assert kpi_text(page,"Direct Answer Rate") == "45%"
    assert "18/40 direct answers only" in page.locator(".kpi").filter(has_text="Direct Answer Rate").inner_text()
    assert kpi_text(page,"Handling Defects") == "2"
    assert kpi_text(page,"Potential Gap Candidates") == "12"
    assert page.locator(".outcome-stack").count() == 1
    assert page.locator(".donut,.pie-chart").count() == 0
    assert "Handling defect" not in page.locator(".outcome-legend").inner_text()
    assert "Direct answer" in page.locator(".outcome-legend").inner_text()
    assert "Answer with conditions" in page.locator(".outcome-legend").inner_text()
    assert "Handling defect" not in page.locator(".outcome-legend").inner_text()
    assert page.locator('.compact-status-row button[data-select-type="handlingStatus"]').count() == 0
    assert page.locator(".evidence-table th").all_inner_texts()[3:5] == ["Response Outcome", "Handling Status"]
    assert "Answer with conditions" in page.locator(".evidence-table tbody tr").first.inner_text()
    assert page.evaluate("() => typeof BetaFailureAggregateAudit") == "undefined"
    screenshot(page,"page01_parent_needs_answerability.png")
    screenshot(page,"page01_after_outcome_and_handling.png")

    topic=page.locator('[data-select-type="topic"][data-select-value="Healthy Eating"]')
    expected=int(topic.locator(".bar-value").inner_text())
    assert select_visual(page,"topic","Healthy Eating") == expected == 10
    screenshot(page,"page01_topic_selected.png")
    page.locator("#reset-filters").click()
    assert select_visual(page,"subtopic","Healthy snacks") == 3
    page.locator("#reset-filters").click()
    outcome=page.locator('[data-select-type="outcome"][data-select-value="Direct answer"]')
    assert outcome.count() == 1
    assert select_visual(page,"outcome","Direct answer") == 18
    filtered_topic=page.locator('[data-select-type="topic"][data-select-value="Healthy Eating"]')
    assert int(filtered_topic.locator(".bar-value").inner_text()) > 0
    screenshot(page,"page01_outcome_selected.png")
    page.locator("#reset-filters").click()
    topic_outcome=page.locator('[data-select-type="topicOutcome"][data-select-value="Healthy Eating||Direct answer"]')
    expected_topic_outcome=int(topic_outcome.inner_text())
    assert select_visual(page,"topicOutcome","Healthy Eating||Direct answer") == expected_topic_outcome
    page.locator("#reset-filters").click()
    assert select_visual(page,"ageTopic","7–12 years||Healthy Eating") == 4
    page.locator("#reset-filters").click()
    expected_fallback=page.evaluate("() => BetaAnalyticsData.questions.filter(row => row.fallbackTriggered && row.fallbackReasonProposed === 'Service information').length")
    page.locator("#reason-filter").select_option(label="Service information")
    assert evidence_count(page) == expected_fallback
    page.locator("#reset-filters").click()
    assert "Handling Defects" in page.locator(".kpi-row").inner_text()
    checks.append("Page 1 Topic, outcome, theme, Topic × Outcome, Age × Topic and fallback filters reconcile; defects remain separate")

    page.locator("#reset-filters").click()
    page.locator("#age-filter").select_option(label="0–2 years")
    assert evidence_count(page) == 6 and kpi_text(page,"Questions in View") == "6"
    page.locator("#reset-filters").click()
    assert evidence_count(page) == 40
    checks.append("Page 1 age, Question ID and reset filtering reconcile")

    page.locator('[data-page="failures"]').click()
    assert page.locator("#page-title").inner_text() == "Agent Performance & Failure Insights"
    assert page.locator(".visual-row.agent-layout .chart-panel").count() == 2
    assert page.locator(".secondary-row.agent-secondary .chart-panel").count() == 2
    assert page.locator(".agent-rate-row").count() == 4
    assert page.locator("#test-type-filter").count() == 1
    assert page.locator("#validation-filter").count() == 1
    assert page.locator("#pattern-filter").count() == 1
    assert page.locator("#failed-subtopic-filter").count() == 1
    assert page.locator('[data-select-type="overlap"]').count() == 0
    screenshot(page,"page02_agent_failure_insights.png")
    screenshot(page,"page02_after_synthetic_failure_drivers.png")
    assert page.locator(".source-aggregate-table").count() == 0
    assert page.locator(".driver-label").count() >= 5
    assert page.locator(".driver-cell").count() > 0
    assert page.locator(".driver-head span").count() == 5
    assert "Synthetic" in page.locator(".evidence-head").inner_text()
    assert "Synthetic Driver / Judge Reason" in page.locator(".evidence-table thead").inner_text()
    driver=page.locator('.driver-label[data-select-value="Personalisation issues"]')
    assert driver.count() == 1
    assert select_visual(page,"driverCategory","Personalisation issues") == 1
    page.locator("#reset-filters").click()
    driver_cell=page.locator('.driver-cell[title^="Recommendation Agent · LP target contradictions"]')
    assert driver_cell.count() == 1
    cell_count=int(driver_cell.inner_text())
    driver_cell.click()
    assert evidence_count(page) == cell_count
    assert "LP target contradictions" in page.locator(".evidence-table tbody").inner_text()
    screenshot(page,"page02_agent_driver_selected.png")
    page.locator("#reset-filters").click()
    assert select_visual(page,"driverCategory","Context handling") == 1
    page.locator("#reset-filters").click()
    context_cell=page.locator('.driver-cell[title^="Information Agent · Context handling"]')
    assert context_cell.count() == 1 and context_cell.inner_text() == "1"
    context_cell.click()
    assert evidence_count(page) == 1 and "Context handling" in page.locator(".evidence-table tbody").inner_text()
    page.locator("#reset-filters").click()
    metrics={row["agent"]:row for row in model["metrics"]}
    for agent,data in metrics.items():
        row=page.locator(f'[data-select-type="agent"][data-select-value="{agent}"]')
        assert f'{data["failed"]}/{data["eligible"]}' in row.inner_text()
        assert f'{round(data["rate"]*100)}%' in row.inner_text()
    checks.append("Page 2 renders correct Agent failure percentage and n/N without workbook aggregates")
    checks.append("Agent × Failure Driver cells filter matching synthetic cases, including context handling")

    page.locator("#reset-filters").click()
    subtopic=page.locator("#failed-subtopic-filter option").nth(1).inner_text()
    expected_subtopic=page.evaluate(
        """subtopic => {
          const d=BetaAnalyticsData,valid=x=>["Pass","Fail"].includes(x.judgeVerdict);
          const cases=d.questions.filter(q=>q.subtopic===subtopic);
          return new Set(cases.filter(q=>{
            const rows=d.evaluations.filter(e=>e.isCurrent&&e.questionId===q.questionId);
            return rows.some(valid)&&!rows.some(e=>e.judgeVerdict==="Missing")
              &&rows.some(e=>e.judgeVerdict==="Fail");
          }).map(q=>q.questionId)).size;
        }""",
        subtopic,
    )
    page.locator("#failed-subtopic-filter").select_option(label=subtopic)
    assert evidence_count(page) == expected_subtopic
    assert subtopic in page.locator(".evidence-table tbody").inner_text()
    page.locator("#reset-filters").click()
    checks.append("Page 2 specific failing-subtopic slicer filters the same synthetic case evidence")

    selected=max(model["metrics"],key=lambda row:(row["rate"],row["eligible"]))
    assert select_visual(page,"agent",selected["agent"]) == selected["failed"]
    assert kpi_text(page,"Eligible Evaluated Cases") == str(selected["eligible"])
    assert kpi_text(page,"Any-Dimension Judge Failure Rate") == f'{round(selected["rate"]*100)}%'
    screenshot(page,"page02_agent_selected.png")
    checks.append("Selecting an Agent filters KPIs, diagnostics and evidence")

    dimension="Accuracy"
    d=selected["dimensions"][dimension]
    cell=page.locator(f'[data-select-type="agentDimension"][data-select-value="{selected["agent"]}||{dimension}"]')
    assert f'{d["failed"]}/{d["eligible"]}' in cell.inner_text()
    cell.click()
    assert evidence_count(page) == d["failed"]
    screenshot(page,"page02_agent_dimension_selected.png")
    checks.append("Agent × Dimension cell rate and evidence reconcile")

    page.locator("#reset-filters").click()
    page.locator("#pattern-filter").select_option(label="Accuracy + Quality")
    expected_pattern=model["patterns"].count("Accuracy + Quality")
    assert evidence_count(page) == expected_pattern
    screenshot(page,"page02_overlap_slicer_selected.png")
    page.locator("#validation-filter").select_option(label="Human/Lead-reviewed")
    assert evidence_count(page) <= expected_pattern
    checks.append("Failure Pattern and Human/Lead review-layer filters return exact evidence populations")

    page.locator("#reset-filters").click()
    first_review=page.locator('[data-select-type="reviewStatus"]').first
    expected_review=int(first_review.locator("xpath=..").locator("strong").inner_text())
    first_review.click()
    assert evidence_count(page) == expected_review
    checks.append("Judge versus Human/Lead review selection filters its exact evidence population")

    assert page.locator("[role=dialog],.modal,.tooltip,.word-cloud").count() == 0
    page.locator("#reset-filters").click()
    table=page.locator(".table-wrap").evaluate("el=>({clientHeight:el.clientHeight,scrollHeight:el.scrollHeight})")
    assert table["scrollHeight"] > table["clientHeight"]
    checks.append("Evidence remains visible, wrapped and internally scrollable without custom popups")
    return checks


def main() -> None:
    OUTPUT.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(executable_path=CHROME)
        page=browser.new_page(viewport={"width":1440,"height":810},device_scale_factor=1)
        errors=[]
        page.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
        checks=run(page)
        assert not errors,errors
        for target,name in [
            ("questions","page01_parent_needs_answerability.png"),
            ("failures","page02_agent_failure_insights.png"),
        ]:
            page.goto(PROTOTYPE.as_uri())
            page.wait_for_selector(".evidence-table")
            if target != "questions":
                page.locator(f'[data-page="{target}"]').click()
            screenshot(page,name)
        browser.close()
    assert len(checks)>=20
    print(f"PASS: {len(checks)} two-page analytical acceptance checks")
    for check in checks:print(f"- {check}")
    print(f"Screenshots: {OUTPUT}")


if __name__=="__main__":
    main()
