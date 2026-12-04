"""Source-aware assessment of GA-shaped prototype visuals; no private exports."""
import pandas as pd

# No original GA export was supplied in this checkout. Standard GA concepts below
# are requirements to validate, not assertions about production instrumentation.
def entry(question,metric,fields,logic,unit,status,value,limit):
    return dict(Question=question,Metric=metric,Required_GA_fields=fields,Calculation=logic,Unit=unit,Status=status,Added_value=value,Limitations=limit,Source='Synthetic cleaned_ga_events / engagement_daily; original GA exports not supplied')
C='Requires additional calculation';P='Pending validation';D='Directly supported';T='Requires additional data or tracking'
CATALOG={
 'Unique portal users':entry('How many people visit?','Distinct visitors','user_pseudo_id or agreed reporting identity; portal page scope','COUNT DISTINCT scoped user ID; recompute per date selection','users',P,'Date/content comparison','Prototype IDs are not verified GA reporting identities or unique parents.'),
 'First-time users':entry('Are we reaching new visitors?','New portal users','first_visit / agreed portal-first visit definition','Distinct IDs marked first login in prototype','users',P,'Compare acquisition with repeat use','is_first_login is a prototype field; not verified equivalent to GA newUsers.'),
 'Returning users':entry('Do visitors come back?','Returning visitors','Reporting identity, first-visit history','Prototype selected users minus selected first-login IDs','users',P,'Retention context','Not verified equivalent to GA returning users; period/session definition must be agreed.'),
 'Page views':entry('How much content is viewed?','Portal page views','page_view, page_location, portal scope','COUNT page_view events','views',D,'Comparable date and content context','Direct standard event concept only; production property, page scope and export availability unverified.'),
 'Engagement / session':entry('How long are visitors engaged?','Average engagement duration per session','engagement_time_msec, ga_session_id + user identity','SUM engagement seconds / distinct session keys','seconds/session',C,'Duration alongside visit frequency','Current synthetic engagement_time is seconds. GA export unit, session identity, duration scope and denominator require validation. Not action counts.'),
 'portaltrend':entry('When does reach change?','Visitors and page views by period','timestamp, user identity, page_view','Per Day/Week/Month distinct visitors and view counts; do not sum daily distinct users','users / views',C,'Compare reach with consumption','Separate series have different units; UTC buckets; completeness and timezone TBC.'),
 'Page views by weekday / hour (SGT)':entry('When is content used?','Hourly page views','page_view, event_timestamp','Count by Asia/Singapore weekday/hour after UTC conversion','views',C,'Identify scheduling windows with content filters','Hourly timestamps required; aggregated weekday exports cannot reconstruct this matrix.'),
 'audience':entry('What share is new or returning?','New/returning mix','User identity + first-visit history','Disjoint prototype first-login vs remaining IDs / selected distinct users','users / %',P,'Filter-compatible audience mix','Prototype partition is not verified GA new/returning semantics.'),
 'actions':entry('Which actions do parents take?','Recorded portal action frequency','Confirmed action events + event ID/timestamp','Count matched event rows; not duration or unique people','actions',T,'Compare action types and inspect linked event records','Existing child_card_select, resource_card_click, view_health_plan, view_personalised_recommendations, complete_lq are prototype names, not confirmed production events. Empty UAT does not establish absence in production.'),
 'pillars':entry('Which resource themes attract clicks?','Resource clicks by content pillar','Confirmed resource click event; content_pillar parameter','Count resource_card_click rows by pillar','clicks',T,'Cross-filter reach/content and inspect event evidence','Content parameter and production click event need confirmation; clicks are not content reading time.'),
 'Entered sessions':entry('How many sessions open iSprout AI?','Chat-entry sessions','Session key, agreed chat-entry event','Distinct entry sessions in range','sessions',P,'Compare entry routes','Prototype chat_entry_event_flag; GA session key should include user identity. Source export definition TBC.'),
 'Started sessions':entry('How many entry sessions send a question?','Active chat sessions','Session key, chat-entry and user-message events','Distinct started session IDs; confirm subset of entrants','sessions',P,'Entry-to-message conversion','Current prototype flags not verified production events; session cohort and route attribution TBC.'),
 'Session conversion':entry('Do openers begin chatting?','Started / entered sessions','Same eligible entry cohort + message linkage','Started entry sessions / entered sessions','%',C,'Meaningful route/date comparison','Not user-based conversion. Verify session intersection and cross-route attribution before production.'),
 'Messages sent':entry('How many questions are sent?','User message count','Agreed user-message event; bot messages excluded','SUM exported daily chat_messages_sent','messages',P,'Activity patterns','Daily export lacks route detail; do not apply route selection to independent daily totals.'),
 'Messages / conversation':entry('How deep are conversations?','Message depth','Chat session ID + user-message events','Existing exported messages / active sessions','messages/session',C,'Compare depth over periods','Session vs conversation unit and daily aggregate lineage TBC; do not average unweighted ratios.'),
 'funnel':entry('Where do visitors stop?','Portal → AI open → message users','Stable identity across portal/chat; entry/message events','Distinct user sets, opened intersect portal, messaged intersect opened','users',C,'Cohort-consistent funnel beyond separate GA reports','Same-period set funnel, not ordered event-sequence conversion; ordering/window and identity need confirmation.'),
 'routes':entry('Which entry routes start chats?','Entry and active sessions by route','Session key, entry_point, entry/message event','Distinct sessions per route; route attribution TBC','sessions',C,'Compare conversion by route','Multi-route sessions can overlap; actual entry_point parameter unverified.'),
 'activity':entry('How does chat activity change?','Started sessions and messages over time','Chat_Sessions_Started daily counts; user-message counts','SUM daily counts within each period','sessions / messages',C,'Compare activity/date patterns','Daily sessions must be date-disjoint; sessions spanning days may duplicate. No GA-to-conversation-log join.'),
 'input':entry('Do parents type or use suggested replies?','Question input method','User-message event, trigger or input_method','Count chat_message_sent by trigger','messages',T,'Compare free text vs quick replies','Quick_Replies export alone cannot establish all typed messages; complete denominator and trigger coding TBC.'),
 'mix':entry('What feedback is received?','Positive / negative / general feedback','Confirmed feedback event, rating, submission ID','Count selected GA-shaped submissions by feedback type','submissions',T,'Compare rating mix with separately sourced reasons','Rating events/enum unverified; GA totals have no case-level join to backend reasons.'),
}

def help_text(key):
    row=CATALOG.get(key)
    if not row:return None
    return '\n\n'.join(f'{label}: {row[field]}' for label,field in [('Business question','Question'),('Measures','Metric'),('Calculation','Calculation'),('Unit / population','Unit'),('Required GA fields','Required_GA_fields'),('Assessment','Status'),('Dashboard value','Added_value'),('Source','Source'),('Limitations','Limitations')])

def table():return pd.DataFrame([dict(Visual=key,**row) for key,row in CATALOG.items()])

BUSINESS_VISUALS={
 'topics':('What are parents asking?','Count selected conversation-log question records by primary topic; top eight only.','Question logs; topic coding quality unverified; no Beta/GA join.'),
 'clusters':('Which questions recur?','Exported number_of_similar_questions ranked by representative phrase; top five, all dates.','Undated similarity clusters; not a selected-date trend; exact query_ids link cases.'),
 'checks':('Which questions merit a content check?','Count independent fallback, unsuccessful and classification-review flags in the topic/date cohort; flags may overlap.','Conversation logs; investigation candidates, not confirmed knowledge gaps.'),
 'topictrend':('How do parent needs change?','Question count by UTC Day/Week/Month and selected topics.','Conversation logs, separate from GA reach.'),
 'Specific themes · all dates':('Which specific needs recur?','Original cluster phrase and variant count, sorted by variants.','Undated cluster export; no false date filtering.'),
 'reasons':('Why did parents give negative feedback?','Distinct backend feedback_id per reason / distinct eligible negative cases; reasons overlap.','Feedback case logs; independent of GA submission totals.'),
 'Topic × feedback reason':('Which topics attract which feedback?','Distinct backend feedback IDs by topic/reason after reason selection.','Feedback logs only; sparse categories do not establish causation.'),
 'latency':('How quickly does the service respond?','P50, P95 and mean synthetic request milliseconds converted to seconds by selected period.','Synthetic request samples; not end-to-end perceived latency.'),
 'tokens':('What processing resources are used?','Sum illustrative input and output tokens by selected period.','Synthetic operational fixture; not actual billing.'),
 'alerts':('What service alerts need attention?','Sum illustrative critical and warning alerts in the selected calendar.','No production alert feed; not real incidents.'),
 'How questions were handled':('Can the AI address parents’ questions?','One source-mapped primary outcome per unique selected question/response ID; count / all selected IDs.','Synthetic fixtures; conditional/partial answers provisionally Answered. Potential gap cause unconfirmed. All five categories account for 100%.'),
 'Topics that need answerability attention':('Where are answers constrained?','Distinct selected question IDs by common topic and exclusive primary outcome.','Same selected synthetic population; topic aliases provisional. Refusals and fallback are not automatically failures.'),
 'Topics with safety or information signals':('What triggers safety or information investigation?','Independent source signal n/N = flagged / questions with recorded flag, grouped by topic. Missing flags are N/A.','Explicit synthetic source flags; candidates not confirmed gaps; appropriate refusal distinct from handling defect.'),
 'review_failreasons':('Why did assessments fail?','Distinct linked question IDs per original AI Judge reason; missing codes unclassified, categories may overlap.','Latest selected valid Judge assessments. Suspected reasons, not Human/Lead confirmed causes.'),
 'review_failtopics':('Which topics are affected?','Distinct questions with a failed applicable criterion in selected date/source/reason context, grouped by topic.','Synthetic evaluation unit-ID joins only; not all parent questions or confirmed knowledge gaps.'),
 'review_failagents':('Which AI components are affected?','Distinct failed question IDs by assigned component after topic/reason filters.','Synthetic unit/agent relationship; one question can fail multiple criteria.'),
}
_base_help=help_text

def help_text(key):
 if key in CATALOG:return _base_help(key)
 if key in BUSINESS_VISUALS:
  question,calculation,source=BUSINESS_VISUALS[key]
  return f'Business question: {question}\n\nCalculation / population: {calculation}\n\nSource / limitations: {source}'
 return None

for label in ['Feedback submissions','Positive','Negative','General','Negative share']:
 CATALOG[label]=entry('What feedback do parents submit?',label,'Confirmed feedback event, submission ID, feedback_type',
  'Negative / all submissions including general' if label=='Negative share' else 'Count selected submission events with the specified feedback type; all types for total',
  '%' if label=='Negative share' else 'submissions',T,'Date-context feedback mix; distinct from case-level reasons','Prototype feedback_type is not verified production coding. Binary negative rating uses a different denominator: positive + negative only. No join to backend feedback cases.')

BUSINESS_VISUALS.update({
 'Answer outcomes by topic':('Which needs are answered or left unresolved?','Unique selected question/response IDs by topic and one primary outcome. All questions, including Other, form the population.','Synthetic Beta examples only. Unable is not automatically a knowledge gap. No join to Main logs.'),
 'Topics That Trigger Safety Rules':('Which topics trigger safety rules?','Recorded Yes trigger flags / questions with a recorded Yes or No flag, by topic. Includes answered cases, not only refusals.','Explicit synthetic source flags; missing is N/A. A trigger is not automatically an appropriate refusal or a safety failure.'),
 'Topics iSprout AI May Lack Information On':('Which topics need information-gap investigation?','Only explicit potential-gap candidate flags; candidate count / recorded candidate flags. Unknown flags remain N/A.','Candidates are not confirmed gaps; neither an unanswered outcome nor a fallback is sufficient. Source classifier needs validation.'),
 'log_checks':('Which log questions need a content check?','Independent fallback, unsuccessful and topic-coding flags; overlap allowed. Counts use the log-specific date range.','Separate conversation-log population. A topic coding flag is not a confirmed knowledge gap; no Beta/log join.')
})
