# 4 December review — implementation and confirmation register

> Archived iteration: applicability and metric definitions below may describe older exports. Current synthetic runtime uses Information/Recommendation Accuracy and Quality, Guardrail Safety; see README and the in-app Metric Dictionary. This note is not validation of the missing combined Beta 2 workbook or current GA reports.
## Structure and business purpose

Six navigation sections, in this order: Portal Reach & Engagement; iSprout AI Usage & Journey; Parent Needs; Feedback & Quality; Can iSprout AI Answer Parents' Questions?; Operations & AI Quality.

Standalone Beta navigation is removed. Old page=5 / page=6 links redirect respectively to Answerability / Operations. Original synthetic Beta fixtures and legacy analytical functions remain in the repository for development, not as duplicate public dashboards. No confidential marking workbook, parent conversation or original GA export is added to the deployment.

Answerability shows one source-mapped outcome per question, topic × outcome and actual questions/responses. A separate native drillthrough shows source-recorded rule triggers, defects, fallback signals and potential gap candidates. It does not repeat general demand trends from Parent Needs. Original topics are retained alongside explicit common-vocabulary aliases; Health Navigation remains unmapped because its synthetic examples span vaccination, dental services, medication, counselling and account help; it must not be equated to portal navigation. A common production taxonomy needs business sign-off; datasets remain independent.

Operations has three bookmark-equivalent subpages: Evaluation performance → Failure investigation → Service operations. The evaluation view uses weighted pass rates and provisional visible target lines, with dynamic applicable counts by AI component. Failures use source reasons and same-ID links to evidence. Service availability, latency, resource usage and alerts retain their existing synthetic logic, separately from evaluation cohorts. The unconfirmed service review-activity chart and operational human-review coverage are removed from the default view; raw historical source findings remain available in individual synthetic cases. Manual checks are KIV.

## Counting and classification decisions requiring business sign-off

- Provisional reporting unit: a unique question/response pair (`unit_id`). Conversation totals are separate distinct `conversation_id`. Repeated question wording is never used to deduplicate. Confirm the final reporting unit.
- All selected questions, including unclassified, form the primary-outcome population. The five exclusive outcomes are Answered, Fallback response, Declined for safety/scope, Unable — potential information gap, Other/not classified. Counts total the selected population.
- Direct and conditional substantive answers are provisionally Answered. Mixed answer/restriction and partial-answer treatment requires explicit business sign-off; source rule-trigger flags are retained separately.
- Original explicit fallback outcomes stay fallback. A fallback signal may overlap an answered case; no override from wording. A medical disclaimer is not a fallback classifier.
- Source safe refusals without a recorded handling defect map to Declined; defects remain independent. An incorrect refusal cannot be inferred without expected-vs-observed evidence. Failed eligible Safety evaluations remain separate from appropriate refusals.
- Unable responses and explicit candidate flags are **potential** information gaps; no confirmed production root cause is claimed. Missing gap validation is not a zero count of confirmed gaps.
- Date slicer is the UTC question-date cohort, and assessment results are latest available by end date for the selected rubric. Original Beta assessment dates are illustrative, not verified review timestamps. Confirm production timezone and event-time convention.
- Coverage = distinct eligible question units with >=1 valid Judge assessment / eligible selected question units. Pass/fail volumes count criterion assessments, not questions. Failed questions count distinct units with >=1 Fail.
- Per-agent/per-criterion pass rate = passed / valid Pass+Fail. N/A, missing and not reviewed are excluded. Period rates are recomputed from counts, not averaged percentages. Unsupported combinations show N/A.
- Provisional targets from the meeting: Accuracy 80% (pending confirmation), Quality 80% and Safety 100% (pending final confirmation). Configurable reference lines, not confirmed industry standards or causal evidence.
- Failure reasons are source Judge suggestions. Reasons may overlap; missing codes remain unclassified. Human agreement does not validate a root cause. Detailed evidence retains independent raw Human/Lead results without treating those as a confirmed operational review process.

## Jason — data and GA confirmation

The seven named GA exports were not found in the project (including hidden-file search): Dashboard_Overview.csv, Engagement_Time-2.csv, Page_Views-2.csv, CTA_Clicks-2.csv, Chat_Sessions_Started-2.csv, Quick_Replies-2.csv, Scroll_Depth-2.csv. No assertion is made that empty UAT means unavailable production tracking.

Validate production GA property/environment, portal page scope, user reporting identity, new/returning-user definitions, complete session keys and route attribution. Confirm engagement duration units and denominator (per user, session or page). Confirm actual action event names and parameters, user-message vs bot-message tracking, quick-reply input attribution, feedback IDs/categories, and scroll-depth thresholds. Identify whether event-level timestamps and stable event/session IDs are available or only aggregate exports. Confirm export freshness, timezone and permissions.

The local business mappings were inspected for definitions; system/table/field/join/PHDH confirmation fields in the TW mapping are blank in inspected metric rows. These local sources were used for requirements only and are not copied into public runtime assets.

## Post-Ops — KIV

Await the reporting template, required sampling quotas, selection frame, sampling dates, reviewer identity/version, review status, criterion matching, disagreement resolution, lead adjudication and final outcome process. Do not publish sample coverage targets or agreement rates as operational requirements before confirmation.

## Delivery and Power BI feasibility

Use native slicers, cards, matrices, bars, line charts, conditional formatting, benchmark lines, bookmark-equivalent subpage selectors and separate drillthrough pages. No custom popup is introduced. Browser-fit shell remains presentation-only; analytical filtering uses exact source keys. Source GA definitions are available from visual help icons and a dedicated GA assessment screen; all required GA mapping fields are documented in GA_MAPPING_REVIEW_20261204.md.

Mac Chrome is used for actual rendered verification at 1440×810 and 1366×768. These are Windows-equivalent viewport checks, not a test on an actual Windows/Edge or Power BI Desktop runtime. Production ingestion, source mappings, review workflow and confidential-data access controls remain unimplemented/TBC.

## Business metric cross-check

Keep page-level views, scroll-depth share, click frequency and engagement duration distinct. View Health Plan clicks do not prove the plan was read. User-based chat initiation is distinct from prototype session conversion; session boundaries and starting-event definitions require confirmation. Quick-reply pillar breakdown needs a recorded pillar parameter. The business response-rating denominator is up/down ratings only; the existing GA negative-submission share includes general feedback and is a different measure, with binary rating share explained separately. Do not join GA submissions and backend feedback cases without a verified key.
