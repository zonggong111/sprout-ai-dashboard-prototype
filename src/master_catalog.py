"""Deploy-safe definitions for the current prototype. No internal results/evidence."""
import pandas as pd
ROWS=[]
PAGES={0:'Portal Reach & Engagement',1:'iSprout AI Usage & Journey',2:'Parent Needs',3:'Parent Feedback',7:"Can iSprout AI Answer Parents' Questions?",4:'Operations & AI Quality'}

def add(id,page,name,purpose,formula,unit,population,source,fields,numerator='Not a ratio',denominator='Not a ratio',limit='',need='',target='No approved target',keys=()):
 row={'Visual ID':id,'Page':PAGES[page],'Metric / visual':name,'Business purpose':purpose,'Definition':formula,'Unit':unit,'Reporting population':population,'Numerator':numerator,'Denominator':denominator,'Unique identifier / counting rule': 'Distinct stated IDs; repeated question text is never deduplicated' if 'question' in population.lower() else 'Recompute distinct IDs in scope; event rows count frequency, not unique people',
 'Calculation formula':formula,'Data source':source,'Required source fields':fields,'Applied filters':'Selected source UTC dates; source-compatible topic/function/outcome filters. Separate source populations are not joined.',
 'Target and approval':target,'Current limitation':limit or 'Synthetic design only; original production validation pending.','Additional data requirement':need or 'Approved source schema, identifiers, reporting scope and freshness.',
 'Validation status':'Implemented but awaiting data validation','Navigation path':f"Main Dashboard > {PAGES[page]} > {name}", '_page':page,'_keys':list(keys)}
 ROWS.append(row)

GA='Synthetic GA-shaped events; tracking specification is requirements evidence, not live SIT/Production validation'
LOG='Synthetic backend conversation logs'
BETA='Synthetic Beta 2 framework examples; historical results are not loaded'
GAP='Original current GA reports are not available in this environment; SIT/Production parity is not assumed.'
add('PR-K01',0,'Unique portal visitors','Understand portal reach','COUNTDISTINCT(user_id_anonymised)','users','Selected portal event IDs',GA,'user identity, timestamp',limit='Mock reporting IDs are not unique parents. '+GAP,keys=['Unique portal visitors'])
add('PR-K02',0,'First-login flag','Understand recorded first logins','COUNTDISTINCT(user ID WHERE is_first_login=True)','users','Selected flagged events',GA,'is_first_login, user ID',limit='First login is not automatically GA New Users.',keys=['First-login flag'])
add('PR-K03',0,'Returning users','Measure repeat visits','COUNTDISTINCT(user ID WHERE explicit returning flag=True); unavailable without flag','users','Selected explicitly classified users',GA,'returning-user flag and reporting identity',limit='Not total minus first-time users; groups can overlap.',keys=['Returning users'])
add('PR-K04',0,'Page views','Measure recorded page visits','COUNT(event_name=page_view)','views','Selected page_view events',GA,'event_name, page title/path, timestamp',limit='A view is not a completed action. '+GAP,keys=['Page views'])
add('PR-K05',0,'Engagement per session','Understand engagement duration','SUM(recorded engagement seconds) / DISTINCTCOUNT(user+session key)','seconds/session','Same scoped engagement/session events',GA,'engagement_time in seconds, user ID, session ID',numerator='Recorded engagement seconds',denominator='Distinct user+session keys',limit='Not average engagement per active user and not action frequency. Source units/denominator require validation.',keys=['Engagement / session'])
add('PR-V01',0,'Usage trend','Identify changes over calendar periods','Recalculate selected metric within calendar Day / Monday-start Week / Month; missing periods unavailable','Selected metric unit','Selected dated compatible events',GA,'timestamp, user identity, selected metric fields',limit='Distinct period users are never sums of daily users. No invented usage benchmark.',keys=['portaltrend'])
for id,name,formula,unit,num,den in [
 ('PR-F01','Portal Feature Usage — Page views','COUNT(page_view) within feature scope','views','Page-view rows','Not a ratio'),
 ('PR-F02','Portal Feature Usage — Active users','DISTINCTCOUNT(explicit active-user flag IDs)','users','Distinct qualified mock IDs','Not a ratio'),
 ('PR-F03','Portal Feature Usage — Views per active user','COUNT(page_view) / DISTINCTCOUNT(active-user IDs)','views/user','Page views in scope','Active users in the same scope'),
 ('PR-F04','Portal Feature Usage — Engagement per active user','SUM(engagement duration) / DISTINCTCOUNT(active-user IDs)','seconds/user','Total engagement seconds in scope','Active users in the same scope')]:
 add(id,0,name,'Compare meaningful portal functions',formula,unit,'Selected page/function event scope',GA,'page title/path, user ID, active flag, engagement duration',num,den,limit='The active flag is explicitly synthetic, not a GA qualification rule. Business-function grouping is provisional; users are recomputed across underlying pages, not summed. System pages included by default.',keys=['features'] if id=='PR-F01' else [])
add('PR-V03',0,'Page views by weekday and hour','Understand when parents use the portal','Count page_view rows by Asia/Singapore weekday/hour after UTC conversion','views','Selected page_view events',GA,'hour-level UTC timestamp, page_view',limit='The aggregate report does not prove hour-level availability.',keys=['Page views by weekday / hour (SGT)'])
add('PR-V04',0,'First and return visits','Inspect distinct user classifications','Independent distinct first-login and returning flag sets; no forced 100% total','users','Selected user-flag events',GA,'first-login and returning flags',limit='Flag groups may overlap; unknown returning flag is N/A.',keys=['First and return visits'])
add('PR-V05',0,'Resource clicks by content pillar','Identify interest in resource content','COUNT(resource_card_click) grouped by content_pillar','clicks','Resource-click events only',GA,'resource_card_click, content_pillar, content_topic, article_title',limit='Quick Reply events are not Resource Clicks; actual event/parameter availability pending.',keys=['pillars'])
add('PR-V06',0,'Recorded Portal Actions','Inspect supporting action frequency','Count mapped action event rows; CTA labels retain their event scope','actions/clicks','Selected action events',GA,'event_name, cta_label, timestamp',limit='Button clicks do not prove completed questionnaire, Health Plan reading or another completed task.',keys=['actions'])
add('PR-D01',0,'Portal Feature Usage Details','Inspect original pages and mapping','Recalculate per original page; original labels retained; explicit all/business/system inclusion','Selected metric unit','Same scoped feature events',GA,'original page name, business mapping, metric fields',limit='Do not silently exclude Login Loading, Session Timeout or Logout; system durations need investigation.')

for id,name,formula,unit,num,den in [
 ('UJ-K01','Recorded entry sessions','COUNTDISTINCT(user+session with AI entry)','sessions','Entry session IDs','Not a ratio'),
 ('UJ-K02','Entry sessions with Send','COUNTDISTINCT(entry session with later Send event)','sessions','Ordered linked session IDs','Not a ratio'),
 ('UJ-K03','Entry-to-Send rate','Ordered Send-after-entry sessions / entry sessions','%','Ordered linked Send sessions','Eligible entry sessions'),
 ('UJ-K04','Recorded Send events','COUNT(chat_message_sent rows)','events','Send event rows','Not a ratio'),
 ('UJ-K05','Questions per conversation from logs','Question rows / distinct backend conversation IDs','questions/conversation','Backend question IDs','Backend conversation IDs')]:
 add(id,1,name,'Understand entry and interaction',formula,unit,'Linked mock event sessions' if id!='UJ-K05' else 'Separate backend question records',GA if id!='UJ-K05' else LOG,'user+session IDs, timestamp, entry flag, Send event' if id!='UJ-K05' else 'query_id, conversation_id',num,den,limit='Send-button tracking is not verified successful submission. Backend logs are not joined to GA routes.',keys=[name])
add('UJ-V01',1,'Recorded user journey','Locate progression through recorded steps','Same user+session: portal view before AI entry, then later Send event; distinct users at each stage','users','One linked ordered event cohort',GA,'user identity, session, timestamps, page/entry/Send events',limit='Conversation-start and delivery acknowledgement are unavailable, not zero. No unrelated aggregate stages.',keys=['funnel'])
add('UJ-V02',1,'Entry routes','Compare routes using a compatible denominator','Distinct sessions by first entry route; Send-after-entry count in same session','sessions','Eligible linked entry sessions',GA,'entry_point, user+session, timestamps',limit='Not a user-based initiation rate. CTA exposure and production linking require confirmation.',keys=['routes'])
add('UJ-V03',1,'Conversation activity','Understand interaction timing','Recalculate selected entry-session or Send-event measure by calendar period','sessions or events','Dated mock events',GA,'timestamp, session IDs, event/entry flags',limit='Single selected unit per plot; Send events are not confirmed delivered messages.',keys=['activity'])
add('UJ-V04',1,'Typed and suggested questions','Compare explicit input methods','COUNT recorded user-message events by explicit mock input tag','events','Same user-message event population',GA,'input method / trigger and message event',limit='Never total messages minus Quick Reply clicks. Pillar/page tagging and event equivalence require confirmation.',keys=['input'])
add('UJ-V05',1,'Questions per conversation','Understand conversation depth','Count backend question rows per conversation, then count conversations in 1 / 2–3 / 4+ groups','conversations','Separate backend conversation logs',LOG,'query_id, conversation_id',limit='Session boundary and production key need validation; no forced GA source.',keys=['intensity'])

for id,name,formula,unit in [('PN-K01','Questions in selected dates','COUNT selected source question IDs','questions'),('PN-K02','Recurring Question Groups','COUNT exported undated groups','groups'),('PN-K03','Questions with Similar Meaning','SUM exported group variant counts','group memberships')]:
 add(id,2,name,'Understand parents’ questions',formula,unit,'Selected question logs' if id=='PN-K01' else 'All-history undated group export',LOG,'query_id, timestamp, primary_topic; cluster membership IDs',limit='Undated groups remain all-history. Membership counts may overlap and are not distinct questions.',keys=[name] if id!='PN-K01' else ['Questions in selected dates'])
add('PN-V01',2,'Most Common Topics','Identify common parent needs','Count date-filtered question IDs by topic; top eight','questions','Selected dated question logs',LOG,'query_id, timestamp, primary_topic',limit='Common topic codebook still needs validation against actual Beta questions.',keys=['topics'])
add('PN-V02',2,'Recurring Questions','Inspect specific repeated needs','Rank exported similar-meaning group counts; exact membership IDs filter selected-date evidence','group memberships','All-history groups; selected-date linked evidence',LOG,'representative question, variant counts, query_ids',limit='Recurring questions are not automatically knowledge gaps. Duplicate theme view consolidated.',keys=['clusters'])
add('PN-V03',2,'Topic demand over time','Understand changes in parent needs','Count questions by selected topic and calendar period','questions','Selected dated logs',LOG,'query_id, timestamp, primary_topic',limit='No invented topic mapping; unresolved classifications remain pending.',keys=['topictrend'])

for id,name,formula,unit,num,den in [('PF-K01','Feedback submissions','COUNT(feedback_submit events)','submissions','Submission events','Not a ratio'),('PF-K02','Positive','COUNT positive submissions','submissions','Positive events','Not a ratio'),('PF-K03','Negative','COUNT negative submissions','submissions','Negative events','Not a ratio'),('PF-K04','General','COUNT general submissions','submissions','General events','Not a ratio'),('PF-K05','Negative submission share','Negative / (Positive + Negative + General)','%','Negative events','All submitted feedback events')]:
 add(id,3,name,'Understand parent-reported feedback',formula,unit,'Scoped feedback submission events',GA,'feedback_submit, feedback_type, timestamp',num,den,limit='A Feedback page view is not a submission. Binary rating share excludes General and has a different denominator.',keys=[name,'Negative share'] if id=='PF-K05' else [name])
add('PF-V01',3,'Feedback received','Compare submitted feedback categories','Count positive/negative/general feedback_submit events','submissions','Scoped GA-shaped feedback events',GA,'feedback_submit, feedback_type',limit='Tracking specification is available; actual SIT submission/category validation pending.',keys=['mix'])
add('PF-V02',3,'Reasons for dissatisfaction','Investigate case-linked feedback','DISTINCTCOUNT(feedback_id) by reason; reasons may overlap','cases','Independent backend negative cases',LOG,'feedback_id, reasons, linked query/response',limit='No join to GA totals; overlapping reasons are not exclusive shares.',keys=['reasons'])
add('PF-V03',3,'Affected topics','Locate dissatisfaction patterns','Distinct backend feedback IDs by topic and reason','cases','Same backend feedback case population',LOG,'feedback_id, question_category, reason',limit='No cross-filter to independent GA submission counts.',keys=['Topic × feedback reason'])

for id,name,formula,unit in [('AA-K01','Question-response pairs','COUNTDISTINCT(unit_id)','pairs'),('AA-K02','Unique conversations','COUNTDISTINCT(conversation_id)','conversations'),('AA-K03','Fully answered outcomes','Count explicit Answered primary tags','pairs'),('AA-K04','Recorded fallback signals','Count fallback=True / records with known fallback flag','flagged / known pairs')]:
 add(id,7,name,'Understand answerability within one population',formula,unit,'Selected synthetic question-response pairs',BETA,'unit_id, conversation_id, explicit primary outcome and signals',limit='Final business unit and source IDs pending. Fallback may overlap safety or answered outcomes; it is not a confirmed gap.',keys=[name,'Answered outcomes'] if id=='AA-K03' else [name])
add('AA-V01',7,'How questions were handled','Reconcile exclusive outcomes','Count exactly one explicit proposed primary tag per unit_id; missing/unknown tags go to Undetermined; count / all selected pairs','pairs / %','All selected pairs, including undetermined',BETA,'explicit final category; separate overlapping flags',limit='Partial answers stay distinct. Mixed-response precedence requires approval; no text inference.',keys=['How questions were handled'])
add('AA-V02',7,'Answer outcomes by topic','Identify limitations by topic','Distinct selected pair IDs by topic and exclusive primary outcome','pairs','Same selected pair population',BETA,'unit_id, topic, primary tag',limit='Topic codebook and actual outcome tags are not validated.',keys=['Answer outcomes by topic'])
add('AA-V03',7,'Topics That Trigger Safety or Scope Rules','Find triggered conversations and questions','Count explicit trigger flags by topic; show observed / selected total and flag completeness; cases include answered records','pairs / conversations / %','Same selected pair population',BETA,'trigger flag, unit/conversation IDs, topic, refusal assessment',limit='Trigger is not refusal or failure. If flag coverage is incomplete, population prevalence is unavailable.',keys=['Topics That Trigger Safety or Scope Rules'])
add('AA-V04',7,'Topics Where Information May Be Missing','Inspect potential information gaps','Count explicitly tagged candidates; unknown confirmation remains unavailable','candidate pairs','Same selected pair population',BETA,'candidate/confirmed flags, retrieval/context/source/refusal evidence',limit='Not every fallback, failed or unanswered response is a gap. Confirmed gaps need an explicit reviewed field.',keys=['Topics Where Information May Be Missing'])
add('AA-D01',7,'Content checks from separate logs','Review other source-compatible signals','Count independent fallback, unsuccessful and topic-coding flags; exact log IDs filter evidence','questions','Separate dated backend-log cohort',LOG,'query_id, timestamp, fallback/success/manual-coding flags',limit='Not the Beta cohort; no cross-source joins. Topic coding is not a knowledge gap.',keys=['log_checks'])

for id,name,formula,unit,num,den in [('EP-K01','Eligible question pairs','Distinct eligible pair IDs','pairs','Eligible pairs','Not a ratio'),('EP-K02','AI-assessed questions','Distinct pair IDs with any valid applicable Judge result','pairs','Assessed pairs','Not a ratio'),('EP-K03','Assessment coverage','Any applicable evaluated pairs / eligible pairs','%','Assessed pairs','All eligible selected pairs'),('EP-K04','Passed criterion checks','COUNT current applicable Pass results','assessments','Pass criterion rows','Not a ratio'),('EP-K05','Failed criterion checks','COUNT current applicable Fail results','assessments','Fail criterion rows','Not a ratio'),('EP-K06','Complete required checks','Pairs with all required function criteria evaluated / eligible pairs','%','Complete pairs','All eligible selected pairs')]:
 add(id,4,name,'Track the intended full evaluation universe',formula,unit,'All selected eligible pairs, not a manual sample',BETA,'unit_id, function, criterion, source, version, current result',num,den,limit='Future intent is full-population coverage. Historical actual coverage cannot be inferred from aggregate agent counts. Any coverage and full-required coverage differ.',keys=[name,'Eligible questions'] if id=='EP-K01' else [name])
add('EP-V01',4,'Agent Performance','Assess performance against targets over time','SUM passed applicable evaluations / COUNT valid applicable Pass+Fail evaluations in each calendar period','% and evaluated n','Selected dated, version-consistent function/criterion records',BETA,'unit ID, function, criterion, result, question/evaluation dates, version','Pass counts','Valid applicable counts',limit='Information and Recommendation: Accuracy/Quality. Guardrail: Safety. Synthetic dates only; historical trend validation pending.',target='Historical Beta reference: A/Q 80%, Safety 100%; future production approval pending',keys=['AI Function Performance','Agent Performance','AI pass rates over time'])
add('EP-V02',4,'Selected-period performance','Determine whether the target was met','Total passed / total valid records; signed rate minus target in percentage points','% / passed-valid / pp','Same selected applicable evaluation cohort',BETA,'same performance fields',limit='N/A for inapplicable or unavailable results. Text Met/Below accompanies adverse colour.',target='Historical Beta reference; configurable, not approved ongoing production targets',keys=['Selected-period performance'])
add('EP-V03',4,'Performance by AI Function','Compare applicable functions','Pass / valid by function and criterion; inapplicable cells N/A','% / n/N','Same selected evaluation cohort',BETA,'function, criterion, result',limit='Do not assign Safety results to Information/Recommendation or A/Q to Guardrail.',keys=['Performance by AI Function'])
add('EP-D01',4,'Compare reporting periods','Inspect comparable before/after performance','Weighted pass/valid in independent periods for shared function/criterion, same evaluator/version; difference in pp','% / n/N / pp','Matched applicable function/criterion cohorts',BETA,'dates, function, criterion, source, evaluation-rule version',limit='Changes do not establish causation; populations/sampling may still differ.')
for id,name,formula,unit,num,den in [('FI-K01','Check failure rate','Failed / valid applicable checks','% / assessments','Failed checks','Valid checks'),('FI-K02','Questions with a failure','Distinct pairs with >=1 failed check / assessed pairs','% / pairs','Unique failed pairs','Unique assessed pairs'),('FI-K03','Matching failed questions','Distinct source-linked pair IDs after reason selection','pairs','Linked pair IDs','Not a ratio')]:
 add(id,4,name,'Investigate failures after overall performance',formula,unit,'Selected failure-source cohort',BETA,'unit_id, evaluator layer, criterion, result, explicit reasons',num,den,limit='AI, Human and Lead layers remain separate. Confirmed investigations are unavailable without an explicit source field.',keys=[name])
for id,name,formula,keys in [('FI-V01','Failure reasons','Distinct linked failed pair IDs per explicit issue code; tags can overlap',['review_failreasons']),('FI-V02','Affected topics','Distinct linked failed pairs grouped by topic',['review_failtopics']),('FI-V03','Affected AI Functions','Distinct linked failed pairs grouped by assigned function',['review_failagents']),('FI-V04','Failed checks by evaluation measure','Selected-reason failed applicable checks / all compatible valid checks for each measure',['Failed checks by evaluation measure'])]:
 add(id,4,name,'Find actionable failure evidence',formula,'pairs or checks as labelled','Selected source, date, function, criterion and topic cohort',BETA,'explicit issue tags, unit ID, source layer, topic, function, criterion',limit='Configurable issue dictionary; source reconciliation pending. No reason counts are extrapolated from historical report examples.',keys=keys)
for id,name,formula,unit in [('SO-K01','Availability','Existing illustrative calendar availability mean','%'),('SO-K02','API error rate','Existing illustrative calendar error mean','%'),('SO-K03','P95 latency','95th percentile of synthetic request durations','seconds'),('SO-K04','Total tokens','SUM input + output tokens','tokens'),('SO-K05','Estimated cost','SUM token quantities × explicitly assumed unit costs','USD'),('SO-V01','Technical latency','P50/P95/mean of synthetic durations in each selected period','seconds'),('SO-V02','Token usage','SUM input/output tokens by selected calendar period','tokens'),('SO-V03','Service alerts','SUM illustrative severity counts','alerts')]:
 add(id,4,name,'Inspect service reliability and resource needs',formula,unit,'Separate synthetic service-operation records','Synthetic operational fixture','timestamp, duration, availability, API flags, tokens, cost assumptions',limit='No production uptime, API, incident or billing feed. Separate from Beta evaluation results.',target='Illustrative service references only; not approved targets',keys=[{'SO-V01':'latency','SO-V02':'tokens','SO-V03':'alerts'}.get(id,name)])
for page,prefix in [(2,'PN'),(3,'PF'),(7,'AA'),(4,'FI')]:
 add(prefix+'-E01',page,'Actual Questions and Responses','Inspect source-linked evidence','Use exact selected IDs to retrieve original question/response and independent source fields','pairs / cases','Same compatible selected source records',LOG if page in [2,3] else BETA,'question ID, conversation ID, question, response, source, relevant flags/results',limit='Long text is accessible in native drillthrough. No unrelated-source join or text-only deduplication.',keys=['Actual Questions and Responses'] if page==7 else [])

for row in ROWS:
 if row['Visual ID'] in ['PR-F01','PR-F03']:
  row['Current limitation']+=' When no page-view records exist, a zero requires explicit coverage confirmation; otherwise the feature measure is unavailable.'

# Ratio contracts remain explicit even when a visual also displays raw counts.
RATIO_FIELDS={
 'AA-K04':('Explicit fallback=Yes pairs','Selected pairs with a recorded Yes/No fallback flag'),
 'AA-V01':('Pairs in one exclusive primary category','All selected pairs, including undetermined'),
 'AA-V03':('Explicit trigger=Yes pairs','All selected pairs, only when all trigger flags are recorded; otherwise share unavailable'),
 'AA-V04':('Explicit potential-gap candidate pairs','All selected pairs, only when all candidate flags are recorded; otherwise share unavailable'),
 'EP-V02':('Passed applicable criterion checks','Valid applicable Pass+Fail checks'),
 'EP-V03':('Passed checks in function and criterion','Valid applicable checks for the same function and criterion'),
 'FI-V04':('Selected-reason failed checks in criterion','All compatible valid checks in that criterion, before reason selection'),
 'PF-V02':('Distinct linked negative-feedback cases for each reason','All selected compatible negative-feedback case IDs; reasons can overlap'),
}
for row in ROWS:
 if row['Visual ID'] in RATIO_FIELDS:row['Numerator'],row['Denominator']=RATIO_FIELDS[row['Visual ID']]


def metric_table():return pd.DataFrame([{k:v for k,v in row.items() if not k.startswith('_')} for row in ROWS])
def find(key):
 matches=[r for r in ROWS if key==r['Visual ID'] or key==r['Metric / visual'] or key in r['_keys']]
 return matches[0] if matches else None

def help_text(key):
 from src.presentation_help import text
 return text(key)


def ga_table():
 rows=[]
 for r in ROWS:
  if r['_page'] not in [0,1,3]:continue
  isga='GA-shaped' in r['Data source']
  rows.append({'Visual ID':r['Visual ID'],'Page':r['Page'],'Business question':r['Business purpose'],'Desired metric':r['Metric / visual'],'Current GA report':report_for(r) if isga else 'Not a GA-based metric','Available fields':('Specified / required, not verified in current report: '+r['Required source fields']) if isga else r['Required source fields'],'Calculation':r['Calculation formula'],'Unit':r['Unit'],'Mapping status':'Pending validation' if isga else 'Not a GA-based metric','Additional data':r['Additional data requirement'],'Limitation':r['Current limitation'],'Additional analytical value':value_beyond_ga(r),'Clarification for Jason':'Confirm event semantics, IDs, denominator, report scope and SIT/Production parity' if isga else 'Confirm backend source key and lineage','Source evidence':'Tracking specification / available user guide; original report missing' if isga else 'Synthetic backend fixture','Validation status':'Pending original source validation'})
 return pd.DataFrame(rows)


def report_for(row):
 id=row['Visual ID']
 if id.startswith('PR-F') or id=='PR-D01':name='Pages and Screens'
 elif id=='PR-V03':name='Page Views with hourly timestamps (aggregate report insufficient)'
 elif id=='PR-V05':name='Custom Resource Clicks report / event export (not Quick Replies)'
 elif id=='PR-V06':name='CTA Clicks plus resource/child selection events'
 elif id=='PR-K05':name='Engagement Time with explicit session denominator'
 elif id=='PR-V01':name='Dashboard Overview / Page Views / Engagement Time / CTA Clicks, selected unit only'
 elif id.startswith('PR-'):name='Dashboard Overview / New and Returning Users definitions'
 elif id=='UJ-V04':name='Quick Replies plus compatible typed-message event export'
 elif id.startswith('UJ-'):name='Chat Sessions Started / CTA Clicks with entry-point and linked ordered event data'
 else:name='Custom Feedback submission report / event export; Feedback page views insufficient'
 return name+' — original current report pending'

def value_beyond_ga(row):
 id=row['Visual ID']
 if id.startswith('PR-F') or id=='PR-D01':return 'Provisional business-function grouping and original-page inspection; correct distinct-user and weighted-duration aggregation'
 if id.startswith('UJ-'):return 'Sequential linked entry/session analysis; separate button clicks from started conversations and delivery; no backend-log join assumed'
 if id.startswith('PF-'):return 'Separate GA submissions from case-linked overlapping reasons; original question/response investigation only within the backend source'
 return row['Business purpose']+'; explicit scope, denominator and source-validation limits beyond a copied GA chart'
