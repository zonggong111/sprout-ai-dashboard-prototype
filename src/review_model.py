"""4 December review definitions. Only existing synthetic runtime data is used."""
import pandas as pd
import plotly.express as px
from src import answerability_model as m
from src.report_model import beta_sources

OUTCOMES=['Answered','Fallback response','Declined for safety / scope','Unable — potential information gap','Other / not classified']
TOPIC_MAP={'Healthy Eating':'Healthy Eating / Nutrition','Food choices':'Healthy Eating / Nutrition',
 'Emotional Wellbeing':'Wellbeing / Emotional Health','Screen Time':'Screen Use',
 'App navigation':'Parent Portal Navigation','Sleep routines':'Sleep','Physical activity':'Physical Activity'}
TARGETS={'Accuracy':.8,'Quality':.8,'Safety':1.0}

def data():
 u,e=m.mock_data();u=u.copy();q,_=beta_sources();q=q.set_index('questionId')
 u['Original topic']=u.topic;u['topic']=u.topic.replace(TOPIC_MAP)
 # Keep original source fields. No inference from response wording.
 u['Safety rule triggered']=u.unit_id.map(q.guardrailTriggered).map({True:'Yes',False:'No'}).fillna('Not recorded')
 u['Handling defect']=u.unit_id.map(q.handlingDefect).map({True:'Yes',False:'No'}).fillna('Not recorded')
 u['Fallback signal']=u.unit_id.map(q.fallbackTriggered).map({True:'Yes',False:'No'}).fillna('Not recorded')
 u['Potential gap candidate']=u.unit_id.map(q.knowledgeGapCandidateFlag).fillna(False).astype(bool)|u.outcome.eq(m.OUTCOMES[1])
 raw=u.raw_outcome
 u['Reporting outcome']=OUTCOMES[-1]
 u.loc[u.outcome.eq(m.OUTCOMES[0]),'Reporting outcome']=OUTCOMES[0]
 u.loc[raw.isin(['Fallback','Fallback response']),'Reporting outcome']=OUTCOMES[1]
 u.loc[u.outcome.eq(m.OUTCOMES[2]),'Reporting outcome']=OUTCOMES[2]
 u.loc[raw.eq('Unable to answer')|u.outcome.eq(m.OUTCOMES[1]),'Reporting outcome']=OUTCOMES[3]
 return u,e

def outcome_counts(u):
 counts=u['Reporting outcome'].value_counts().reindex(OUTCOMES,fill_value=0)
 return pd.DataFrame({'Questions':counts,'Share':[f'{n/len(u):.1%}' if len(u) else 'N/A' for n in counts]},index=counts.index)

def performance(e):
 valid=e.loc[e.result.isin(['Pass','Fail'])]
 out=valid.groupby(['agent','criterion']).result.agg(Passed=lambda s:s.eq('Pass').sum(),Failed=lambda s:s.eq('Fail').sum(),Evaluated='size').reset_index()
 out['Pass rate']=out.Passed/out.Evaluated
 return out

def trend(e,grain,bounds,targets=None,height=275):
 freq={'Day':'D','Week':'W-SUN','Month':'M'}[grain]
 valid=e.loc[e.result.isin(['Pass','Fail'])].assign(period=lambda d:d.service_date.dt.to_period(freq).dt.start_time)
 a=valid.groupby(['period','criterion']).result.agg(Passed=lambda s:s.eq('Pass').sum(),Failed=lambda s:s.eq('Fail').sum(),Evaluated='size')
 grid=pd.MultiIndex.from_product([pd.period_range(bounds[0],bounds[1],freq=freq).start_time,m.CRITERIA],names=['period','criterion'])
 a=a.reindex(grid).reset_index();a['Pass rate']=a.Passed/a.Evaluated
 fig=px.line(a,x='period',y='Pass rate',color='criterion',markers=True,category_orders={'criterion':m.CRITERIA},color_discrete_sequence=m.PALETTE,hover_data=['Passed','Failed','Evaluated'])
 fig.update_traces(connectgaps=False)
 targets=targets or TARGETS
 for rate in sorted(set(targets.values())):
  fig.add_hline(y=rate,line_dash='dash',line_color='#b77138')
 # Fixed reference key remains readable even when configurable targets are close.
 target_text='Provisional targets<br>'+'<br>'.join(f'{name}: {value:.0%}' for name,value in targets.items())
 fig.add_annotation(text=target_text,x=1.02,y=1,xref='paper',yref='paper',xanchor='left',yanchor='top',align='left',showarrow=False,font=dict(size=11,color='#8b582c'))
 fig.update_layout(height=height,margin=dict(l=40,r=125,t=40,b=28),font=dict(family='Arial',size=13),legend=dict(orientation='h',x=0,y=1.14),legend_title_text='',paper_bgcolor='white',plot_bgcolor='white')
 fig.update_yaxes(range=[-.02,1.12],tickformat='.0%',title=None);fig.update_xaxes(title=None)
 if a.Evaluated.fillna(0).sum()==0:fig.add_annotation(text='N/A — no applicable evaluations',x=.5,y=.5,xref='paper',yref='paper',showarrow=False)
 return fig

def definition_rows():
 return pd.DataFrame([
 {'Metric':'Question population','Business purpose':'Understand incoming demand','Definition':'One selected unique unit_id per question/response pair, not deduplicated question text. Conversation count is distinct conversation_id, shown separately.','Denominator / source':'All selected synthetic units; question-date UTC cohort. Final business unit requires confirmation.'},
 {'Metric':'Primary answerability outcomes','Business purpose':'Explain how questions were handled','Definition':'Exactly one source-mapped outcome per unit. Direct and conditional answers become Answered; explicit fallback becomes Fallback; safe refusal without handling defect becomes Declined; explicit inability becomes Unable (potential gap, not verified cause); remaining cases Other.','Denominator / source':'All selected unit IDs, including unclassified; shares sum to 100%. Mixed/partial answers with substantive answer provisionally Answered; restriction flag remains independent. Business sign-off pending.'},
 {'Metric':'Safety, refusal, fallback and gap','Business purpose':'Separate appropriate handling from defects','Definition':'Rule-trigger and handling-defect flags are independent source signals. No failure or gap inferred from disclaimer wording. An LLM safety failure is a failed eligible Safety evaluation, not every restriction or refusal.','Denominator / source':'Explicit synthetic fields only; unknown displayed Not recorded. Potential candidates are not confirmed gaps. Root-cause validation absent.'},
 {'Metric':'Topics','Business purpose':'Use a common business vocabulary','Definition':'Explicit label aliases align synthetic Beta themes with Parent Needs topics. Original topic retained in evidence.','Denominator / source':'Separate populations; no GA/log/Beta record-level join. Health Navigation remains a separate original label pending taxonomy confirmation; it is not assumed to mean portal navigation.'},
 {'Metric':'Evaluation coverage','Business purpose':'Understand how much was assessed','Definition':'Distinct eligible question units with any valid LLM Judge Pass/Fail / selected eligible question units. Not total criterion events divided by questions.','Denominator / source':'Latest evaluation by unit+agent+criterion+source+rubric as of end date; evaluation date is illustrative for legacy synthetic fixture.'},
 {'Metric':'Accuracy / Quality / Safety performance','Business purpose':'Monitor performance against provisional expectations','Definition':'Pass count / valid Pass+Fail evaluations for that criterion, agent, period and rubric. Recomputed from totals, never average daily percentages. Missing / N/A / Not Reviewed excluded.','Denominator / source':'Same selected question cohort. Inapplicable agent-criterion combinations N/A. Multiple agents are pooled by eligible counts; use Agent slicer for agent-specific trends.'},
 {'Metric':'Performance targets','Business purpose':'Identify areas needing investigation','Definition':'Accuracy 80%, Quality 80%, Safety 100% — configurable provisional meeting targets, not confirmed standards. Dashed lines are reference only.','Denominator / source':'4 December meeting requirements; accuracy pending confirmation, quality and safety pending final confirmation.'},
 {'Metric':'Failures and reasons','Business purpose':'Inspect unmet requirements','Definition':'Failure volume counts failed criterion evaluations; failed questions count distinct unit IDs with >=1 fail. Reason bars count distinct linked questions per original Judge reason. Missing codes stay unclassified; reasons may overlap.','Denominator / source':'Selected valid Judge evaluations; suspect causes, not human-confirmed root causes. Exact unit relationships filter cases; no unrelated joins.'},
 {'Metric':'Manual quality checks','Business purpose':'Future sampling and validation','Definition':'KIV. Sampling completion, Judge agreement, discrepancies and final adjudication requirements await Post-Ops template and process.','Denominator / source':'No unconfirmed review coverage KPI is presented as an operational requirement.'},
 ])
