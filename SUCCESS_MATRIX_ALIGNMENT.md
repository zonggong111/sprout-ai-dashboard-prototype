# Parent Portal Success Matrix alignment — prototype audit

This assessment uses the success measurements supplied in the 11 December 2026 refinement request. The original Success Matrix file was not available in the workspace. All displayed records are synthetic.

| Success measurement | Prototype status | Current evidence and remaining requirement |
| --- | --- | --- |
| Gwen WhatsApp click-through | Partially covered | Historical transition proxy only. Current portal page views measure arrival and use after transition; no verified click-through join or comparable denominator is available. |
| Portal page views | Partially covered | Page 1 counts dated mock `page_view` events. Production GA mapping and exclusions require validation. |
| Strategic fit | Pending confirmation | Business-level assessment rather than a confirmed dashboard metric; needs agreed criteria and evidence. |
| Chat initiation rate | Partially covered | Page 2 now separates active-user opening and later-question rates. Active-user qualification, user linkage and valid submission need production confirmation. |
| Onboarding completion rate | Future requirement | First-login flags and journey stages do not establish completed onboarding. Need an approved completion event and eligible denominator. |
| Thumbs-up rate | Partially covered | Page 4 calculates Thumbs Up / (Thumbs Up + Thumbs Down) on mock submissions; unrated responses are excluded. Production rating unit needs confirmation. |
| Wellbeing Snapshot engagement | Partially covered | Distinct mock page viewers are available; eligible-parent denominator and qualifying interaction event are not. Rate remains pending. |
| Pre-Screening Engagement | Partially covered | Wellbeing Snapshot page viewers are an interaction proxy. Pilot-stage eligible population and completed interaction need confirmation. |
| Parent awareness, confidence and motivation | Future requirement | No validated survey instrument or source is connected. |
| Health Plan follow-up engagement | Pending confirmation | Quick Reply and entry-point events are not proof of completed Health Plan follow-up. Need a defined follow-up event and linked cohort. |
| Follow-up completion and Quick Reply engagement | Partially covered | General Quick Reply events are counted, while follow-up completion is unavailable. Health Plan or Lifestyle Prescription linkage needs confirmation. |
| Returning user rate and use beyond onboarding | Partially covered | Returning mock sessions and proposed non-mandatory native-feature engagement are shown; user and feature definitions need approval. |
| Scroll-depth engagement | Partially covered | Page 1 shows deterministic synthetic 90% depth examples by eligible content page. Production scroll events, page-view IDs and eligible page list are unavailable. |
| Channel entry-point mix | Partially covered | Recorded in-product AI entry points are shown. SMS, email and EDM tracking are unavailable. |
| Year-on-year Lifestyle Questionnaire improvement | Future requirement | Requires comparable annual questionnaire cohorts, scoring and approved analysis method. |

Potential overlap with Post-Ops: service availability, API errors, latency, alerts and cost remain illustrative on Operations & AI Quality. No additional operational dashboard is planned here.
