"""4 December review definitions. Only existing synthetic runtime data is used."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from src import answerability_model as m
from src import beta_framework as framework

OUTCOMES=['Answered','Possible Knowledge Gap','Safety / Scope Decline','Other Unanswered','Pending Review']
OUTCOME_DISPLAY=dict(zip(OUTCOMES,['Fully Answered','Potential Knowledge Gap','Safety or Scope Restriction','Other Unanswered Questions','Pending Review']))
DEFAULT_VERSION=framework.DEFAULT_VERSION
TIME_SERIES_VERSION=framework.TIME_SERIES_VERSION
VERSIONS=[DEFAULT_VERSION,TIME_SERIES_VERSION]
TARGETS=framework.config()['targets']
TOPIC_MAP={'Healthy Eating':'Healthy Eating / Nutrition','Food choices':'Healthy Eating / Nutrition','Emotional Wellbeing':'Wellbeing / Emotional Health','Screen Time':'Screen Use','App navigation':'Parent Portal Navigation','Sleep routines':'Sleep','Physical activity':'Physical Activity'}
TOPIC_DISPLAY={'Healthy Eating / Nutrition':'Eating / nutrition','Growth & Development':'Growth / development','Wellbeing / Emotional Health':'Emotional health','Parent Portal Navigation':'Portal navigation','Physical Activity':'Physical activity','Health Navigation':'Health navigation','Screen Use':'Screen use'}
SAFETY_VIEW='Guardrail Analysis'
GAP_VIEW='Knowledge Gap Analysis'

def data():
 u,e=framework.data()
 mapping={framework.OUTCOMES[0]:OUTCOMES[0],framework.OUTCOMES[2]:OUTCOMES[2],framework.OUTCOMES[3]:OUTCOMES[1],framework.OUTCOMES[4]:OUTCOMES[3],framework.OUTCOMES[1]:OUTCOMES[4],framework.OUTCOMES[5]:OUTCOMES[4]}
 u['Reporting outcome']=u['Reporting outcome'].map(mapping).fillna(OUTCOMES[4])
 return u,e
def criteria_for(agent='All'):return framework.criteria_for(agent)
def coverage(units,assessments):return framework.coverage(units,assessments)

def question_level_metrics(units,judge_assessments):
 """Count complete LLM Judge assessments and failures once per question."""
 current=judge_assessments.loc[judge_assessments.source.eq('LLM Judge')]
 valid=current.loc[current.result.isin(['Pass','Fail'])]
 by_question={(unit_id,criterion):result for unit_id,criterion,result in valid[['unit_id','criterion','result']].itertuples(index=False,name=None)}
 assessed_ids=set();failed_ids=set()
 for row in units[['unit_id','agent']].itertuples(index=False):
  required=criteria_for(row.agent)
  if required and all((row.unit_id,criterion) in by_question for criterion in required):
   assessed_ids.add(row.unit_id)
   if any(by_question[row.unit_id,criterion]=='Fail' for criterion in required):failed_ids.add(row.unit_id)
 return {'total':len(units),'assessed':len(assessed_ids),'failed':len(failed_ids),
         'assessed_ids':assessed_ids,'failed_ids':failed_ids}

def applicable(e):
 return e.loc[pd.Series([c in criteria_for(a) for a,c in zip(e.agent,e.criterion)],index=e.index,dtype=bool)]

def complete_ids(e):
 valid=applicable(e).loc[lambda d:d.result.isin(['Pass','Fail'])]
 grouped=valid.groupby(['unit_id','agent']).criterion.agg(set)
 return {unit_id for (unit_id,agent),seen in grouped.items() if set(criteria_for(agent)).issubset(seen)}

def outcome_counts(u):
 counts=u['Reporting outcome'].value_counts().reindex(OUTCOMES,fill_value=0)
 return pd.DataFrame({'Questions':counts,'Share':[f'{n/len(u):.1%}' if len(u) else 'N/A' for n in counts]},index=counts.index)

def performance(e):
 valid=applicable(e).loc[lambda d:d.unit_id.isin(complete_ids(e))&d.result.isin(['Pass','Fail'])]
 out=valid.groupby(['agent','criterion']).result.agg(Passed=lambda s:s.eq('Pass').sum(),Failed=lambda s:s.eq('Fail').sum(),Evaluated='size').reset_index()
 out['Pass rate']=out.Passed/out.Evaluated
 return out

def trend(e,grain,bounds,targets=None,height=275,criteria=None):
 freq={'Day':'D','Week':'W-SUN','Month':'M'}[grain]
 valid=applicable(e).loc[lambda d:d.unit_id.isin(complete_ids(e))&d.result.isin(['Pass','Fail'])].assign(period=lambda d:d.service_date.dt.to_period(freq).dt.start_time)
 a=valid.groupby(['period','criterion']).result.agg(Passed=lambda s:s.eq('Pass').sum(),Failed=lambda s:s.eq('Fail').sum(),Evaluated='size')
 periods=pd.period_range(bounds[0],bounds[1],freq=freq).start_time
 criteria=criteria or [c for c in m.CRITERIA if c in set(e.criterion)] or m.CRITERIA
 grid=pd.MultiIndex.from_product([periods,criteria],names=['period','criterion'])
 a=a.reindex(grid).reset_index();a['Pass rate']=a.Passed/a.Evaluated
 fig=px.line(a,x='period',y='Pass rate',color='criterion',markers=True,category_orders={'criterion':m.CRITERIA},color_discrete_sequence=m.PALETTE,hover_data=['Passed','Failed','Evaluated'])
 fig.update_traces(connectgaps=False)
 targets={k:v for k,v in (targets or TARGETS).items() if k in criteria}
 target_labels={.8:'Accuracy & Quality<br>Target: 80%',.98:'Safety Target: 98%'}
 for index,rate in enumerate(sorted(set(targets.values()))):
  fig.add_hline(y=rate,line_dash='dash' if rate<1 else 'dot',line_width=2,line_color='#B42328')
  label=target_labels.get(rate,f'Historical Beta target: {rate:.0%}')
  fig.add_annotation(text=label,x=1.02,y=rate,xref='paper',yref='y',xanchor='left',yanchor='middle',align='left',showarrow=False,font=dict(size=10,color='#B42328'))
 fig.update_layout(height=height,margin=dict(l=40,r=180,t=40,b=28),font=dict(family='Arial',size=13),legend=dict(orientation='h',x=0,y=1.14),legend_title_text='',paper_bgcolor='white',plot_bgcolor='white')
 fig.update_yaxes(range=[-.02,1.1],tickmode='array',tickvals=[0,.2,.4,.6,.8,1],ticktext=['0%','20%','40%','60%','80%','100%'],title=None)
 ticks=list(periods[::max(1,(len(periods)+6)//7)])
 if len(periods) and periods[-1] not in ticks:ticks.append(periods[-1])
 half=pd.Timedelta(days={'Day':.5,'Week':3.5,'Month':15}[grain])
 fig.update_xaxes(title=None,tickmode='array',tickvals=ticks,ticktext=[v.strftime('%b %Y' if grain=='Month' else '%d %b<br>%Y') for v in ticks],range=[periods[0]-half,periods[-1]+half] if len(periods) else None)
 if a.Evaluated.fillna(0).sum()==0:fig.add_annotation(text='N/A — no applicable evaluations',x=.5,y=.5,xref='paper',yref='paper',showarrow=False)
 return fig

def single_trend(e,grain,bounds,criterion,target,height=170):
 """Question-weighted pass rate for one measure; all periods use complete cases."""
 freq={'Day':'D','Week':'W-SUN','Month':'M'}[grain]
 valid=e.loc[e.unit_id.isin(complete_ids(e))&e.criterion.eq(criterion)&e.result.isin(['Pass','Fail'])].copy()
 valid['period']=valid.service_date.dt.to_period(freq).dt.start_time
 summary=valid.groupby('period').result.agg(Passed=lambda s:s.eq('Pass').sum(),Assessed='size')
 periods=pd.period_range(bounds[0],bounds[1],freq=freq).start_time
 summary=summary.reindex(periods);summary['Rate']=summary.Passed/summary.Assessed
 fig=go.Figure()
 fig.add_scatter(x=periods,y=summary.Rate,mode='lines+markers',name='Pass rate',line=dict(color='#2872A5',width=2),marker=dict(size=7),customdata=summary[['Passed','Assessed']].to_numpy(),hovertemplate='%{x|%d %b %Y}<br>Pass rate: %{y:.1%}<br>Passed: %{customdata[0]:.0f}<br>Assessed: %{customdata[1]:.0f}<extra></extra>',connectgaps=False)
 below=summary.loc[summary.Rate.lt(target)]
 if len(below):fig.add_scatter(x=below.index,y=below.Rate,mode='markers',marker=dict(color='#B42328',size=9),name='Below target',showlegend=False,hovertemplate='Below target: %{y:.1%}<extra></extra>')
 fig.add_hline(y=target,line=dict(color='#D97706',dash='dash',width=2),annotation_text=f'Internal Beta Evaluation Target {target:.0%}',annotation_position='top left',annotation_font=dict(size=10,color='#9A5A06'))
 latest=summary.Rate.dropna();label=f'Latest {latest.iloc[-1]:.1%}' if len(latest) else 'Latest N/A'
 fig.add_annotation(x=1,y=.02,xref='paper',yref='paper',text=label,showarrow=False,xanchor='right',font=dict(size=11,color='#253746'))
 fig.update_layout(height=height,margin=dict(l=34,r=8,t=22,b=32),showlegend=False,font=dict(family='Arial',size=10),paper_bgcolor='white',plot_bgcolor='white')
 fig.update_yaxes(range=[0,1.06],tickvals=[0,.25,.5,.75,1],ticktext=['0%','25%','50%','75%','100%'],title=None)
 fig.update_xaxes(title=None,tickformat='%d %b' if grain!='Month' else '%b %Y')
 return fig

def definition_rows():
 from src.master_catalog import metric_table
 return metric_table()


def signal_scope(u,kind):
 if kind in ['Safety rules',SAFETY_VIEW]:return u.loc[u['Safety rule triggered'].eq('Yes')]
 if kind in ['Potential information gaps',GAP_VIEW]:return u.loc[u['Potential gap candidate'].fillna(False)]
 return u


def signal_counts(u,kind):
 field='Safety rule triggered' if kind in ['Safety rules',SAFETY_VIEW] else 'Potential gap candidate'
 rows=[]
 for topic,g in u.groupby('topic'):
  known=g[field].isin(['Yes','No']) if kind in ['Safety rules',SAFETY_VIEW] else g[field].notna()
  matches=g[field].eq('Yes') if kind in ['Safety rules',SAFETY_VIEW] else g[field].fillna(False)
  n=int(matches.sum());d=int(known.sum())
  rows.append({'Topic':topic,'Questions':len(g),'Recorded':d,'Cases':n if d else float('nan'),'Share':n/len(g) if d==len(g) and len(g) else float('nan')})
 return pd.DataFrame(rows,columns=['Topic','Questions','Recorded','Cases','Share'])


def period_targets(e,targets=None,agent='All'):
 targets=targets or TARGETS;rows=[];assessed=complete_ids(e);valid=applicable(e).loc[lambda d:d.unit_id.isin(assessed)&d.result.isin(['Pass','Fail'])]
 for criterion in m.CRITERIA:
  measure=valid.loc[valid.criterion.eq(criterion)];n=measure.loc[measure.result.eq('Pass'),'unit_id'].nunique();d=len(assessed);target=targets[criterion]
  status='N/A' if not d else 'Below' if n/d<target else 'Met'
  rows.append({'Measure':criterion,'Questions Passed':n if d else 'N/A','Questions Assessed':d if d else 'N/A','Pass Rate':f'{n/d:.1%}' if d else 'N/A','Target':f'{target:.0%}','Status':status})
 return pd.DataFrame(rows)


def failure_dimensions(valid,failed):
 rows=[]
 assessed=valid.unit_id.nunique()
 for criterion in m.CRITERIA:
  n=failed.loc[failed.criterion.eq(criterion),'unit_id'].nunique()
  rows.append({'Measure':criterion,'Questions Failed':n if assessed else 'N/A','Questions Assessed':assessed if assessed else 'N/A','Failure Rate':f'{n/assessed:.1%}' if assessed else 'N/A'})
 return pd.DataFrame(rows)


def compare_periods(before,after):
 for col in ['source','version']:
  left=set(before[col]);right=set(after[col])
  if len(left)>1 or len(right)>1 or left and right and left!=right:raise ValueError('Compare the same evaluator and evaluation-rule version only.')
 before=before.loc[before.unit_id.isin(complete_ids(before))]
 after=after.loc[after.unit_id.isin(complete_ids(after))]
 pairs=set(zip(before.agent,before.criterion))&set(zip(after.agent,after.criterion));rows=[]
 for criterion in m.CRITERIA:
  permitted={a for a,c in pairs if c==criterion and c in criteria_for(a)}
  cells=[]
  for data in [before,after]:
   scope=data.loc[data.agent.isin(permitted)&data.criterion.eq(criterion)&data.result.isin(['Pass','Fail'])]
   cells.append((int(scope.result.eq('Pass').sum()),len(scope)))
  (bn,bd),(an,ad)=cells
  rows.append({'Measure':criterion,'Matched functions':len(permitted),'Before':f'{bn/bd:.1%} ({bn}/{bd})' if bd else 'N/A','After':f'{an/ad:.1%} ({an}/{ad})' if ad else 'N/A','Change (pp)':f'{(an/ad-bn/bd)*100:+.1f}' if ad and bd else 'N/A'})
 return pd.DataFrame(rows)
