# Parent Portal Success Matrix alignment — prototype audit

This assessment uses the success measurements supplied in the 11 December 2026 refinement request. The original Success Matrix file was not available in the workspace. All displayed records are synthetic.

| Success measurement | Prototype status | Current evidence and remaining requirement |
| --- | --- | --- |
| Portal page views | Partially covered | Page 1 counts dated mock `page_view` events. Production GA mapping and exclusions require validation. |
| Chat initiation rate | Partially covered | Page 2 now separates active-user opening and later-question rates. Active-user qualification, user linkage and valid submission need production confirmation. |
| Onboarding completion rate | Future requirement | First-login flags and journey stages do not establish completed onboarding. Need an approved completion event and eligible denominator. |
| Thumbs-up rate | Partially covered | Page 4 calculates Thumbs Up / (Thumbs Up + Thumbs Down) on mock submissions; unrated responses are excluded. Production rating unit needs confirmation. |
| Wellbeing Snapshot engagement | Partially covered | Distinct mock page viewers are available; eligible-parent denominator and qualifying interaction event are not. Rate remains pending. |
| Parent awareness, confidence and motivation | Future requirement | No validated survey instrument or source is connected. |
| Health Plan follow-up engagement | Pending confirmation | Quick Reply and entry-point events are not proof of completed Health Plan follow-up. Need a defined follow-up event and linked cohort. |
| Returning user rate and use beyond onboarding | Partially covered | Returning mock sessions and proposed non-mandatory native-feature engagement are shown; user and feature definitions need approval. |
| Channel entry-point mix | Partially covered | Recorded in-product AI entry points are shown. SMS, email and EDM tracking are unavailable. |
| Year-on-year Lifestyle Questionnaire improvement | Future requirement | Requires comparable annual questionnaire cohorts, scoring and approved analysis method. |

Potential overlap with Post-Ops: service availability, API errors, latency, alerts and cost remain illustrative on Operations & AI Quality. No additional operational dashboard is planned here.
