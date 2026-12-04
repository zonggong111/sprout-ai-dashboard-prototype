# GA mapping assessment — 4 December review

> Archived iteration: applicability and metric definitions below may describe older exports. Current synthetic runtime uses Information/Recommendation Accuracy and Quality, Guardrail Safety; see README and the in-app Metric Dictionary. This note is not validation of the missing combined Beta 2 workbook or current GA reports.
Original named GA exports were not found in this checkout. This assesses requirements against synthetic prototype fields, not production certification. Directly supported means a standard GA concept, conditional on property, identity, scope and export validation. Empty UAT does not establish missing production tracking.

Engagement duration measures time. Recorded portal actions measure frequency. These are different metrics.

## Unique portal users

- **Question:** How many people visit?
- **Metric:** Distinct visitors
- **Required GA fields:** user_pseudo_id or agreed reporting identity; portal page scope
- **Calculation:** COUNT DISTINCT scoped user ID; recompute per date selection
- **Unit:** users
- **Status:** Pending validation
- **Added value:** Date/content comparison
- **Limitations:** Prototype IDs are not verified GA reporting identities or unique parents.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## First-time users

- **Question:** Are we reaching new visitors?
- **Metric:** New portal users
- **Required GA fields:** first_visit / agreed portal-first visit definition
- **Calculation:** Distinct IDs marked first login in prototype
- **Unit:** users
- **Status:** Pending validation
- **Added value:** Compare acquisition with repeat use
- **Limitations:** is_first_login is a prototype field; not verified equivalent to GA newUsers.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## Returning users

- **Question:** Do visitors come back?
- **Metric:** Returning visitors
- **Required GA fields:** Reporting identity, first-visit history
- **Calculation:** Prototype selected users minus selected first-login IDs
- **Unit:** users
- **Status:** Pending validation
- **Added value:** Retention context
- **Limitations:** Not verified equivalent to GA returning users; period/session definition must be agreed.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## Page views

- **Question:** How much content is viewed?
- **Metric:** Portal page views
- **Required GA fields:** page_view, page_location, portal scope
- **Calculation:** COUNT page_view events
- **Unit:** views
- **Status:** Directly supported
- **Added value:** Comparable date and content context
- **Limitations:** Direct standard event concept only; production property, page scope and export availability unverified.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## Engagement / session

- **Question:** How long are visitors engaged?
- **Metric:** Average engagement duration per session
- **Required GA fields:** engagement_time_msec, ga_session_id + user identity
- **Calculation:** SUM engagement seconds / distinct session keys
- **Unit:** seconds/session
- **Status:** Requires additional calculation
- **Added value:** Duration alongside visit frequency
- **Limitations:** Current synthetic engagement_time is seconds. GA export unit, session identity, duration scope and denominator require validation. Not action counts.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## portaltrend

- **Question:** When does reach change?
- **Metric:** Visitors and page views by period
- **Required GA fields:** timestamp, user identity, page_view
- **Calculation:** Per Day/Week/Month distinct visitors and view counts; do not sum daily distinct users
- **Unit:** users / views
- **Status:** Requires additional calculation
- **Added value:** Compare reach with consumption
- **Limitations:** Separate series have different units; UTC buckets; completeness and timezone TBC.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## Page views by weekday / hour (SGT)

- **Question:** When is content used?
- **Metric:** Hourly page views
- **Required GA fields:** page_view, event_timestamp
- **Calculation:** Count by Asia/Singapore weekday/hour after UTC conversion
- **Unit:** views
- **Status:** Requires additional calculation
- **Added value:** Identify scheduling windows with content filters
- **Limitations:** Hourly timestamps required; aggregated weekday exports cannot reconstruct this matrix.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## audience

- **Question:** What share is new or returning?
- **Metric:** New/returning mix
- **Required GA fields:** User identity + first-visit history
- **Calculation:** Disjoint prototype first-login vs remaining IDs / selected distinct users
- **Unit:** users / %
- **Status:** Pending validation
- **Added value:** Filter-compatible audience mix
- **Limitations:** Prototype partition is not verified GA new/returning semantics.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## actions

- **Question:** Which actions do parents take?
- **Metric:** Recorded portal action frequency
- **Required GA fields:** Confirmed action events + event ID/timestamp
- **Calculation:** Count matched event rows; not duration or unique people
- **Unit:** actions
- **Status:** Requires additional data or tracking
- **Added value:** Compare action types and inspect linked event records
- **Limitations:** Existing child_card_select, resource_card_click, view_health_plan, view_personalised_recommendations, complete_lq are prototype names, not confirmed production events. Empty UAT does not establish absence in production.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## pillars

- **Question:** Which resource themes attract clicks?
- **Metric:** Resource clicks by content pillar
- **Required GA fields:** Confirmed resource click event; content_pillar parameter
- **Calculation:** Count resource_card_click rows by pillar
- **Unit:** clicks
- **Status:** Requires additional data or tracking
- **Added value:** Cross-filter reach/content and inspect event evidence
- **Limitations:** Content parameter and production click event need confirmation; clicks are not content reading time.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## Entered sessions

- **Question:** How many sessions open iSprout AI?
- **Metric:** Chat-entry sessions
- **Required GA fields:** Session key, agreed chat-entry event
- **Calculation:** Distinct entry sessions in range
- **Unit:** sessions
- **Status:** Pending validation
- **Added value:** Compare entry routes
- **Limitations:** Prototype chat_entry_event_flag; GA session key should include user identity. Source export definition TBC.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## Started sessions

- **Question:** How many entry sessions send a question?
- **Metric:** Active chat sessions
- **Required GA fields:** Session key, chat-entry and user-message events
- **Calculation:** Distinct started session IDs; confirm subset of entrants
- **Unit:** sessions
- **Status:** Pending validation
- **Added value:** Entry-to-message conversion
- **Limitations:** Current prototype flags not verified production events; session cohort and route attribution TBC.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## Session conversion

- **Question:** Do openers begin chatting?
- **Metric:** Started / entered sessions
- **Required GA fields:** Same eligible entry cohort + message linkage
- **Calculation:** Started entry sessions / entered sessions
- **Unit:** %
- **Status:** Requires additional calculation
- **Added value:** Meaningful route/date comparison
- **Limitations:** Not user-based conversion. Verify session intersection and cross-route attribution before production.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## Messages sent

- **Question:** How many questions are sent?
- **Metric:** User message count
- **Required GA fields:** Agreed user-message event; bot messages excluded
- **Calculation:** SUM exported daily chat_messages_sent
- **Unit:** messages
- **Status:** Pending validation
- **Added value:** Activity patterns
- **Limitations:** Daily export lacks route detail; do not apply route selection to independent daily totals.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## Messages / conversation

- **Question:** How deep are conversations?
- **Metric:** Message depth
- **Required GA fields:** Chat session ID + user-message events
- **Calculation:** Existing exported messages / active sessions
- **Unit:** messages/session
- **Status:** Requires additional calculation
- **Added value:** Compare depth over periods
- **Limitations:** Session vs conversation unit and daily aggregate lineage TBC; do not average unweighted ratios.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## funnel

- **Question:** Where do visitors stop?
- **Metric:** Portal → AI open → message users
- **Required GA fields:** Stable identity across portal/chat; entry/message events
- **Calculation:** Distinct user sets, opened intersect portal, messaged intersect opened
- **Unit:** users
- **Status:** Requires additional calculation
- **Added value:** Cohort-consistent funnel beyond separate GA reports
- **Limitations:** Same-period set funnel, not ordered event-sequence conversion; ordering/window and identity need confirmation.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## routes

- **Question:** Which entry routes start chats?
- **Metric:** Entry and active sessions by route
- **Required GA fields:** Session key, entry_point, entry/message event
- **Calculation:** Distinct sessions per route; route attribution TBC
- **Unit:** sessions
- **Status:** Requires additional calculation
- **Added value:** Compare conversion by route
- **Limitations:** Multi-route sessions can overlap; actual entry_point parameter unverified.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## activity

- **Question:** How does chat activity change?
- **Metric:** Started sessions and messages over time
- **Required GA fields:** Chat_Sessions_Started daily counts; user-message counts
- **Calculation:** SUM daily counts within each period
- **Unit:** sessions / messages
- **Status:** Requires additional calculation
- **Added value:** Compare activity/date patterns
- **Limitations:** Daily sessions must be date-disjoint; sessions spanning days may duplicate. No GA-to-conversation-log join.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## input

- **Question:** Do parents type or use suggested replies?
- **Metric:** Question input method
- **Required GA fields:** User-message event, trigger or input_method
- **Calculation:** Count chat_message_sent by trigger
- **Unit:** messages
- **Status:** Requires additional data or tracking
- **Added value:** Compare free text vs quick replies
- **Limitations:** Quick_Replies export alone cannot establish all typed messages; complete denominator and trigger coding TBC.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## mix

- **Question:** What feedback is received?
- **Metric:** Positive / negative / general feedback
- **Required GA fields:** Confirmed feedback event, rating, submission ID
- **Calculation:** Count selected GA-shaped submissions by feedback type
- **Unit:** submissions
- **Status:** Requires additional data or tracking
- **Added value:** Compare rating mix with separately sourced reasons
- **Limitations:** Rating events/enum unverified; GA totals have no case-level join to backend reasons.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## Feedback submissions

- **Question:** What feedback do parents submit?
- **Metric:** Feedback submissions
- **Required GA fields:** Confirmed feedback event, submission ID, feedback_type
- **Calculation:** Count selected submission events with the specified feedback type; all types for total
- **Unit:** submissions
- **Status:** Requires additional data or tracking
- **Added value:** Date-context feedback mix; distinct from case-level reasons
- **Limitations:** Prototype feedback_type is not verified production coding. Binary negative rating uses a different denominator: positive + negative only. No join to backend feedback cases.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## Positive

- **Question:** What feedback do parents submit?
- **Metric:** Positive
- **Required GA fields:** Confirmed feedback event, submission ID, feedback_type
- **Calculation:** Count selected submission events with the specified feedback type; all types for total
- **Unit:** submissions
- **Status:** Requires additional data or tracking
- **Added value:** Date-context feedback mix; distinct from case-level reasons
- **Limitations:** Prototype feedback_type is not verified production coding. Binary negative rating uses a different denominator: positive + negative only. No join to backend feedback cases.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## Negative

- **Question:** What feedback do parents submit?
- **Metric:** Negative
- **Required GA fields:** Confirmed feedback event, submission ID, feedback_type
- **Calculation:** Count selected submission events with the specified feedback type; all types for total
- **Unit:** submissions
- **Status:** Requires additional data or tracking
- **Added value:** Date-context feedback mix; distinct from case-level reasons
- **Limitations:** Prototype feedback_type is not verified production coding. Binary negative rating uses a different denominator: positive + negative only. No join to backend feedback cases.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## General

- **Question:** What feedback do parents submit?
- **Metric:** General
- **Required GA fields:** Confirmed feedback event, submission ID, feedback_type
- **Calculation:** Count selected submission events with the specified feedback type; all types for total
- **Unit:** submissions
- **Status:** Requires additional data or tracking
- **Added value:** Date-context feedback mix; distinct from case-level reasons
- **Limitations:** Prototype feedback_type is not verified production coding. Binary negative rating uses a different denominator: positive + negative only. No join to backend feedback cases.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## Negative share

- **Question:** What feedback do parents submit?
- **Metric:** Negative share
- **Required GA fields:** Confirmed feedback event, submission ID, feedback_type
- **Calculation:** Negative / all submissions including general
- **Unit:** %
- **Status:** Requires additional data or tracking
- **Added value:** Date-context feedback mix; distinct from case-level reasons
- **Limitations:** Prototype feedback_type is not verified production coding. Binary negative rating uses a different denominator: positive + negative only. No join to backend feedback cases.
- **Source:** Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied

## Other desired analyses and confirmation needs

Page-level views require page_location/title scope; aggregate reach does not replace page ranking. Scroll_Depth is not currently visualised; meaningful completion/reading analysis needs thresholds, page scope and an eligible-view denominator. CTA event names and parameters, session-start definitions, user-message tracking and quick-reply denominators require Jason’s confirmation. The seven requested original exports are absent, not assumed empty or unavailable in production.

Local business metric mappings were inspected for requirements. Exact confirmed tables, fields, joins, PHDH availability, export freshness and timezone remain outstanding. The workbooks and internal exports are not runtime dependencies or deployment artifacts.
