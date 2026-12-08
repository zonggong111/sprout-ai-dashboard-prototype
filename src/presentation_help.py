"""Business explanations, separate from the unchanged technical metric dictionary."""
import hashlib
import re
import streamlit as st

EXPLANATIONS={
'PR-K01':"This counts each recorded portal user once during the selected period, even if they visit several times. It helps show the portal's reach. The demonstration uses anonymous mock users, which are not verified counts of individual parents.",
'PR-K02':"This counts users who have a first login recorded during the selected period. Each user is counted once. A recorded first login is not necessarily the same as Google Analytics' definition of a new user.",
'PR-K03':"This counts mock users who had a later portal session after an earlier one in the synthetic record history. It helps show repeat use without treating first-time and returning users as opposite halves of a total. Actual returning-user identification and monthly comparability still require GA validation.",
'PR-K04':"This counts recorded visits to portal pages during the selected period. A person can generate several page views. Visiting a page does not confirm that a task, such as completing a questionnaire, was finished.",
'PR-K05':"This shows recorded engagement time per session. It describes duration; a comparable duration target is unconfirmed, and longer is not automatically better.",
'PR-K06':"This shows engaged sessions as a share of selected sessions. The 51% external reference is for context; actual GA session fields remain unverified.",
'OPS-VITAL-LCP':"Largest Contentful Paint measures how quickly the main page content appears to a real user. Google recommends 2.5 seconds or less at the 75th percentile of page loads, assessed separately for mobile and desktop. This is a future measurement requirement because the prototype has no LCP data; it does not describe AI response time.",
'OPS-VITAL-INP':"Interaction to Next Paint measures how promptly a page responds after a user interacts with it. Google recommends 200 milliseconds or less at the 75th percentile, assessed separately for mobile and desktop. This is a future measurement requirement because the prototype has no INP data; it does not describe API response time.",
'PR-V01':"This shows how the selected usage measure changes by day, week or month. Choose one measure at a time so that counts and engagement duration are not mixed on the same scale. Active-user classifications are illustrative, and periods without compatible records remain unavailable rather than being filled with zero.",
'PR-F01':"This compares how often pages within each portal feature were viewed. It helps identify features that attract attention, although a page view does not prove an action was completed. Feature groupings are provisional; original page names and inclusion rules are available in Portal details.",
'PR-F02':"This compares active users with a recorded page view of each feature. Each user is counted once within the grouped feature, even if they visit several of its pages. The active-user flag and page coverage still require GA validation.",
'PR-F03':"This shows feature page views divided by active users who viewed that feature. The user count is recalculated across its pages rather than summed. Production active-user and page-coverage rules still require validation.",
'PR-F04':"This shows feature engagement time for its page-view cohort divided by active users in that cohort. It compares time spent without averaging page-level averages. Production duration and active-user rules still require validation.",
'PR-V03':"This shows which days and hours have the most recorded page views. Darker cells indicate more views, and selecting a cell filters compatible portal records. Times are displayed in Singapore time; the original GA source still needs to confirm that hourly detail is available.",
'PR-V04':"This compares users with a recorded first login and users with a later mock portal session after an earlier one. The groups can overlap and are counted independently, so the bars are not parts of a 100% total. The UPAL study's 44% monthly repeat-chatbot figure is research context only; this portal view is not directly comparable.",
'PR-V05':"This shows which content pillars receive the most clicks on resource cards. It helps identify interest in health information and supporting resources. Suggested-reply clicks are a different measure, and the required resource-click details still need confirmation in GA.",
'PR-V06':"This supporting analysis shows how often users clicked recorded portal actions, such as opening resources or selecting a questionnaire button. It preserves the original action analysis without confusing clicks with engagement time. Successful task completion still requires separate confirmation data.",
'PR-D01':"This lets users inspect the original page names behind Portal Feature Usage. Business groupings are provisional, and system pages are included unless an explicit inclusion option is selected. User counts and engagement averages are recalculated from the underlying records rather than added across pages.",
'UJ-K01':"This counts sessions with a recorded opening of iSprout AI. It helps show how often users reach the chatbot. Sessions are identified from the available user and session information, which still requires validation for production reporting.",
'UJ-K02':"This counts AI-entry sessions with at least one later Quick Reply or Free Text question event. One session is counted once; delivery remains unverified.",
'UJ-K03':"This divides AI-entry sessions with a later question event by all eligible AI-entry sessions. It is a session rate, separate from the user-level funnel conversion.",
'UJ-K04':"This counts recorded user-message events from Quick Reply and Free Text. It is a question-submission proxy until message IDs and successful delivery are validated.",
'UJ-K05':"This shows the average number of questions per conversation in the separate logs. External chatbot figures are context only because the conversation units are not yet comparable.",
'UJ-K06':"This shows users with at least one later recorded question event divided by users who opened iSprout AI. The 80% target is proposed and awaits approval; delivery remains unverified.",
'PF-K06':"Positive rating rate is positive ratings divided by positive plus negative ratings; general feedback is excluded. The 90% value is a proposed internal target pending business confirmation, not an industry standard. A small PICU chatbot feasibility study reported 44 positive ratings among 46 rated responses (95.7%), which is contextual evidence rather than a universal target.",
'UJ-V01':"This chart measures unique users within the selected reporting period, from visiting the portal to opening iSprout AI and asking at least one question. Each user is counted once at each stage. The same user may be counted once in each month when months are viewed separately, but only once across the combined period.\n\nThe 80% design target applies to the percentage of users who ask at least one question after opening AI. Question events are currently used as a proxy for successful submissions.",
'UJ-V02':"Unlike the User Journey funnel, this chart measures sessions rather than unique users. It shows how often users access iSprout AI through each entry point and how many of those sessions involve at least one recorded question event.\n\nThe same user may generate multiple sessions. Each session is attributed to its first recorded AI entry point. This helps us understand engagement frequency and the effectiveness of different entry points.",
'UJ-V03':"This compares AI-entry sessions with recorded question events over time. Both lines are counts, but one session may contain several questions. Their difference is not a drop-off measure; delivery remains unverified.",
'UJ-V04':"This compares recorded Quick Reply and Free Text question events. Unknown input types remain separate instead of being assigned to either category. These events are a submission proxy pending backend validation.",
'UJ-V05':"This groups backend conversations by one, two to three, or four or more questions. It shows conversation depth, but longer conversations do not necessarily mean a better experience. Production conversation boundaries still require validation.",
'PN-K01':"This counts recorded questions within the selected dates and topic. Each question record is counted once, even when its wording resembles another question. It describes question volume, not the number of parents.",
'PN-K02':"This counts recurring-question groups in the historical grouping file, after any topic selection. It helps show the range of repeated needs. These groups have no source dates, so the reporting-date filter cannot restrict their historical counts.",
'PN-K03':"This adds the recorded similar-question memberships across historical groups. It helps indicate the scale of recurring needs. A question may belong to more than one group, so this is not a count of unique questions or a selected-period total.",
'PN-V01':"This shows the topics parents ask about most often during the selected period. It helps identify their main concerns and where additional information or support may be useful. Topic definitions still require validation against the original questions.",
'PN-V02':"This shows the five largest recurring-question groups in the historical grouping file. It helps reveal specific needs behind broad topic totals. The group counts have no source dates; selecting a group opens its linked question records within the reporting dates, where those records exist.",
'PN-V03':"This shows how question volume changes over time for the selected topic or the three most common topics. It helps identify changes in parent needs. Unlike the historical recurring-group counts, these dated question records respond to the reporting period.",
'PF-K01':"This counts recorded feedback submissions during the selected period, including positive, negative, general and any unclassified feedback. A visit to the Feedback page is not counted as a submission. The production submission tracking still needs confirmation.",
'PF-K02':"This counts feedback submissions labelled positive during the selected period. It helps show favourable parent feedback. These GA submission totals are separate from the case records used to investigate individual responses.",
'PF-K03':"This counts feedback submissions labelled negative during the selected period. It helps show the volume of dissatisfaction. It does not identify which individual AI responses caused that feedback unless a valid link is available.",
'PF-K04':"This counts submissions labelled general feedback rather than positive or negative. It preserves comments that are not a satisfaction rating. General submissions are included in the negative-submission share denominator.",
'PF-K05':"This divides negative ratings by positive plus negative ratings. General feedback is excluded, matching Positive Rating Rate. This proposed denominator awaits business approval.",
'PF-V01':"This compares the number of positive, negative, general and any unclassified feedback submissions. It helps describe the mix of parent feedback. These totals come from portal analytics and are not automatically linked to the separate investigation cases.",
'PF-V02':"This highlights the reasons recorded in negative-feedback cases. It helps the team prioritise improvements based on the issues users experience. One case may contain several reasons, so percentages can overlap; these cases are separate from GA submission totals.",
'PF-V03':"This shows which topics are associated with the recorded reasons for negative feedback. It helps focus investigation on specific types of parent questions. Selecting a topic filters linked case evidence without changing unrelated GA feedback totals.",
'AA-K01':"This counts the selected question-and-response pairs, with each pair counted once. It describes individual exchanges rather than whole conversations. The final reporting unit still needs business confirmation.",
'AA-K02':"This counts the conversations represented by the selected question-and-response pairs. Several questions in one conversation still count as one conversation. Conversation identifiers and boundaries require validation against the original Beta records.",
'AA-K03':"This counts questions explicitly tagged Answered. Other Unanswered is confirmed unanswered for another reason, while Pending Review has no settled answer outcome.",
'AA-K04':"This shows pairs with a recorded fallback signal, alongside the number with a known fallback classification. Fallback describes alternative handling and does not by itself confirm a standard response, a failure or missing knowledge. It can overlap with other answer outcomes, and the production signal definition still needs validation.",
'AA-V01':"Each selected question has one of five response outcomes: Answered, Possible Knowledge Gap, Safety / Scope Decline, Other Unanswered or Pending Review. Other Unanswered is confirmed unanswered for another reason; Pending Review is still undecided. Guardrail and fallback signals are counted separately.",
'AA-V02':"This shows the five response outcomes for each topic. Topic totals match the questions used in the guardrail and possible-gap tabs. A possible knowledge gap still needs review before it can be confirmed.",
'AA-V03':"For each topic, Total Questions counts all selected questions. Questions Triggering Guardrails counts those marked Yes for a safety or scope rule. Guardrail Trigger Rate is the triggered count divided by Total Questions. For example, 6 triggered questions out of 12 gives 50%. A trigger does not necessarily mean the AI refused to answer or failed a Safety evaluation.",
'AA-V04':"For each topic, Total Questions counts all selected questions. Possible Knowledge Gaps counts those tagged as candidates, matching the Possible Knowledge Gap outcome. Possible Knowledge Gap Rate divides the candidate count by Total Questions; it is N/A if any required status is missing.",
'AA-D01':"This helps inspect fallback, unsuccessful-answer and topic-coding signals from the separate conversation logs. These signals identify cases for investigation, not confirmed knowledge gaps. The log dates and question identifiers are independent of the Beta evaluation examples.",
'EP-K01':"This counts the selected question-and-response pairs eligible for evaluation. It provides the population against which assessment coverage is interpreted. It is not a count of individual criterion checks or a manual-review sample.",
'EP-K02':"This counts questions with at least one valid AI assessment for the selected measures. It helps show how much of the question population has been checked. Some questions may still be missing other required checks; those are distinguished under Complete Assessment Coverage.",
'EP-K03':"This shows the share of eligible questions with at least one valid AI assessment for the selected measures. Each question is counted once, even when it has several checks. Coverage does not mean that every required check has been completed.",
'EP-K04':"This shows passed applicable checks as a share of valid Pass or Fail checks. One question may contribute several checks, so this is separate from question-level coverage.",
'EP-K05':"This shows failed applicable checks as a share of valid Pass or Fail checks. One question may have several failed checks but remains one question in coverage counts.",
'EP-K06':"This shows questions with every required applicable check divided by eligible questions. Information and Recommendation require Accuracy and Quality; Guardrail requires Safety.",
'EP-K07':"This counts valid applicable Pass or Fail criterion checks. It is the common denominator for Passed and Failed Criterion Checks, and differs from the eligible-question count.",
'EP-V01':"This shows pass rates for Accuracy, Quality and Safety over time, using the checks applicable to each AI function. Each rate divides passed checks by valid passed-or-failed checks in that period, rather than averaging daily percentages. Orange lines show the selected references, starting from the documented Beta targets of 80% for Accuracy and Quality and 100% for Safety; future production approval is pending.",
'EP-V02':"This compares the selected period's pass rates with the documented Beta targets and shows passed checks alongside valid checks. Below-target results are marked with both text and colour. Inapplicable or unavailable measures display N/A, and these Beta targets are not yet approved production standards.",
'EP-V03':"This compares pass rates across AI functions, with passed and valid check counts shown together. Information and Recommendation are assessed for Accuracy and Quality, while Guardrail is assessed for Safety. Inapplicable combinations display N/A rather than a zero pass rate.",
'EP-D01':"This compares two independently selected reporting periods using the same evaluation source and rules. Rates are recalculated from passed and valid checks for comparable function-and-measure combinations. A change over time does not by itself prove that a refinement caused an improvement; failed cases remain available for inspection.",
'FI-K01':"This shows failed evaluation checks as a share of valid passed-or-failed checks in the selected scope. It helps assess the amount of failure at the individual-check level. It is different from the percentage of questions with any failure, and unavailable review sources display N/A.",
'FI-K02':"This shows the share of assessed questions with at least one failed check. Each question is counted once even if it fails several measures. The selected AI, Human or Lead findings remain separate and do not automatically establish a confirmed root cause.",
'FI-K03':"This counts failed questions linked to the selected failure category. It helps connect an issue to the underlying evidence. Categories can overlap, and no confirmed-investigation count is supplied when that source is unavailable.",
'FI-V01':"This shows common recorded reasons why responses failed the selected assessment source. It helps prioritise recurring issues and filters the linked charts and case records when a reason is selected. One response may have several reasons, and these synthetic categories are not confirmed historical causes.",
'FI-V02':"This shows the topics linked to failed responses in the current source and selection. It helps identify areas needing closer investigation. Each question is counted once within its topic, and its original response remains available below.",
'FI-V03':"This shows which AI functions are linked to the selected failed responses. It helps direct investigation to the relevant part of the system. Case counts should be interpreted alongside each function's evaluated volume and are not counts of unique conversations.",
'FI-V04':"This shows failed checks and valid checks for Accuracy, Quality and Safety within the selected source. With no reason selected, the failure rate is the overall failed-check rate; after selecting a reason, its numerator is limited to that category while the denominator remains all compatible valid checks. Inapplicable measures display N/A, and the source findings are not automatically confirmed root causes.",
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
'FI-E01':"This lists failed questions linked to the selected function, measure, source and issue category. It helps users inspect the response alongside independent AI, Human and Lead findings. Open a case for full text; agreement between reviewers does not automatically confirm a root cause.",
}
# KPI popovers keep the definition and the most important qualifier in two sentences.
# Full calculation and validation detail remains in the Metric Dictionary.
for _key,_explanation in list(EXPLANATIONS.items()):
 if re.fullmatch(r'[A-Z]+-K\d\d',_key):
  _sentences=re.split(r'(?<=[.!?])\s+(?=[A-Z])',_explanation)
  if len(_sentences)>2:EXPLANATIONS[_key]=_sentences[0]+' '+_sentences[-1]
EXPLANATIONS['PF-K06']='Positive rating rate is positive ratings divided by positive plus negative ratings; general feedback is excluded. The 90% internal target is proposed and awaits approval.'

CONTROLS={
'Dates':"Choose any start and end date within the available example calendar. Relevant dated records respond to this range; undated historical question groups keep their stated coverage. Dates use the source's UTC calendar.",
'Granularity':"Choose Day, Week or Month to group the selected reporting period. Counts are recalculated within each period, and evaluation rates use the passed and valid checks in that period. Missing results are not treated as zero performance.",
'Function':"Select the AI function to examine its questions and applicable evaluation measures. Information and Recommendation use Accuracy and Quality; Guardrail uses Safety. The same selection follows compatible charts and case records.",
'Topic':"Choose a topic to focus compatible charts and question records on that parent need. Separate data sources are not linked merely because their topic labels look similar. Clear filters restores the full selection.",
'Measure':"Choose the evaluation measure to inspect its applicable checks. Accuracy and Quality apply to Information and Recommendation, while Safety applies to Guardrail. Missing or inapplicable results are not counted as failures or as zero rates.",
'Outcome':"Choose one of the five response outcomes to inspect its questions and responses. Pending Review means the answer outcome is still undecided; guardrail and fallback signals are separate.",
'Finding source':"Choose AI checks, manual marking or Lead calibration to inspect those findings separately. AI checks come from the automated response evaluator, also called the LLM Judge. These sources are not automatically treated as final confirmed causes. Confirmed investigation remains unavailable without explicit reviewed evidence.",
'Feature metric':"Choose a measure to compare portal features from a different perspective. The bar values, ranking, unit and explanation update together while the reporting filters stay in place. Active-user flags are illustrative, and unavailable data are not treated as zero.",
'Trend metric':"Choose the usage measure to follow over time. Each view uses one unit so that activity counts and engagement duration remain interpretable. The current active-user and duration definitions still need source validation.",
'Activity measure':"Choose sessions that opened iSprout AI or send-button events to follow over time. The two measures describe different actions. A send-button event is not confirmation of successful message delivery.",
'Grouping':"Group pages by a proposed business function or inspect their original names. Business-function assignments still require confirmation. Users are counted once within each group rather than added across individual pages.",
'Page inclusion':"Choose whether to include all pages, business pages or system and access pages. System pages are included by default and are not silently removed. Unusual time recorded on timeout or logout pages requires investigation before interpreting it as meaningful engagement.",
'Example dataset':"Choose the short Beta-framework example or the longer example used to demonstrate trends. Both contain fictional records, and changing the source resets the initial reporting range to include its available dates. Neither option contains historical parent conversations.",
'Stage':"Choose an available test or service stage within the selected example dataset. Stages are kept separate unless All is selected. The stage labels are illustrative and do not establish comparability between real Beta rounds.",
'Target':"Adjust this reference for design review if needed. The starting Beta references are 80% for Accuracy and Quality and 100% for Safety. Changing a prototype setting does not approve a production target or alter assessment results.",
'Failure category':"Choose any recorded issue category, including categories outside the six shown in the chart. Only cases explicitly linked to that reason are selected. Reasons may overlap, and suspected findings are not automatically confirmed causes.",
'Dictionary':"Choose a metric or visual to see its detailed calculation, counting rules, source requirements and limitations. These technical definitions are kept separate from the short presentation explanations. Original source validation remains pending where stated.",
'Log signal':"Choose a content-check signal from the separate conversation logs. A flagged question is a candidate for investigation, not proof of missing content. These records use their own dates and identifiers rather than the Beta evaluation population.",
'Compare dates':"Choose an independent date range for this comparison period. The comparison keeps the same evaluation source and rules, and recalculates rates from valid checks. Different populations or other changes may still explain a difference in performance.",
'Clear filters':"Restore the default reporting period and selections for this page. The underlying example records and calculation rules are unchanged.",
'GA assessment':"This assessment explains which GA reports and source details are needed for each visual. A tracking specification describes intended events but does not prove that the data are available in current SIT or Production reports. Original exports are still required before any mapping can be confirmed.",
'Original events':"These are the original example portal event records behind the current selection. They support inspection of dates, pages and recorded actions. They are not joined to independent conversation or Beta cases.",
'Pillar':"Choose a content pillar to focus the compatible resource and portal records. Resource clicks remain separate from suggested replies. The production pillar tagging still needs confirmation.",
}
ALIASES={
'Users with a First Login Recorded':'PR-K02','First and Returning Users':'PR-V04',
'GA4 Engagement Rate':'PR-K06','Engagement Rate':'PR-K06','Positive rating rate':'PF-K06',
'Sessions That Opened iSprout AI':'UJ-K01','Sessions With at Least One Question':'UJ-K02','Entry-to-Question Rate':'UJ-K03','Total Questions Asked':'UJ-K04','Average Questions per Conversation':'UJ-K05',
'Negative Rating Rate':'PF-K05','Positive Rating Rate':'PF-K06','Eligible Questions':'EP-K01','Assessment Coverage':'EP-K03','Total Valid Criterion Checks':'EP-K07','Passed Criterion Checks':'EP-K04','Failed Criterion Checks':'EP-K05',
'Questions / conversation · logs':'UJ-K05','Questions Assessed':'EP-K02','Complete Assessment Coverage':'EP-K06',
'Fallback Signals Recorded':'AA-K04','How questions were handled':'AA-V01',
'Actual Questions and Responses':'AA-E01','log_checks':'AA-D01','Topics with safety or information signals':'AA-V03','Conversation Depth':'UJ-V05','How Users Engage':'UJ-V04',
'Eligible questions':'EP-K01','Questions / conversation · logs':'UJ-K05',

}

def text(key):
 if key in CONTROLS:return CONTROLS[key]
 from src.master_catalog import find
 id=ALIASES.get(key,key);row=find(id)
 return EXPLANATIONS.get(row['Visual ID'] if row else id)

CONTROL_TITLES={'Dates':'Reporting dates (source UTC)','Granularity':'Time granularity','Function':'AI Function','Measure':'Evaluation measure','Outcome':'How the question was handled','Finding source':'Assessment Source','Feature metric':'Measure','Trend metric':'Trend metric','Grouping':'Feature grouping','Example dataset':'Example dataset','Stage':'Test / service stage','Target':'Evaluation target','Dictionary':'Metric or visual','Log signal':'Content-check signal','Compare dates':'Comparison reporting dates','Pillar':'Content pillar'}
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
