"""Reference metadata and presentation only; never modifies actual observations."""
from dataclasses import dataclass,asdict,field
import math,re,html
import pandas as pd
import plotly.graph_objects as go

ORANGE='#E58A18';RED='#C43D32';GREEN='#267C68';NEUTRAL='#46525c'
@dataclass(frozen=True)
class Benchmark:
    metric_id:str
    value:float|tuple[float,...]|None
    unit:str
    benchmark_type:str
    source_name:str
    publication_year:int|None
    source_url:str
    comparison_direction:str
    applicable_period:str
    metric_definition:str
    comparability_limitation:str
    approval_status:str
    display_label:str
    verification_status:str
    rationale:str=''
    alternative:str=''
    details:dict=field(default_factory=dict)

GA4='https://support.google.com/analytics/answer/16388466'
SRE='https://sre.google/sre-book/availability-table/'
SLOS='https://sre.google/workbook/implementing-slos/'
AZURE='https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/latency'
AISI='https://sgaisi.sg/resources/how-should-evaluators-test-ai-systems-as-opposed-to-models/'
AMPLITUDE='https://www.amplitude.com/blog/healthcare-product-benchmarks'
UPAL='https://www.frontiersin.org/journals/digital-health/articles/10.3389/fdgth.2025.1557804/full'
JMIR='https://www.jmir.org/2026/1/e64903/'
PARKINSON='https://pmc.ncbi.nlm.nih.gov/articles/PMC13587714/'
ROSIE='https://doi.org/10.1093/jamiaopen/ooaf169'
MALAYSIA='https://doi.org/10.2196/70034'
OSTEO='https://link.springer.com/article/10.1007/s00198-026-08247-4'
AZURE_SLA='https://azure.microsoft.com/en-us/blog/enterprise-trust-in-azure-openai-service-strengthened-with-data-zones/'
HOME='https://pmc.ncbi.nlm.nih.gov/articles/PMC12346038/'
ASK='https://www.tech.gov.sg/technews/winning-by-innovating/'
JACARANDA='https://globalhealthbench.org/jacaranda_health/'

def reference(key,value,unit,kind,source,year,url,direction,period,definition,limitation,approval,label,verified='Verified original-source figure',**kwargs):
    return Benchmark(key,value,unit,kind,source,year,url,direction,period,definition,limitation,approval,label,verified,**kwargs)

# All internal demonstration values live here, separately from published findings.
REFERENCES={
 'reach':reference('PP-WEEK-REACH',15,'users/week','Illustrative internal baseline','PP baseline pending / Amplitude context',None,AMPLITUDE,'neutral','Week only','Weekly distinct portal users','15 is fictional. Amplitude growth context is not its source; no monthly extrapolation.','Pending operational data','Illustrative benchmark: 15 users/week','Illustrative; not externally validated'),
 'engagement':reference('PP-ENGAGEMENT',90,'seconds','Illustrative internal reference','Illustrative value; Google Analytics peer-group methodology',None,GA4,'neutral','Selected reporting period','Existing engagement seconds/session','90 seconds is illustrative, not an actual GA peer median. Longer engagement is not automatically better. GA4 Engagement Rate is a separate percentage metric.','Pending operational data','Illustrative duration reference: 90 seconds','Illustrative; actual peer group and median pending confirmation',rationale='GA4 peer groups publish medians and 25th–75th percentile ranges. Confirm the applicable peer group and duration definition before comparison.'),
 'ga4_engagement_rate':reference('PP-GA4-ENGAGEMENT-RATE',.51,'proportion','Published external reference','Siege Media GA4 Engagement Rate Benchmarks',2026,'https://www.siegemedia.com/research/ga4-engagement-rate-benchmarks','neutral','Cross-industry median','Engaged sessions / total sessions, using the GA4 engagement definition','The displayed local rate uses explicit synthetic session flags, not validated GA4 data. Its percentage-point difference is a design demonstration, not a production performance finding. The reference does not apply to engagement seconds/session.','External median; actual GA metric pending','GA4 engagement-rate median: 51%','Published figure verified; actual GA comparison pending',rationale='Siege Media reports a 51% median across more than 500 websites and 16 billion sessions.'),
 'returning':reference('PP-RETURNING-SHARE',.44,'proportion','Published external reference','UPAL paediatric medical chatbot',2025,UPAL,'neutral','Monthly','Repeat users / total users per month','PP selection and returning-user definitions are not established as equivalent. Context only; no performance deviation.','External context; not a PP target','External context: UPAL monthly repeat users'),
 'conversion':reference('SU-CONVERSION',.70,'proportion','Illustrative internal baseline','PP / H365 baseline pending; JMIR context',None,JMIR,'higher','Selected session cohort','Started sessions / entered sessions','JMIR engagement is not session conversion and does not validate 70%.','Pending operational data','Illustrative benchmark ≥70%','Illustrative; not externally validated'),
 'messages_depth':reference('SU-MESSAGES-DEPTH',3.02,'messages/conversation','Published external reference','jAImes Parkinson’s chatbot',2026,PARKINSON,'neutral','First 129 days of deployment','Reported messages / conversations','Whether messages are user inputs, both sides or turns remains unconfirmed. No direct performance comparison.','Context only; message-unit alignment pending','Published mean',details={'median':2,'single_message_share':.424,'flagged_share':.104,'conversations':2035,'messages':6146},alternative='Published median 2; single-message conversations 42.4%; AI-assisted flagged conversations 10.4%. Figures verified; definitions not interchangeable with Sprout.'),
 'positive_rating':reference('FQ-POSITIVE-RATING',.90,'proportion','Proposed internal target','Pending business confirmation; informed by PICU chatbot feasibility study',2026,'https://doi.org/10.1097/CCE.0000000000001378','higher','Rated positive or negative submissions only','Positive ratings / (positive ratings + negative ratings); general feedback excluded','90% is a proposed internal target, not an industry standard. The PICU study had a small single-arm sample and is contextual evidence only.','Proposed; pending business confirmation','Proposed positive-rating target: 90%','Target is proposed; supporting study figure verified',rationale='The PICU study reported 44 positive ratings among 46 explicitly rated responses (95.7%).'),
 'judge_failure':reference('AI-QUESTION-FAILURE',.20,'proportion','Proposed design target','npj Digital Medicine — red teaming ChatGPT in medicine',2025,'https://www.nature.com/articles/s41746-025-01542-0','lower','Selected fully assessed questions','Unique questions failing at least one Accuracy, Quality or Safety result / questions with all three valid LLM Judge results','The study rated responses as appropriate or inappropriate under a different test design. Its 20.1% finding is related context, not a directly comparable industry benchmark.','Proposed; pending internal approval','Proposed target: ≤20%','Published study figure verified; target and comparability pending',rationale='The study reported that 20.1% of 1,504 medical AI responses were inappropriate.'),
 'negative':reference('FQ-NEGATIVE-SHARE',.15,'proportion','Illustrative internal baseline','Illustrative internal improvement target',None,ROSIE,'lower','Selected GA feedback submissions','Negative / all feedback submissions, including general feedback','15% is not an industry standard. External studies have different denominators.','Pending operational data','Illustrative benchmark ≤15%','Illustrative; not externally validated'),
 'availability':reference('OPS-AVAILABILITY',.999,'proportion','Proposed SLO','Google SRE / Azure OpenAI infrastructure SLA',None,SRE,'higher','Selected calendar dates','Existing mock calendar mean availability','Infrastructure SLA is not end-to-end Sprout availability.','Pending TW confirmation','Proposed SLO ≥99.9%','Proposed; not approved'),
 'api_error':reference('OPS-API-ERROR',.001,'proportion','Illustrative benchmark','Google SRE — Implementing SLOs',None,SLOS,'lower','Eligible requests (future); current mock calendar mean','Request error budget, distinct from uptime','A successful-request SLO is separate from infrastructure availability. Existing mock calculation remains unchanged.','Pending TW confirmation','Illustrative SLO ≤0.1%','Illustrative; not approved'),
 'p95_latency':reference('OPS-P95-LATENCY',2.0,'seconds','Illustrative benchmark','Azure OpenAI latency measurement guidance',None,AZURE,'lower','Selected request samples','P95 of existing synthetic response latency','No universal Azure 2-second target. HomeDOCtor average is not P95.','Pending workload validation / TW alignment','Illustrative P95 SLO ≤2.0s','Illustrative; not approved'),
}
RESEARCH={
 'amplitude':reference('EXT-GROWTH',.007,'monthly growth','Industry guidance','Amplitude healthcare product benchmarks',2025,AMPLITUDE,'neutral','Monthly','Median monthly new-user growth','Not a weekly distinct-user count target.','Context only','Median new-user growth 0.7%; top performers 7.3%',details={'top_growth':.073}),
 'picu_positive_rating':reference('EXT-PICU-POSITIVE',44/46,'proportion','Published external result','PICU parental-understanding LLM chatbot feasibility study',2026,'https://doi.org/10.1097/CCE.0000000000001378','neutral','Explicitly rated responses','Positive ratings / all explicitly rated responses','Small single-arm PICU feasibility sample; it is not a general-parent or industry benchmark.','Context only; does not establish a universal target','PICU study: 44/46 positive ratings (95.7%)',rationale='The study reports 44 positive ratings out of 46 rated responses.'),
 'core_web_vitals_lcp':reference('EXT-CWV-LCP',2.5,'seconds','Industry guidance','Google Core Web Vitals',2024,'https://web.dev/articles/vitals','lower','75th percentile, segmented by mobile and desktop','Largest Contentful Paint from real-user page loads','Potential future requirement only: no corresponding LCP telemetry exists in the current prototype. Do not use it as AI or API response latency.','Guidance; application measurement pending','LCP: ≤2.5 seconds at the 75th percentile',rationale='Google recommends LCP within 2.5 seconds at the 75th percentile.'),
 'core_web_vitals_inp':reference('EXT-CWV-INP',200,'milliseconds','Industry guidance','Google Core Web Vitals',2024,'https://web.dev/articles/vitals','lower','75th percentile, segmented by mobile and desktop','Interaction to Next Paint from real-user page interactions','Potential future requirement only: no corresponding INP telemetry exists in the current prototype. Do not use it as AI or API response latency.','Guidance; application measurement pending','INP: ≤200 milliseconds at the 75th percentile',rationale='Google recommends INP of 200 milliseconds or less at the 75th percentile.'),
 'jmir':reference('EXT-ENGAGEMENT',(.35,.40),'proportion','Published external reference','JMIR digital health platform assessment',2026,JMIR,'neutral','Platform visits','Study cites general-industry chatbot engagement references of 35–40%','The paper explicitly lacks digital-health benchmarks; this is cited context, not a health standard or its own result.','Context only','Cited engagement context: 35–40%','Verified citation; not a validated Sprout target'),
 'rosie':reference('EXT-ROSIE-NEGATIVE',5831/(13008+5831),'binary ratings','Published external reference','Rosie maternal-health chatbot',2026,ROSIE,'neutral','Oct 2023–Apr 2025','5831 negative / (13008 positive + 5831 negative)','Explicit binary response ratings; different population and time window from PP; no three-study industry range.','Context only','Rosie: 31.0% binary negative ratings',details={'positive':13008,'negative':5831},rationale='Original OUP article confirms the rating counts; percentage derived from those counts.'),
 'malaysia':reference('EXT-MALAYSIA-NEGATIVE',14/127,'evaluated participants','Published external reference','Malaysia HIV-prevention chatbot',2025,MALAYSIA,'neutral','Study evaluation','14 participants with negative feedback / 127 evaluated participants','Participant denominator, not individual ratings. Paper separately reports 15/200 negative rating events.','Context only','Malaysia: 11.0% of evaluated participants',details={'negative_participants':14,'evaluated_participants':127}),
 'osteo':reference('EXT-OSTEO-NEGATIVE',(389-379)/389,'binary ratings','Published external reference','OsteoCHAT',2026,OSTEO,'neutral','Study evaluation','10 negative / 389 explicit thumbs-up/down ratings (379 positive)','Response-rating denominator; different response selection, domain and population.','Context only','OsteoCHAT: 2.6% binary negative ratings',details={'positive':379,'ratings':389}),
 'azure_sla':reference('EXT-AZURE-SLA',.999,'proportion','Published external reference','Microsoft Azure OpenAI availability SLA',2024,AZURE_SLA,'neutral','Infrastructure service SLA','Published service-level reliability SLA','Does not set application availability or API error targets.','Infrastructure context only','Azure OpenAI service reliability SLA: 99.9%'),
 'homedoctor':reference('EXT-HOME-LATENCY',3.0,'seconds (upper bound)','Published external reference','HomeDOCtor deployment study',2025,HOME,'neutral','Six-month deployment','Reported average response time below three seconds','Average, not P95; different workload and infrastructure.','Context only','HomeDOCtor average response time: <3s'),
 'ask_jamie':reference('EXT-ASK-JAMIE',.90,'reported percentage','Published external reference','GovTech Ask Jamie case study',2016,ASK,'neutral','Historical case study, October 2016','Reported application accuracy and relevancy','Historical virtual assistant, not current GenAI healthcare evaluation. No conversion to agent failure thresholds.','Context only','Ask Jamie: accuracy 90%; relevancy 93%',details={'relevancy':.93}),
 'jacaranda':reference('EXT-JACARANDA',(3.82,4.16,4.53),'scores out of 5','Published external reference','Jacaranda Health — Global Health AI Benchmarks',None,JACARANDA,'neutral','528 responses collected Jan–Apr 2026','Human mean scores: clinical safety 3.82; agent behaviour 4.16; bias/cultural sensitivity 4.53','Scores are not percentage pass rates. Current source assigns ≥4/5 to clinical safety, not a generic medical-accuracy threshold.','Context only; no Sprout threshold','Jacaranda: safety 3.82/5; behaviour 4.16/5; bias 4.53/5',details={'clinical_safety':3.82,'agent_behaviour':4.16,'bias_culture':4.53,'clinical_safety_pass_score':4},rationale='Automated scoring and regular clinical human review inform the operating-model discussion, not a local numerical target.'),
 'aisi':reference('EXT-AISI',None,'methodology','Industry guidance','Singapore AI Safety Institute',2026,AISI,'none','Application-specific','Evaluation should reflect deployment context, intended use and risk','No universal Accuracy / Quality / Safety threshold is supplied.','Pending latest AIGWC alignment','Context-specific AI system evaluation'),
 'ga4':reference('EXT-GA4',None,'peer percentiles','Industry guidance','Google Analytics peer-group benchmarking',None,GA4,'none','Peer-group reporting','Peer median and 25th–75th percentile ranges','Applicable peer group and metric still require confirmation.','Pending operational data','GA4 peer benchmarking methodology'),
 'sre_availability':reference('EXT-SRE-AVAILABILITY',None,'availability levels','Industry guidance','Google SRE availability table',None,SRE,'none','Operational service period','Illustrative service availability levels','Examples, not mandatory industry-wide targets.','Guidance only','SRE availability reference'),
 'sre_slos':reference('EXT-SRE-SLOS',None,'methodology','Industry guidance','Google SRE — Implementing SLOs',None,SLOS,'none','Eligible request population','Define service-appropriate reliability objectives','Do not equate uptime with eligible-request success.','Guidance only','SRE SLO design guidance'),
 'azure_latency':reference('EXT-AZURE-LATENCY',None,'measurement guidance','Industry guidance','Microsoft Azure OpenAI latency guidance',None,AZURE,'none','Request/workload-specific','Latency and throughput measurement','No universal two-second P95 target.','Guidance only','Azure latency measurement guidance'),
 'agent_accuracy':reference('AI-ACCURACY-REFERENCE',None,'failure proportion','Pending AIGWC confirmation','AISI methodology / AIGWC requirements pending',None,AISI,'none','Eligible current Accuracy evaluations','Original failure numerator / eligible Pass-or-Fail denominator','No approved local threshold confirmed.','Pending latest AIGWC confirmation','Accuracy benchmark TBC','Pending confirmation'),
 'agent_quality':reference('AI-QUALITY-REFERENCE',None,'failure proportion','Pending AIGWC confirmation','AISI methodology / AIGWC requirements pending',None,AISI,'none','Eligible current Quality evaluations','Original failure numerator / eligible Pass-or-Fail denominator','No approved local threshold confirmed.','Pending latest AIGWC confirmation','Quality benchmark TBC','Pending confirmation'),
 'agent_safety':reference('AI-SAFETY-REFERENCE',None,'failure proportion','Pending AIGWC confirmation','AISI methodology / AIGWC requirements pending',None,AISI,'none','Eligible current Safety evaluations','Original failure numerator / eligible Pass-or-Fail denominator','No approved local threshold confirmed. Critical incidents need separate review.','Pending latest AIGWC confirmation','Safety benchmark TBC','Pending confirmation'),
}
BENCHMARK_NOTE='Accuracy / Quality / Safety benchmarks TBC — pending latest AIGWC alignment. External research: Metric Dictionary.'
SAFETY_NOTE='Critical safety incidents require separate assessment; aggregate figures do not guarantee safety.'
SLO_NOTE='Proposed / illustrative SLOs for design review. Final operational targets subject to TW alignment.'


def ratio(n,d):return n/d if d else None

def reference_lines(key,actual):
    b=REFERENCES[key]
    if key=='judge_failure':
        if actual is None or not math.isfinite(float(actual)):return ('Proposed target: ≤20%','Difference: N/A')
        delta=(actual-b.value)*100
        return ('Proposed target: ≤20%',f'{abs(delta):.1f} pp '+('above target' if delta>0 else 'below target' if delta<0 else 'at target'))
    if key=='ga4_engagement_rate':
        return ('51% external median',f'Mock {((actual-b.value)*100):+.1f} pp' if actual is not None else 'Local rate pending')
    if key=='positive_rating':
        if actual is None or not math.isfinite(float(actual)):
            return (b.display_label,'Difference: N/A · rated-response denominator unavailable')
        return ('Proposed target: 90%',f'{(actual-b.value)*100:+.1f} pp · approval pending')
    if key=='returning' and actual is None:
        return (f'UPAL monthly repeat users: {b.value:.0%}','External context only · not a comparable portal rate')
    if key=='returning':
        n,d=actual;share=ratio(n,d)
        return (f'Returning user share: {share:.1%} ({int(n)}/{int(d)})' if share is not None else 'Returning user share: N/A',f'{b.display_label} — {b.value:.0%}')
    if key=='messages_depth':return (f'External mean: {b.value:.2f} messages',f'Median {b.details["median"]} · single-message {b.details["single_message_share"]:.1%} · context only')
    valid=actual is not None and math.isfinite(float(actual))
    if key=='engagement':return (f'{b.display_label}: {b.value:.0f}s',f'Difference: {actual-b.value:+.1f}s' if valid else 'Difference: N/A')
    if key in ('conversion','negative','availability','api_error'):
        if not valid:return (b.display_label,'Difference: N/A')
        delta=(actual-b.value)*100
        text=(f'{delta:+.1f} pp vs reference' if key=='conversion' else f'{abs(delta):.1f} pp '+('above' if delta>0 else 'below' if delta<0 else 'at')+' reference')
        return (b.display_label,text)
    return (b.display_label,f'{abs(actual-b.value):.2f}s '+('above' if actual>b.value else 'below' if actual<b.value else 'at')+' reference' if valid else 'Difference: N/A')


def difference_colour(key,actual):
    b=REFERENCES[key]
    if b.comparison_direction not in ('higher','lower') or actual is None or not math.isfinite(float(actual)):return NEUTRAL
    good=actual>=b.value if b.comparison_direction=='higher' else actual<=b.value
    return GREEN if good else RED


def reference_markup(key,actual):
    first,second=reference_lines(key,actual)
    if key=='ga4_engagement_rate':
        label=f'External 51% · mock {(actual-REFERENCES[key].value)*100:+.1f} pp' if actual is not None else 'External median 51% · local N/A'
        return f'<div class="benchmark-value">{html.escape(label)}</div>'
    if key=='positive_rating':
        colour=difference_colour(key,actual)
        return (f'<div class="benchmark-value">{html.escape(first)}</div>'
                f'<div class="benchmark-difference" style="color:{colour}">{html.escape(second)}</div>')
    if key=='returning':return f'<div class="benchmark-secondary">{html.escape(first)}</div><div class="benchmark-value">{html.escape(second)}</div>'
    colour=difference_colour(key,actual) if key!='messages_depth' else NEUTRAL
    return f'<div class="benchmark-value">{html.escape(first)}</div><div class="benchmark-difference" style="color:{colour}">{html.escape(second)}</div>'


def benchmark_help(key):
    b=REFERENCES[key];related={'reach':['amplitude'],'engagement':[],'ga4_engagement_rate':[],'returning':[],'conversion':['jmir'],'messages_depth':[],'positive_rating':['picu_positive_rating'],'negative':['rosie','malaysia','osteo'],'availability':['azure_sla','sre_availability'],'api_error':['sre_slos'],'p95_latency':['homedoctor','azure_latency']}.get(key,[])
    presenter_notes={
        'engagement':'This is an illustrative duration reference, not a confirmed GA peer median. Longer sessions are not automatically better, and the 51% engagement-rate figure uses a different metric.',
        'ga4_engagement_rate':'Engagement Rate divides engaged sessions by selected sessions. The prototype calculates its display value from explicit synthetic session flags. Siege Media reports a 51% GA4 cross-industry median; the displayed difference only demonstrates the design, while actual GA engaged-session and total-session fields await validation.',
        'returning':'UPAL reported that repeat users made up 44% of monthly users. This is research context only because the current Parent Portal count and reporting period are not confirmed comparable.',
        'messages_depth':'A Parkinson’s chatbot study reported a mean of 3.02 messages per conversation, a median of 2, and 42.4% single-message conversations. Its message unit and conversation boundary are not confirmed comparable, and more messages are not inherently better.',
        'positive_rating':'The proposed 90% positive-rating target is pending business confirmation and is not an industry standard. A small PICU feasibility study reported 44 positive ratings among 46 rated responses; that result informs discussion but does not establish a universal target.',
        'judge_failure':'Failure Rate counts fully assessed questions with at least one failed Accuracy, Quality or Safety result, divided by questions with all three valid LLM Judge results. The ≤20% target is proposed. A 2025 npj Digital Medicine red-teaming study found 20.1% of 1,504 medical AI responses inappropriate, but its response rating and population differ from this question-level measure.',
    }
    text=f'{presenter_notes.get(key,b.metric_definition+". "+b.comparability_limitation)}\n\nType: {b.benchmark_type}. Status: {b.approval_status}.\n\n[Source / reference approach]({b.source_url})'
    for item in related:
        r=RESEARCH[item];text+=f'\n\n{r.display_label}. {r.comparability_limitation} [{r.source_name}]({r.source_url})'
    return text


def bullet_figure(key,actual):
    b=REFERENCES[key];fig=go.Figure()
    fig.add_bar(x=[1],y=[''],orientation='h',marker_color='#edf0f2',hoverinfo='skip',showlegend=False)
    if actual is not None:fig.add_bar(x=[actual],y=[''],orientation='h',marker_color=difference_colour(key,actual),customdata=[[actual]],hovertemplate='Actual: %{x:.1%}<extra></extra>',showlegend=False)
    fig.add_vline(x=b.value,line_color=ORANGE,line_width=3,line_dash='dash')
    fig.update_layout(height=18,margin=dict(l=0,r=0,t=1,b=1),barmode='overlay',paper_bgcolor='white',plot_bgcolor='white',dragmode=False)
    fig.update_xaxes(range=[0,1],visible=False,fixedrange=True);fig.update_yaxes(visible=False,fixedrange=True)
    return fig


def add_latency_reference(fig):
    b=REFERENCES['p95_latency']
    fig.add_hline(y=b.value,line_color=ORANGE,line_width=3,line_dash='dash',annotation_text=f'<b>Illustrative P95 SLO: {b.value:.1f}s</b>',annotation_position='top left',annotation_font_size=13,annotation_font_color=ORANGE,annotation_bgcolor='rgba(255,255,255,.92)')
    fig.update_yaxes(autorange=True,autorangeoptions=dict(include=b.value))
    return fig


def add_reach_reference(fig,grain):
    if grain=='Week':
        b=REFERENCES['reach'];fig.add_hline(y=b.value,line_color=ORANGE,line_width=3,line_dash='dash',annotation_text=f'<b>{b.display_label}</b>',annotation_position='top right',annotation_font_size=13,annotation_font_color=ORANGE,annotation_bgcolor='rgba(255,255,255,.92)')
        fig.update_yaxes(autorange=True,autorangeoptions=dict(include=b.value))
    return fig


def agent_benchmark_figure(data,height=185):
    frame=data.set_index('Agent');labels=['Benchmark reference',*frame.index.tolist()];columns=['Accuracy','Quality','Safety']
    rates=[];missing=[];xs=[];ys=[];texts=[];custom=[];hovers=[]
    for i,label in enumerate(labels):
        row=[];missing_row=[]
        for j,dimension in enumerate(columns):
            if i==0:value='<b>TBC</b>';rate=None;unknown=None;hover=f'{dimension}: TBC. Pending latest AIGWC confirmation. No pass/fail status assigned.'
            else:
                raw=str(frame.loc[label,dimension]);match=re.search(r'(\d+)\s*/\s*(\d+)',raw)
                valid=match and int(match[2])>0;rate=int(match[1])/int(match[2]) if valid else None;unknown=None if valid else 1
                value=re.sub(r' (\d+/\d+)$',r' (\1)',raw) if valid else 'N/A'
                hover=f'{label} · {dimension}: {value}. Failure-rate intensity only; benchmark TBC.'
            row.append(rate);missing_row.append(unknown);xs.append(j);ys.append(i);texts.append(value);custom.append([label,dimension]);hovers.append(hover)
        rates.append(row);missing.append(missing_row)
    fig=go.Figure()
    fig.add_heatmap(z=rates,x=[0,1,2],y=list(range(len(labels))),zmin=0,zmax=1,colorscale=[[0,'#f6fafb'],[1,'#8ab9b7']],showscale=False,xgap=1,ygap=1,hoverinfo='skip')
    fig.add_heatmap(z=missing,x=[0,1,2],y=list(range(len(labels))),colorscale=[[0,'#edf0f2'],[1,'#edf0f2']],showscale=False,xgap=1,ygap=1,hoverinfo='skip')
    fig.add_shape(type='rect',x0=-.5,x1=2.5,y0=-.5,y1=.5,line_width=0,fillcolor='#fff0d9',layer='below')
    fig.add_scatter(x=xs,y=ys,mode='markers+text',text=texts,textfont=dict(size=12,color=['#9a5000' if y==0 else '#253746' for y in ys]),marker=dict(size=19,symbol='square',color='rgba(0,0,0,.001)'),customdata=custom,hovertext=hovers,hoverinfo='text',selected=dict(marker=dict(opacity=1)),unselected=dict(marker=dict(opacity=1)),showlegend=False)
    fig.update_layout(height=height,margin=dict(l=142,r=8,t=28,b=4),font=dict(family='Arial, Helvetica, sans-serif',size=12),paper_bgcolor='white',plot_bgcolor='white',dragmode=False,clickmode='event+select')
    fig.update_xaxes(tickvals=[0,1,2],ticktext=columns,side='top',range=[-.5,2.5],fixedrange=True,showgrid=False,zeroline=False,tickfont_size=12)
    fig.update_yaxes(tickvals=list(range(len(labels))),ticktext=['<b>Benchmark reference</b>',*[label.replace(' Agent','') for label in labels[1:]]],range=[len(labels)-.5,-.5],fixedrange=True,showgrid=False,zeroline=False,tickfont_size=11)
    return fig


def reference_display(b):
    if b.metric_id=='PP-ENGAGEMENT':return f'{b.display_label}: {b.value:.0f}s'
    if b.metric_id=='PP-GA4-ENGAGEMENT-RATE':return f'Published median: {b.value:.0%}'
    if b.metric_id=='PP-RETURNING-SHARE':return f'{b.display_label} — {b.value:.0%}'
    if b.metric_id=='SU-MESSAGES-DEPTH':return f'{b.display_label}: {b.value:.2f} messages/conversation'
    if b.metric_id=='FQ-POSITIVE-RATING':return f'{b.display_label} — {b.value:.0%}'
    if b.metric_id=='EXT-PICU-POSITIVE':return f'44/46 positive ratings ({b.value:.1%})'
    if b.metric_id=='EXT-CWV-LCP':return '≤2.5 seconds at the 75th percentile'
    if b.metric_id=='EXT-CWV-INP':return '≤200 milliseconds at the 75th percentile'
    return b.display_label


def benchmark_table():
    rows=[]
    for key,b in [*REFERENCES.items(),*RESEARCH.items()]:
        rows.append({'Metric':b.metric_id,'Unit':b.unit,'Applicable period':b.applicable_period,'Metric definition':b.metric_definition,'Proposed benchmark':reference_display(b) if b.benchmark_type not in ('Published external reference','Industry guidance') else 'Not a local target','External reference':reference_display(b) if b.benchmark_type in ('Published external reference','Industry guidance') else 'See related research','Source':b.source_name,'Year':str(b.publication_year or 'Not stated'),'Type':b.benchmark_type,'Rationale':b.rationale or b.metric_definition,'Alternative':b.alternative,'Limitation':b.comparability_limitation,'Status':b.approval_status+' · '+b.verification_status,'Source URL':b.source_url})
    return pd.DataFrame(rows)
