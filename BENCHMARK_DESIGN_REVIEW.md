# Management-review benchmark references

Incremental update of the existing six Main and two Beta pages. Existing actual metrics, source definitions, filters, evidence and main chart types are preserved. Parent Needs and both Beta analytical functions are unchanged. Reference labels are now bold 13px orange (#E58A18); dashed chart lines and compact card markers are 3px. Directional illustrative comparisons use teal (#267C68) or red (#C43D32); contextual external comparisons remain neutral.

## Visible references

- Portal: a 15 weekly distinct-user demonstration line appears only for Week, without extrapolation to monthly users. Returning User Share uses the existing distinct returning / distinct total user counts (default 30/47=63.8%). UPAL's monthly repeat-user proportion is context only, not a comparable selected-period target. Engagement keeps its actual value and neutral duration difference from the fictional 90s median.
- Usage: the 70% internal demonstration baseline has a compact native-bar/constant-line comparison. Published message-depth mean and median are contextual; the study's message counting unit is not established as equivalent to Sprout. Single-message conversation share is a source-labelled note, not a percentage line on session counts.
- Feedback: the existing all-feedback Negative share stays 6/32=18.8%; its 15% demonstration reference is separate from research. Binary negative rating rate is separately defined as 6/(22+6)=21.4%, excluding general feedback. The dictionary retains both definitions and the currently selected feedback context. Missing denominators produce N/A, not a zero-performance result.
- Operations: proposed/illustrative references remain clearly labelled and pending TW alignment. The 2.0s P95 line is orange, dashed and 3px, with a bold label; Average/P50/P95 remain intact. No token, cost or alert target is added.
- Agent matrix: `Benchmark reference | TBC | TBC | TBC` replaces prior numerical internal references. Original percentages and n/N remain; teal intensity represents failure magnitude, not threshold compliance. Missing evaluations are grey N/A. The reference row cannot become an agent/case filter. Final references require latest AIGWC alignment. Critical safety events need separate assessment.

All values, metadata, publication years (where known), definitions, comparison direction/period, limitations and approval/verification status are centralised in `src/benchmarks.py`. Unknown publication dates remain unstated. Research is available from Metric Dictionary → Benchmark References, with clickable URLs, a scrollable reference table and full selected-reference details. All main canvases retain the mock-data disclaimer and fixed fit-to-page behaviour. Compact comparisons use native bar + constant-line patterns, not a third-party bullet visual.

## Original-source verification

| Source | Verified finding / methodological qualification |
|---|---|
| [Amplitude (2025)](https://www.amplitude.com/blog/healthcare-product-benchmarks) | Monthly new-user growth 0.7% median / 7.3% top performers; does not supply the fictional 15-user weekly reference. |
| [UPAL (2025)](https://www.frontiersin.org/journals/digital-health/articles/10.3389/fdgth.2025.1557804/full) | Monthly repeat users / total users 44%; definitions and selected period differ. |
| [GA4](https://support.google.com/analytics/answer/16388466) | Peer medians and 25th–75th percentiles. Actual applicable peer group/value pending confirmation. |
| [JMIR (2026)](https://www.jmir.org/2026/1/e64903/) | Cites general-industry engagement of 35–40%, while explicitly lacking digital-health benchmarks. This is not its own measured engagement result or a Sprout conversion standard. |
| [Parkinson's jAImes study (2026)](https://doi.org/10.1016/j.lanepe.2026.101866) | Mean 3.02, median 2 messages/conversation; 42.4% single-message conversations; 10.4% AI-assisted flagged conversations. Verified in [original full text on PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC13587714/). User-message vs total-message/turn alignment remains pending; flagging is context, not a performance target. |
| [Rosie (2026)](https://doi.org/10.1093/jamiaopen/ooaf169) | [Original OUP article](https://academic.oup.com/jamiaopen/article/9/1/ooaf169/8415659) confirms 13,008 thumbs-up and 5,831 thumbs-down; 31.0% binary negative ratings is derived from these counts. |
| [Malaysia chatbot (2025)](https://doi.org/10.2196/70034) | 14/127 evaluated participants gave negative feedback. Not the same denominator as rating events; the paper separately reports 15/200 negative ratings. |
| [OsteoCHAT (2026)](https://link.springer.com/article/10.1007/s00198-026-08247-4) | 379 positive / 389 explicitly binary response ratings; complementary 10/389=2.6% negative. |
| [Azure OpenAI SLA (2024)](https://azure.microsoft.com/en-us/blog/enterprise-trust-in-azure-openai-service-strengthened-with-data-zones/) | Published 99.9% infrastructure reliability SLA; not end-to-end Sprout availability. |
| [SRE availability](https://sre.google/sre-book/availability-table/) / [SLO design](https://sre.google/workbook/implementing-slos/) | Service-appropriate references; do not equate uptime and successful eligible requests. |
| [HomeDOCtor (2025)](https://pmc.ncbi.nlm.nih.gov/articles/PMC12346038/) / [Azure latency guidance](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/latency) | Reported average under 3s is not P95. Azure does not prescribe a universal 2s P95 target. |
| [GovTech Ask Jamie (2016)](https://www.tech.gov.sg/technews/winning-by-innovating/) | Historical application accuracy 90%, relevancy 93%; no conversion to agent thresholds. |
| [Jacaranda Health](https://globalhealthbench.org/jacaranda_health/) | Human scores 3.82/5 clinical safety, 4.16/5 behaviour, 4.53/5 bias/cultural sensitivity. Current source applies ≥4/5 to clinical safety; it does not establish a generic medical-accuracy threshold. Scores are not converted to percentages. Reported collection period is Jan–Apr 2026. |
| [Singapore AISI (2026)](https://sgaisi.sg/resources/how-should-evaluators-test-ai-systems-as-opposed-to-models/) | Intended use, deployment context and risk should govern evaluation design, not a universal threshold. |

Published results do not constitute approved local targets or a directly comparable industry range. Verified numbers are distinguished from unresolved metric comparability. Any future inaccessible/unconfirmed source must be marked Pending source verification rather than upgraded to verified.

## Validation and limits

Reference tests cover exact line positions, weekly-only scope, percentage-point differences, contextual neutrality, pending Agent references, original n/N, missing denominators, complete metadata and research denominator distinctions. Browser checks cover all eight pages, unchanged default KPIs, two reference viewports, native sidebar recovery, filter recalculation, contextual references, dictionaries, case drillthrough and screenshot text/card bounds. Screenshots are inspected before release.

Actual Windows/Edge and Power BI Desktop execution are unavailable. Both 1440×810 and 1366×768 are tested on the host Mac Chrome with standard cross-platform fonts and native-Power-BI-feasible report patterns. No confidential sources or real conversations are added to the deployment; prior local-only Beta work remains excluded.
