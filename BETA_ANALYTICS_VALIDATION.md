# Beta Analytics Validation Results

Validation date: **26 November 2026**  
Working application: `http://localhost:8503/?section=beta`

## Automated result

`scripts/test_beta_powerbi_prototype.py` passed **22 analytical and interaction checks** in headless Chrome at 1440 × 810. It verifies:

- unique case, current-evaluation and assessment-version grains;
- the exact audited attribution labels Recommendation Agent, Information Agent, Orchestrator Agent and Guardrail;
- single `Agent used for marking` attribution without exploding the multi-agent `AgentsUsed` chain;
- Agent eligible n/N, Any-Dimension failure rate, dimension-specific rate and reviewed-population coverage;
- overlapping failures count once in Any Fail while remaining visible in each failed dimension;
- Missing, Not Applicable, Known Issue, Judge/Human discrepancy and Human/Lead review semantics;
- Page 1's five mutually exclusive synthetic response classes, the 45% Direct Answer Rate (18/40), handling defects as a separate field, Topic → Outcome → Question/Response filtering, Specific Theme, Topic × Outcome, Age × Topic and proposed fallback-reason filtering;
- Page 2 Agent, Agent × Dimension, synthetic Agent × Failure Driver, Failure Pattern slicer, independent Human/Lead verdicts, Judge/Human and Judge/Lead disagreements, and review-status filtering;
- absence of failure-only workbook aggregates from the runtime, and no fabricated linkage between workbook counts and synthetic cases;
- same-page evidence reconciliation, reset behaviour, readable wrapping and absence of custom popups.

Each page uses a primary analysis row, a compact secondary analysis row and a 244 px evidence section. Page 1 contains six analytical views; Page 2 contains five. The table formatting combines short metadata and abbreviated A/Q/S review summaries while preserving the complete synthetic Question and AI Response text in the model.

`scripts/test_streamlit_beta_integration.py` passes against the live Streamlit application at a 1366 × 768 laptop viewport. It verifies outer Main Dashboard / Beta Testing navigation, both embedded pages, outcome and Agent/driver filtering, matching case evidence, and return navigation. The iframe and Streamlit wrapper maintain 16:9 geometry; the main region stays at 768 px with no outer-page vertical extension.

The Beta HTML is rebuilt from its local assets on each Streamlit rerun rather than cached across edits. The current checkout contains no discoverable pytest tests (`python -m pytest -q` reports “no tests ran”); the previously documented 66-test result predates these changes and is not represented as a current run.

## Current screenshots

| Scenario | File |
|---|---|
| Before — previous Page 1 Parent Questions & Knowledge Gaps | `outputs/beta_testing_review/page01_before.png` |
| Before — previous LLM Failure analysis | `outputs/beta_testing_review/page03_before.png` |
| Updated Page 1 — Parent Needs & Answerability | `outputs/beta_testing_final_review/streamlit_beta_page01.png` |
| Updated Page 1 — outcome and handling-defect separation | `outputs/beta_testing_final_review/page01_after_outcome_and_handling.png` |
| Updated Page 1 — outcome selected | `outputs/beta_testing_final_review/page01_outcome_selected.png` |
| Updated Page 2 — Agent Performance & Failure Insights | `outputs/beta_testing_final_review/streamlit_beta_page02.png` |
| Updated Page 2 — synthetic Agent × Failure Driver | `outputs/beta_testing_final_review/page02_after_synthetic_failure_drivers.png` |
| Updated Page 2 — Agent × Failure Driver cell selected | `outputs/beta_testing_final_review/page02_agent_driver_selected.png` |
| Updated Page 2 — Agent selected | `outputs/beta_testing_final_review/page02_agent_selected.png` |
| Updated Page 2 — Agent × Dimension selected | `outputs/beta_testing_final_review/page02_agent_dimension_selected.png` |
| Updated Page 2 — Accuracy + Quality slicer selected | `outputs/beta_testing_final_review/page02_overlap_slicer_selected.png` |
| Updated live Streamlit integration | `outputs/beta_testing_final_review/streamlit_beta_integration.png` |

## Business purpose by page

1. **Parent Needs & Answerability** combines demand, synthetic final-response outcomes, separately classified handling defects, specific themes, candidate gaps and case evidence. Topic → Outcome → Original Question/Response filtering remains available. Popular, correctly answered topics and appropriate guardrails are not automatically labelled gaps.
2. **Agent Performance & Failure Insights** leads with Agent Any-Dimension Failure Rate and valid synthetic evaluated n/N, preserves independent Accuracy, Quality and Safety results, and adds a synthetic Agent × Failure Driver visual that filters its linked question/response evidence. Human and Lead review results remain independent. Failure-workbook aggregates are documented in the source audit only and are not present in the interactive prototype.

## Limitations

- Power BI Desktop is unavailable, so native relationship, Edit Interactions, bookmark and drillthrough runtime parity remains unverified.
- `Agent used for marking` is treated as the performance attribution field. `AgentsUsed` is a separate multi-agent chain; the source does not allocate shared causal responsibility across that chain.
- No `Recommendation Agent (Structured AI)` value was found. The audited source value is `Guardrail`, not `Guardrail Agent`.
- The workbook has Query Type but no separately governed Test Type field. Synthetic Guardrail/Information Test Type remains a design fixture pending source mapping.
- Answerability Outcome, fallback reason and unable-to-answer categories remain proposed until governed source fields are confirmed. The prototype therefore uses a clearly labelled stacked bar rather than a donut that would imply an established complete taxonomy.
- All visible records are synthetic. Rates describe the synthetic Beta sample design and must not be extrapolated to production performance.
- The Beta browser report is desktop-first. It preserves the 16:9 canvas by scaling down on narrow screens and does not provide a separate mobile layout.
