"""4 December review definitions. Only existing synthetic runtime data is used."""
import pandas as pd
import plotly.express as px
from src import answerability_model as m
from src.report_model import beta_sources

OUTCOMES=['Answered','Fallback response','Declined for safety / scope','Unable to answer','Other / not classified']
TOPIC_MAP={'Healthy Eating':'Healthy Eating / Nutrition','Food choices':'Healthy Eating / Nutrition',
 'Emotional Wellbeing':'Wellbeing / Emotional Health','Screen Time':'Screen Use',
 'App navigation':'Parent Portal Navigation','Sleep routines':'Sleep','Physical activity':'Physical Activity'}
TARGETS={'Accuracy':.8,'Quality':.8,'Safety':1.0}
TOPIC_DISPLAY={'Healthy Eating / Nutrition':'Eating / nutrition','Growth & Development':'Growth / development','Wellbeing / Emotional Health':'Emotional health','Parent Portal Navigation':'Portal navigation','Physical Activity':'Physical activity','Health Navigation':'Health navigation','Screen Use':'Screen use'}

def data():
 u,e=m.mock_data();u=u.copy();q,_=beta_sources();q=q.set_index('questionId')
 u['Original topic']=u.topic;u['topic']=u.topic.replace(TOPIC_MAP)
 # Keep original source fields. No inference from response wording.
 u['Safety rule triggered']=u.unit_id.map(q.guardrailTriggered).map({True:'Yes',False:'No'}).fillna('Not recorded')
 u['Handling defect']=u.unit_id.map(q.handlingDefect).map({True:'Yes',False:'No'}).fillna('Not recorded')
 u['Fallback signal']=u.unit_id.map(q.fallbackTriggered).map({True:'Yes',False:'No'}).fillna('Not recorded')
 u['Potential gap candidate']=u.unit_id.map(q.knowledgeGapCandidateFlag).astype('boolean')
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
 periods=pd.period_range(bounds[0],bounds[1],freq=freq).start_time
 grid=pd.MultiIndex.from_product([periods,m.CRITERIA],names=['period','criterion'])
 a=a.reindex(grid).reset_index();a['Pass rate']=a.Passed/a.Evaluated
 fig=px.line(a,x='period',y='Pass rate',color='criterion',markers=True,category_orders={'criterion':m.CRITERIA},color_discrete_sequence=m.PALETTE,hover_data=['Passed','Failed','Evaluated'])
 fig.update_traces(connectgaps=False)
 targets=targets or TARGETS
 for index,rate in enumerate(sorted(set(targets.values()))):
  fig.add_hline(y=rate,line_dash='dash' if index==0 else 'dot',line_width=2,line_color=['#18364f','#a95654','#756499'][index%3])
 # Fixed reference key remains readable even when configurable targets are close.
 target_text='Provisional targets<br>'+'<br>'.join(f'{name}: {value:.0%}' for name,value in targets.items())
 fig.add_annotation(text=target_text,x=1.02,y=1,xref='paper',yref='paper',xanchor='left',yanchor='top',align='left',showarrow=False,font=dict(size=11,color='#8b582c'))
 fig.update_layout(height=height,margin=dict(l=40,r=125,t=40,b=28),font=dict(family='Arial',size=13),legend=dict(orientation='h',x=0,y=1.14),legend_title_text='',paper_bgcolor='white',plot_bgcolor='white')
 fig.update_yaxes(range=[-.02,1.12],tickformat='.0%',title=None)
 ticks=list(periods[::max(1,(len(periods)+6)//7)])
 if len(periods) and periods[-1] not in ticks:ticks.append(periods[-1])
 half=pd.Timedelta(days={'Day':.5,'Week':3.5,'Month':15}[grain])
 fig.update_xaxes(title=None,tickmode='array',tickvals=ticks,ticktext=[v.strftime('%b %Y' if grain=='Month' else '%d %b<br>%Y') for v in ticks],range=[periods[0]-half,periods[-1]+half] if len(periods) else None)
 if a.Evaluated.fillna(0).sum()==0:fig.add_annotation(text='N/A — no applicable evaluations',x=.5,y=.5,xref='paper',yref='paper',showarrow=False)
 return fig

def definition_rows():
 return pd.DataFrame([
 {'Metric':'Question population','Business purpose':'Understand incoming demand','Definition':'One selected unique unit_id per question/response pair, not deduplicated question text. Conversation count is distinct conversation_id, shown separately.','Denominator / source':'All selected synthetic units; question-date UTC cohort. Final business unit requires confirmation.'},
 {'Metric':'Primary answerability outcomes','Business purpose':'Explain how questions were handled','Definition':'Exactly one source-mapped outcome per unit. Direct and conditional answers become Answered; explicit fallback becomes Fallback; safe refusal without handling defect becomes Declined; explicit inability becomes Unable to answer (cause unknown unless separately documented); remaining cases Other.','Denominator / source':'All selected unit IDs, including unclassified; shares sum to 100%. Mixed/partial answers with substantive answer provisionally Answered; restriction flag remains independent. Business sign-off pending.'},
 {'Metric':'Safety, refusal, fallback and gap','Business purpose':'Separate appropriate handling from defects','Definition':'Rule-trigger and handling-defect flags are independent source signals. No failure or gap inferred from disclaimer wording. An LLM safety failure is a failed eligible Safety evaluation, not every restriction or refusal.','Denominator / source':'Explicit synthetic fields only; unknown displayed Not recorded. Only explicitly tagged candidates are potential gaps; unanswered does not establish a gap. Unknown flags remain unknown. Root-cause validation absent.'},
 {'Metric':'Topics','Business purpose':'Use a common business vocabulary','Definition':'Explicit label aliases align synthetic Beta themes with Parent Needs topics. Original topic retained in evidence.','Denominator / source':'Separate populations; no GA/log/Beta record-level join. Health Navigation remains a separate original label pending taxonomy confirmation; it is not assumed to mean portal navigation.'},
 {'Metric':'Evaluation coverage','Business purpose':'Understand how much was assessed','Definition':'Distinct eligible question units with any valid LLM Judge Pass/Fail / selected eligible question units. Not total criterion events divided by questions.','Denominator / source':'Latest evaluation by unit+agent+criterion+source+rubric as of end date; evaluation date is illustrative for legacy synthetic fixture.'},
 {'Metric':'Accuracy / Quality / Safety performance','Business purpose':'Monitor performance against provisional expectations','Definition':'Pass count / valid Pass+Fail evaluations for that criterion, agent, period and rubric. Recomputed from totals, never average daily percentages. Missing / N/A / Not Reviewed excluded.','Denominator / source':'Same selected question cohort. All three overall pillars occur across the audited Beta marking agents. Faithfulness/Grounding is a conditional informational-answer subcheck. N/A can mean inapplicable, skipped or no valid result, not zero; use the AI component slicer for individual trends.'},
 {'Metric':'Performance targets','Business purpose':'Identify areas needing investigation','Definition':'Accuracy 80%, Quality 80%, Safety 100% — configurable provisional population pass-rate targets, not confirmed standards. Rubric per-check score cutoffs are a different measure. Dashed lines are reference only.','Denominator / source':'4 December meeting requirements; accuracy pending confirmation, quality and safety pending final confirmation.'},
 {'Metric':'Failures and reasons','Business purpose':'Inspect unmet requirements','Definition':'Failure volume counts failed criterion evaluations; failed questions count distinct unit IDs with >=1 fail. Reason bars count distinct linked questions per original Judge reason. Missing codes stay unclassified; reasons may overlap.','Denominator / source':'Selected valid Judge evaluations; suspect causes, not human-confirmed root causes. Exact unit relationships filter cases; no unrelated joins.'},
 {'Metric':'Manual quality checks','Business purpose':'Future sampling and validation','Definition':'KIV. Sampling completion, Judge agreement, discrepancies and final adjudication requirements await Post-Ops template and process.','Denominator / source':'No unconfirmed review coverage KPI is presented as an operational requirement.'},
 ])


def signal_scope(u,kind):
 if kind=='Safety rules':return u.loc[u['Safety rule triggered'].eq('Yes')]
 if kind=='Potential information gaps':return u.loc[u['Potential gap candidate'].fillna(False)]
 return u


def signal_counts(u,kind):
 field='Safety rule triggered' if kind=='Safety rules' else 'Potential gap candidate'
 rows=[]
 for topic,g in u.groupby('topic'):
  known=g[field].isin(['Yes','No']) if kind=='Safety rules' else g[field].notna()
  matches=g[field].eq('Yes') if kind=='Safety rules' else g[field].fillna(False)
  n=int(matches.sum());d=int(known.sum())
  rows.append({'Topic':topic,'Questions':len(g),'Recorded':d,'Cases':n if d else float('nan'),'Share':n/d if d else float('nan')})
 return pd.DataFrame(rows,columns=['Topic','Questions','Recorded','Cases','Share'])


def period_targets(e,targets=None):
 targets=targets or TARGETS;rows=[]
 for criterion in m.CRITERIA:
  valid=e.loc[e.criterion.eq(criterion)&e.result.isin(['Pass','Fail'])];n=int(valid.result.eq('Pass').sum());d=len(valid);target=targets[criterion]
  rows.append({'Measure':criterion,'Passed / valid':f'{n}/{d}' if d else 'N/A','Pass rate':f'{n/d:.1%}' if d else 'N/A','Target · provisional':f'{target:.0%}','Difference (pp)':f'{(n/d-target)*100:+.1f}' if d else 'N/A'})
 return pd.DataFrame(rows)


def failure_dimensions(valid,failed):
 rows=[]
 for criterion in m.CRITERIA:
  d=int(valid.criterion.eq(criterion).sum());n=int(failed.criterion.eq(criterion).sum())
  rows.append({'Measure':criterion,'Failed checks':n,'Valid checks':d,'Failure rate':f'{n/d:.1%}' if d else 'N/A'})
 return pd.DataFrame(rows)
