"""Business explanations, separate from the unchanged technical metric dictionary."""
import hashlib
import re
import streamlit as st

EXPLANATIONS={
'PR-K01':"This counts each recorded portal user once during the selected period, even if they visit several times. It helps show the portal's reach. The demonstration uses anonymous mock users, which are not verified counts of individual parents.",
'PR-K02':"This counts users who have a first login recorded during the selected period. Each user is counted once. A recorded first login is not necessarily the same as Google Analytics' definition of a new user.",
'PR-K03':"Returning Users counts distinct people with a later synthetic session. First Login Recorded and Returning Users can overlap: someone may first log in and return within the same reporting period. The mock returning rule awaits business confirmation.",
'PR-K04':"This counts recorded visits to portal pages during the selected period. A person can generate several page views. Visiting a page does not confirm that a task, such as completing a questionnaire, was finished.",
'PR-K05':"This shows recorded engagement time per session. It describes duration; a comparable duration target is unconfirmed, and longer is not automatically better.",
'PR-K06':"This shows engaged sessions as a share of selected sessions. The 51% external reference is for context; actual GA session fields remain unverified.",
'OPS-VITAL-LCP':"Largest Contentful Paint measures how quickly the main page content appears to a real user. Google recommends 2.5 seconds or less at the 75th percentile of page loads, assessed separately for mobile and desktop. This is a future measurement requirement because the prototype has no LCP data; it does not describe AI response time.",
'OPS-VITAL-INP':"Interaction to Next Paint measures how promptly a page responds after a user interacts with it. Google recommends 200 milliseconds or less at the 75th percentile, assessed separately for mobile and desktop. This is a future measurement requirement because the prototype has no INP data; it does not describe API response time.",
'PR-V01':"Choose one actual portal metric at a time. The orange dashed line uses a matching period-level illustrative count, the provisional 51% external engagement-rate reference, or a proposed duration reference. None is an approved portal target. Distinct users are recalculated within each day, week or month; Active PP Users are not GA4 Active Users.",
'PR-F01':"Compare distinct parents by feature, or switch to event counts and original measures. User type uses synthetic first-time or returning sessions. Home and default landing views are passive; mandatory transactions are separate. The proposed qualifying feature list can be adjusted in Measures. The rate is distinct returning users with a selected non-mandatory feature activity during a return visit / all distinct returning users in the period. Classification and returning rules await confirmation.",
'PR-F02':"This compares active users with a recorded page view of each feature. Each user is counted once within the grouped feature, even if they visit several of its pages. The active-user flag and page coverage still require GA validation.",
'PR-F03':"This shows feature page views divided by active users who viewed that feature. The user count is recalculated across its pages rather than summed. Production active-user and page-coverage rules still require validation.",
'PR-F04':"This shows feature engagement time for its page-view cohort divided by active users in that cohort. It compares time spent without averaging page-level averages. Production duration and active-user rules still require validation.",
'PR-V03':"This shows which days and hours have the most recorded page views. Darker cells indicate more views, and selecting a cell filters compatible portal records. Times are displayed in Singapore time; the original GA source still needs to confirm that hourly detail is available.",
'PR-V04':"Scroll Depth by Page shows eligible page views reaching the tracked threshold divided by eligible page views with valid scroll measurement. Each view counts once even if multiple scroll events occur. The current depths are deterministic synthetic examples; production tracking and eligible pages await confirmation. Scrolling does not prove reading or understanding.",
'PR-V05':"This shows which content pillars receive the most clicks on resource cards. It helps identify interest in health information and supporting resources. Suggested-reply clicks are a different measure, and the required resource-click details still need confirmation in GA.",
'PR-V06':"This supporting analysis shows how often users clicked recorded portal actions, such as opening resources or selecting a questionnaire button. It preserves the original action analysis without confusing clicks with engagement time. Successful task completion still requires separate confirmation data.",
'PR-D01':"This lets users inspect the original page names behind Portal Feature Usage. Business groupings are provisional, and system pages are included unless an explicit inclusion option is selected. User counts and engagement averages are recalculated from the underlying records rather than added across pages.",
'UJ-K01':"This counts sessions with a recorded opening of iSprout AI. It helps show how often users reach the chatbot. Sessions are identified from the available user and session information, which still requires validation for production reporting.",
'UJ-K02':"This counts AI-entry sessions with at least one later Quick Reply or Free Text question event. One session is counted once; delivery remains unverified.",
'UJ-K03':"This divides AI-entry sessions with a later question event by all eligible AI-entry sessions. It is a session rate, separate from the user-level funnel conversion.",
'UJ-K04':"This counts recorded user-message events from Quick Reply and Free Text. It is a question-submission proxy until message IDs and successful delivery are validated.",
'UJ-K05':"This shows the average number of questions per conversation in the separate logs. External chatbot figures are context only because the conversation units are not yet comparable.",
'UJ-K06':"This shows users with at least one later recorded question event divided by users who opened iSprout AI. The 80% target is proposed and awaits approval; delivery remains unverified.",
'PF-K06':"Thumbs-Up Rate is Thumbs Up divided by all submitted ratings (Thumbs Up + Thumbs Down). Unrated responses are excluded. Total Ratings shows this denominator; the 90% target is proposed.",
'UJ-V01':"This chart measures unique users within the selected reporting period, from visiting the portal to opening iSprout AI and asking at least one question. Each user is counted once at each stage. The same user may be counted once in each month when months are viewed separately, but only once across the combined period.\n\nThe 80% design target applies to the percentage of users who ask at least one question after opening AI. Question events are currently used as a proxy for successful submissions.",
'UJ-V02':"Unlike the User Journey funnel, this chart measures sessions rather than unique users. It shows how often users access iSprout AI through each entry point and how many of those sessions involve at least one recorded question event.\n\nThe same user may generate multiple sessions. Each session is attributed to its first recorded AI entry point. This helps us understand engagement frequency and the effectiveness of different entry points.",
'UJ-V03':"This compares AI-entry sessions with recorded question events over time. Both lines are counts, but one session may contain several questions. Their difference is not a drop-off measure; delivery remains unverified.",
'UJ-V04':"This compares general Quick Reply and Free Text question events. It does not measure Health Plan or Lifestyle Prescription follow-up completion; those require a separate linked event and eligible cohort. Unknown input types stay separate, and submission delivery needs validation.",
'UJ-V05':"This groups backend conversations by one, two to three, or four or more questions. It shows conversation depth, but longer conversations do not necessarily mean a better experience. Production conversation boundaries still require validation.",
'PN-K01':"Questions Available for Topic Analysis counts dated backend question records with a topic in the selected period. The full mock range has 101 records, separate from the 116 GA question events on Page 2. There is no verified case-level join between them.",
'PN-K02':"This counts recurring-question groups in the historical grouping file, after any topic selection. It helps show the range of repeated needs. These groups have no source dates, so the reporting-date filter cannot restrict their historical counts.",
'PN-K03':"This adds the recorded similar-question memberships across historical groups. It helps indicate the scale of recurring needs. A question may belong to more than one group, so this is not a count of unique questions or a selected-period total.",
'PN-V01':"This shows the topics parents ask about most often during the selected period. It helps identify their main concerns and where additional information or support may be useful. Topic definitions still require validation against the original questions.",
'PN-V02':"This shows the five largest recurring-question groups in the historical grouping file. It helps reveal specific needs behind broad topic totals. The group counts have no source dates; selecting a group opens its linked question records within the reporting dates, where those records exist.",
'PN-V03':"This shows how question volume changes over time for the selected topic or the three most common topics. It helps identify changes in parent needs. Unlike the historical recurring-group counts, these dated question records respond to the reporting period.",
'PF-K01':"This counts recorded feedback submissions during the selected period, including positive, negative, general and any unclassified feedback. A visit to the Feedback page is not counted as a submission. The production submission tracking still needs confirmation.",
'PF-K02':"This counts feedback submissions labelled positive during the selected period. It helps show favourable parent feedback. These GA submission totals are separate from the case records used to investigate individual responses.",
'PF-K03':"This counts feedback submissions labelled negative during the selected period. It helps show the volume of dissatisfaction. It does not identify which individual AI responses caused that feedback unless a valid link is available.",
'PF-K05':"This divides negative ratings by positive plus negative ratings. General feedback is excluded, matching Positive Rating Rate. This proposed denominator awaits business approval.",
'PF-V01':"This compares the number of positive, negative, general and any unclassified feedback submissions. It helps describe the mix of parent feedback. These totals come from portal analytics and are not automatically linked to the separate investigation cases.",
'PF-V02':"This highlights the reasons recorded in negative-feedback cases. It helps the team prioritise improvements based on the issues users experience. One case may contain several reasons, so percentages can overlap; these cases are separate from GA submission totals.",
'PF-V03':"This shows which topics are associated with the recorded reasons for negative feedback. It helps focus investigation on specific types of parent questions. Selecting a topic filters linked case evidence without changing unrelated GA feedback totals.",
'AA-K01':"This counts the selected question-and-response pairs, with each pair counted once. It describes individual exchanges rather than whole conversations. The final reporting unit still needs business confirmation.",
'AA-K02':"This counts the conversations represented by the selected question-and-response pairs. Several questions in one conversation still count as one conversation. Conversation identifiers and boundaries require validation against the original records.",
'AA-K03':"This counts questions explicitly tagged Answered. Other Unanswered is confirmed unanswered for another reason, while Pending Review has no settled answer outcome.",
'AA-K04':"This shows pairs with a recorded fallback signal, alongside the number with a known fallback classification. Fallback describes alternative handling and does not by itself confirm a standard response, a failure or missing knowledge. It can overlap with other answer outcomes, and the production signal definition still needs validation.",
'AA-V01':"Each selected question has one of five response outcomes: Answered, Possible Knowledge Gap, Safety / Scope Decline, Other Unanswered or Pending Review. Other Unanswered is confirmed unanswered for another reason; Pending Review is still undecided. Guardrail and fallback signals are counted separately.",
'AA-V02':"This shows the five response outcomes for each topic. Topic totals match the questions used in the guardrail and possible-gap tabs. A possible knowledge gap still needs review before it can be confirmed.",
'AA-V03':"For each topic, Total Questions counts all selected questions. Questions Triggering Guardrails counts those marked Yes for a safety or scope rule. Guardrail Trigger Rate is the triggered count divided by Total Questions. For example, 6 triggered questions out of 12 gives 50%. A trigger does not necessarily mean the AI refused to answer or failed a Safety evaluation.",
'AA-V04':"For each topic, Total Questions counts all selected questions. Possible Knowledge Gaps counts those tagged as candidates, matching the Possible Knowledge Gap outcome. Possible Knowledge Gap Rate divides the candidate count by Total Questions; it is N/A if any required status is missing.",
'AA-D01':"This helps inspect fallback, unsuccessful-answer and topic-coding signals from the separate conversation logs. These signals identify cases for investigation, not confirmed knowledge gaps. The log dates and question identifiers are independent of the evaluation examples.",
'EP-K01':"Total Questions counts every selected question once within the reporting dates and filters. It includes questions with incomplete assessments.",
'EP-K02':"Questions Assessed counts questions with valid LLM Judge results for Accuracy, Quality and Safety. A question with any missing result remains in Total Questions but is not yet assessed.",
'EP-K03':"Assessment Coverage is Questions Assessed divided by Total Questions. A partly checked question remains in Total Questions but is not yet assessed.",
'EP-K04':"Questions Failed counts assessed questions with at least one Accuracy, Quality or Safety result marked Fail. Each question counts once, even if several measures fail.",
'EP-K05':"Failure Rate is Questions Failed divided by Questions Assessed. The same question-level definition appears on Evaluation Performance and Failure Investigation.",
'EP-V01':"This shows Accuracy, Quality and Safety pass rates over time. Each period uses questions with all three valid LLM Judge results, so the three measures share one denominator. The 80%, 80% and 98% lines are internal targets applied to this synthetic design, not approved production standards.",
'EP-V02':"The summary above each trend shows the selected period's Questions Passed divided by Questions Assessed, alongside the internal target. All three measures use the same fully assessed question denominator.",
'EP-V03':"This compares Accuracy, Quality and Safety for each AI Function. Within a function, all three percentages use the same fully assessed question count, with passed and assessed counts shown together.",
'EP-D01':"This compares two independently selected reporting periods using the same evaluation source and rules. Rates are recalculated from passed and valid checks for comparable function-and-measure combinations. A change over time does not by itself prove that a refinement caused an improvement; failed cases remain available for inspection.",
'FI-K01':"Questions Assessed counts questions with valid Accuracy, Quality and Safety results from the LLM Judge. It matches the Evaluation Performance tab for the same selected questions.",
'FI-K02':"Questions Failed counts assessed questions with at least one Accuracy, Quality or Safety Fail result. Each question counts once, including when more than one measure fails.",
'FI-K03':"Failure Rate is Questions Failed divided by all fully assessed LLM Judge questions. A selected LLM Judge failure reason narrows failed questions, while the assessed denominator stays unchanged. Human and Lead findings remain separate.",
'FI-V01':"This shows common recorded reasons why responses failed the selected assessment source. It helps prioritise recurring issues and filters the linked charts and case records when a reason is selected. One response may have several reasons, and these synthetic categories are not confirmed historical causes.",
'FI-V02':"This shows the topics linked to failed responses in the current source and selection. It helps identify areas needing closer investigation. Each question is counted once within its topic, and its original response remains available below.",
'FI-V03':"This shows which AI functions are linked to the selected failed responses. It helps direct investigation to the relevant part of the system. Case counts should be interpreted alongside each function's evaluated volume and are not counts of unique conversations.",
'FI-V04':"Each measure shows Questions Failed divided by the same Questions Assessed count used in Evaluation Performance. A failure-reason selection filters linked case evidence but does not reduce this table's denominator or change its overall measure rates.",
'SO-K01':"This shows the average illustrative daily service availability in the selected period. It helps demonstrate reliability reporting, rather than provide a production uptime measurement. The displayed service objective is proposed and still needs approval.",
'SO-K02':"This shows the average illustrative daily API error rate in the selected period. It helps demonstrate how service errors could be monitored. The example is not a verified request-weighted production rate, and the reference value is not approved.",
'SO-K03':"This shows the response time within which 95% of the selected example requests finish. It highlights slower experiences that an average can obscure. The two-second reference is illustrative and requires workload-specific approval.",
'SO-K04':"This adds the example input and output tokens used in the selected period. It helps demonstrate how AI resource consumption could be monitored. These are synthetic quantities, not production usage or billing records.",
'SO-K05':"This estimates cost by applying assumed token prices to the example usage. It helps illustrate the relationship between resource consumption and cost. It is not an invoice, and actual prices and billing scope still require confirmation.",
'SO-V01':"This compares average, median and slower-end response times over the selected periods. It helps identify changes in service responsiveness that may affect users. The orange two-second line is an illustrative slower-end service objective, not a published universal standard or an approved local target.",
'SO-V02':"This shows example input and output token usage over time. It helps distinguish the resources used to process questions from those used to generate responses. Production usage and billing feeds are not connected.",
'SO-V03':"This compares illustrative warning and critical-alert counts. It helps demonstrate how operational issues could be prioritised. The alerts are examples and do not describe real incidents or confirmed production failures.",
'PN-E01':"This lists the original example questions and responses behind the current topic or recurring-group selection. It helps users check the wording rather than infer a need from a chart alone. Question dates apply to these records, while the historical recurring-group totals remain undated; open case details to read the full text.",
'PF-E01':"This lists the negative-feedback cases linked to the selected topic or reason. It helps users inspect the original question, response and reported issue. These backend cases are separate from GA submission totals; open case details to read the complete text.",
'AA-E01':"This lists question-and-response pairs linked to the selected outcome, safety trigger or possible information gap. It helps verify how each example was handled while keeping conversation and pair counts distinct. Open a case to read the complete text and inspect independent signals; these are synthetic examples.",
'FI-E01':"This lists failed questions linked to the selected function, measure, source and issue category. Top rates use fully assessed LLM Judge questions; selecting a Judge reason narrows failed cases but keeps the assessed denominator. Human and Lead findings remain separate. Open a case for the full question and response.",
}
# KPI popovers keep the definition and the most important qualifier in two sentences.
# Full calculation and validation detail remains in the Metric Dictionary.
for _key,_explanation in list(EXPLANATIONS.items()):
 if re.fullmatch(r'[A-Z]+-K\d\d',_key):
  _sentences=re.split(r'(?<=[.!?])\s+(?=[A-Z])',_explanation)
  if len(_sentences)>2:EXPLANATIONS[_key]=_sentences[0]+' '+_sentences[-1]
EXPLANATIONS.update({
 'PR-V01':'The trend shows one actual measure at a time with its own orange expected or reference line. Count lines are independent synthetic period-level assumptions. Engagement Rate uses a provisional 51% external GA4 median; duration lines are proposed design references. The active-user rule awaits approval and is not GA4 Active Users.',
 'PR-V03':'Identify peak usage periods to support parent engagement, system capacity planning and operational support scheduling. This can help time notifications, reminders and EDMs.',
 'UJ-V05':'Shows how many questions parents ask within a conversation. Longer conversations may indicate stronger engagement or difficulty obtaining a satisfactory answer. Interpret this alongside parent feedback and response outcomes.',
 'PF-K01':'Total Ratings counts submitted Thumbs Up and Thumbs Down ratings only. Unrated items are not counted; the production rating unit still needs validation.',
 'PF-K02':'Positive Ratings counts submitted Thumbs Up ratings in the selected period.',
 'PF-K03':'Negative Ratings counts submitted Thumbs Down ratings in the selected period.',
 'PF-K05':'Negative Rating Rate is Negative Ratings divided by all submitted Thumbs Up and Thumbs Down ratings. With no ratings, the rate is N/A.',
 'PF-K06':'Thumbs-Up Rate is Thumbs Up / (Thumbs Up + Thumbs Down). Total Ratings is the denominator; unrated responses are excluded. The 90% target is proposed; with no ratings, the rate is N/A.',
 'PF-V01':'This shows submitted Thumbs Up and Thumbs Down ratings. A missing rating is not interpreted as positive or negative.',
 'PF-V02':'These are potential reasons identified through separate synthetic analysis, not reason tags submitted by parents. Linked cases remain available for investigation; categories may overlap.',
 'PF-V03':'This shows topics linked to potential reasons from separate synthetic case analysis. It does not imply a case-level join to GA rating totals.',
 'AA-V01':'Each selected question is assigned one review outcome: Fully Answered, Potential Knowledge Gap, Safety or Scope Restriction, Other Unanswered Questions, or Pending Review. A generated response alone does not prove an answer was complete; guardrail and fallback signals are separate.',
 'AA-V03':'This view shows questions and conversations affected by guardrail triggers. Question and conversation rates use their own denominators; a conversation counts once even with several triggers. A trigger is not necessarily a refusal or a Safety failure, and no target is approved.',
 'AA-V04':'Potential knowledge gaps need review. They may reflect missing content, insufficient information, retrieval issues or incorrect use of existing information. Unanswered questions are not automatically confirmed gaps.',
 'EP-V01':'Each chart shows the selected period’s question-weighted pass rate for one measure and its Internal Evaluation Target: Accuracy 80%, Quality 80%, Safety 98%. Red points are below target. These are not industry benchmarks or approved production SLAs.',
 'EP-V02':'Each measure uses Questions Passed / Questions Assessed. All three share the same fully assessed question denominator; targets are 80%, 80% and 98% under the current business-review requirement.',
 'SO-V02':'The token-cost view compares illustrative estimated actual cost with an illustrative internal projection in the same USD reporting periods. Cost variance is actual minus projected; no approved budget or billing feed is connected. Review cost together with AI quality and safety.',
})

CONTROLS={
'Dates':"Choose any start and end date within the available example calendar. Relevant dated records respond to this range; undated historical question groups keep their stated coverage. Dates use the source's UTC calendar.",
'Granularity':"Choose Day, Week or Month to group the selected reporting period. Counts are recalculated within each period, and evaluation rates use the passed and valid checks in that period. Missing results are not treated as zero performance.",
'Function':"Select the AI function to examine its questions and evaluation results. In this synthetic design, every assessed question has Accuracy, Quality and Safety results. The same selection follows compatible charts and case records.",
'Topic':"Choose a topic to focus compatible charts and question records on that parent need. Separate data sources are not linked merely because their topic labels look similar. Clear filters restores the full selection.",
 'Measure':"Choose Accuracy, Quality or Safety to focus the trend and linked failure evidence. In this synthetic design, each assessed question has all three results. A missing result keeps the question out of Questions Assessed; it is never treated as a failure or a zero rate.",
'Outcome':"Choose one of the five response outcomes to inspect its questions and responses. Pending Review means the answer outcome is still undecided; guardrail and fallback signals are separate.",
'Finding source':"Choose AI checks, manual marking or Lead calibration to inspect those findings separately. AI checks come from the automated response evaluator, also called the LLM Judge. These sources are not automatically treated as final confirmed causes. Confirmed investigation remains unavailable without explicit reviewed evidence.",
'Feature metric':"Choose a measure to compare portal features from a different perspective. The bar values, ranking, unit and explanation update together while the reporting filters stay in place. Active-user flags are illustrative, and unavailable data are not treated as zero.",
'Trend metric':"Choose one actual measure and its matching expected or reference line. Counts, rates and durations retain their own units. Every orange line is illustrative or provisional; none is an approved portal target.",
'Activity measure':"Choose sessions that opened iSprout AI or send-button events to follow over time. The two measures describe different actions. A send-button event is not confirmation of successful message delivery.",
'Grouping':"Group pages by a proposed business function or inspect their original names. Business-function assignments still require confirmation. Users are counted once within each group rather than added across individual pages.",
'Page inclusion':"Choose whether to include all pages, business pages or system and access pages. System pages are included by default and are not silently removed. Unusual time recorded on timeout or logout pages requires investigation before interpreting it as meaningful engagement.",
'Example dataset':"Choose the short reporting example or the longer example used to demonstrate trends. Both contain fictional records, and changing the source resets the initial reporting range to include its available dates. Neither option contains historical parent conversations.",
'Stage':"Choose an available service stage within the selected example dataset. Stages are kept separate unless All is selected. The stage labels are illustrative and do not establish comparability between real reporting periods.",
'Target':"Adjust this reference for design review if needed. The starting references are 80% for Accuracy and Quality and 98% for Safety. Changing a prototype setting does not approve a production target or alter assessment results.",
'Failure category':"Choose any recorded issue category, including categories outside the six shown in the chart. Only cases explicitly linked to that reason are selected. Reasons may overlap, and suspected findings are not automatically confirmed causes.",
'Dictionary':"Choose a metric or visual to see its detailed calculation, counting rules, source requirements and limitations. These technical definitions are kept separate from the short presentation explanations. Original source validation remains pending where stated.",
'Log signal':"Choose a content-check signal from the separate conversation logs. A flagged question is a candidate for investigation, not proof of missing content. These records use their own dates and identifiers rather than the evaluation population.",
'Compare dates':"Choose an independent date range for this comparison period. The comparison keeps the same evaluation source and rules, and recalculates rates from valid checks. Different populations or other changes may still explain a difference in performance.",
'Clear filters':"Restore the default reporting period and selections for this page. The underlying example records and calculation rules are unchanged.",
'GA assessment':"This assessment explains which GA reports and source details are needed for each visual. A tracking specification describes intended events but does not prove that the data are available in current SIT or Production reports. Original exports are still required before any mapping can be confirmed.",
'Original events':"These are the original example portal event records behind the current selection. They support inspection of dates, pages and recorded actions. They are not joined to independent conversation logs or evaluation cases.",
'Pillar':"Choose a content pillar to focus the compatible resource and portal records. Resource clicks remain separate from suggested replies. The production pillar tagging still needs confirmation.",
}
ALIASES={
'Users with a First Login Recorded':'PR-K02','First and Returning Users':'PR-V04',
'GA4 Engagement Rate':'PR-K06','Engagement Rate':'PR-K06','Positive rating rate':'PF-K06',
'Sessions That Opened iSprout AI':'UJ-K01','Sessions With at Least One Question':'UJ-K02','Entry-to-Question Rate':'UJ-K03','Total Questions Asked':'UJ-K04','Average Questions per Conversation':'UJ-K05',
'Negative Rating Rate':'PF-K05','Positive Rating Rate':'PF-K06','Total Questions':'EP-K01','Questions Assessed':'EP-K02','Assessment Coverage':'EP-K03','Questions Failed':'EP-K04','Failure Rate':'EP-K05',
'Negative Feedback Rate':'PF-K05','Positive Feedback Rate':'PF-K06',
'Questions / conversation · logs':'UJ-K05',
'Fallback Signals Recorded':'AA-K04','How questions were handled':'AA-V01','How guardrail cases were handled':'AA-V01','How potential gap cases were handled':'AA-V01',
'Actual Questions and Responses':'AA-E01','log_checks':'AA-D01','Topics with safety or information signals':'AA-V03','Conversation Depth':'UJ-V05','How Users Engage':'UJ-V04',
'Questions / conversation · logs':'UJ-K05',

}

EXPLANATIONS.update({
 'PR-K07':'Active PP Users counts each Parent Portal user once if they asked a question, clicked a resource, selected a child or used a feature action. This definition is proposed.',
 'PR-F05':'Among returning users, this share counts those who viewed or used a qualifying feature beyond mandatory tasks during a return session.',
 'PR-F06':'This is the share of eligible parents who used Wellbeing Snapshot at least once in the same period. Repeat interactions count once per parent.',
 'UJ-K07':'Chat Initiation Rate measures how many active Parent Portal users went on to ask a question. Opening the chat alone does not count.',
 'UJ-K08':'Chat Opening Rate is the share of active Parent Portal users who opened the AI chat in the selected period, including those who did not send a question.',
})
from src.master_catalog import ROWS, REVIEW_HELP
for item in ROWS:
 if item['Visual ID'][:3] in ('GR-','KG-','HR-'):
  EXPLANATIONS[item['Visual ID']]=REVIEW_HELP[item['Metric / visual']]
for retired_id in list(EXPLANATIONS):
 if retired_id.startswith(('AA-K','AA-V')):del EXPLANATIONS[retired_id]

def text(key):
 if key in CONTROLS:return CONTROLS[key]
 from src.master_catalog import find
 id=ALIASES.get(key,key);row=find(id)
 return EXPLANATIONS.get(row['Visual ID'] if row else id)

CONTROL_TITLES={'Dates':'Reporting dates (source UTC)','Granularity':'Time granularity','Function':'AI Function','Measure':'Evaluation measure','Outcome':'How the question was handled','Finding source':'Assessment Source','Feature metric':'Measure','Trend metric':'Trend metric','Grouping':'Feature grouping','Example dataset':'Example dataset','Stage':'Service stage','Target':'Evaluation target','Dictionary':'Metric or visual','Log signal':'Content-check signal','Compare dates':'Comparison reporting dates','Pillar':'Content pillar'}
def control(key):
 explanation=text(key)
 return '**'+CONTROL_TITLES.get(key,key)+'**\n\n'+explanation if explanation else None

def title(label,key=None,description=None):
 """Native click-to-open information button; Power BI info-button/bookmark analogue."""
 explanation=text(key or label) or description
 if not explanation:raise ValueError('Missing business explanation: '+str(key or label))
 identity=hashlib.sha256((label+'|'+str(key)).encode()).hexdigest()[:14]
 with st.container(key='info_heading_'+identity):
  a,b=st.columns([20,1],vertical_alignment='center',gap=None)
  a.markdown('**'+label+'**')
  with b:
   with st.popover('ⓘ',key='info_'+identity):
    st.markdown('### '+label)
    st.write(explanation)
    st.caption('Dashboard values use illustrative records; see the Metric Dictionary for calculation and source details.')
