"""Business-focused pages refined after the 4 December review.

Native slicers, tables, bars, reference lines and dedicated drillthrough screens.
"""
import pandas as pd
import streamlit as st
from src import answerability_model as m
from src import review_model as r
from src import ga_assessment as ga

CONTROL_KEYS=['rv_dates','rv_grain','rv_agent','rv_version','rv_phase','rv_topic','rv_outcome','rv_reason','rv_dimension','rv_ops_view']

def open_view(ui,kind,payload=None):
 st.session_state.review_saved={k:st.session_state[k] for k in CONTROL_KEYS if k in st.session_state}
 ui.open_detail('review_detail',(kind,payload))

def reset():
 u,e=r.data()
 defaults={'rv_dates':m.default_bounds(u,e),'rv_grain':'Week','rv_agent':'All','rv_version':'mock-v1','rv_phase':'All','rv_topic':'All','rv_outcome':'All','rv_reason':'All','rv_dimension':'All'}
 st.session_state.update(defaults);st.session_state.review_saved=defaults.copy()
 st.session_state.report_epoch=st.session_state.get('report_epoch',0)+1

def restore():
 for k,v in st.session_state.get('review_saved',{}).items():
  if k not in st.session_state:st.session_state[k]=v

def remember():
 st.session_state.review_saved={k:st.session_state[k] for k in CONTROL_KEYS if k in st.session_state}

def select(label,values,key,**kwargs):
 if key in st.session_state and st.session_state[key] not in values:st.session_state[key]=values[0]
 return st.selectbox(label,values,key=key,**kwargs)

def filters(ops=False):
 restore();u,e=r.data();default=m.default_bounds(u,e)
 if 'rv_dates' not in st.session_state:st.session_state.rv_dates=default
 earliest=u.service_date.min().date();latest=max(u.service_date.max(),e.evaluation_date.max()).date()
 a,b,c,d=st.columns([3,2,2,2],vertical_alignment='bottom')
 with a:dates=st.date_input('Reporting dates (source UTC)',value=st.session_state.rv_dates,min_value=earliest,max_value=latest,key='rv_dates',help='Any available start/end dates. Latest three months is only the initial/reset default. Questions define the cohort; latest assessments available by end date.')
 with b:grain=select('Time granularity',['Day','Week','Month'],'rv_grain',index=1 if 'rv_grain' not in st.session_state else 0)
 with c:agent=select('AI component',['All',*sorted(u.agent.unique())],'rv_agent',help='The system component assigned to a question; sometimes called an agent.')
 with d:st.button('Clear filters',on_click=reset,width='stretch')
 def context_changed():
  version=st.session_state.get('rv_version','mock-v1');phase=st.session_state.get('rv_phase','All')
  base=u.loc[u.criteria_version.eq(version)]
  if phase!='All':base=base.loc[base.phase.eq(phase)]
  bounds=st.session_state.get('rv_dates',default)
  if len(base) and (len(bounds)!=2 or m.window(base,bounds).empty):st.session_state.rv_dates=m.default_bounds(base)
 a,b,c,d=st.columns([2,2,3,3])
 with a:version=select('Assessment rules',['mock-v1','judge-v2'],'rv_version',on_change=context_changed,help='Different evaluation rule versions are kept separate. Both sets contain synthetic records.')
 with b:phase=select('Test / service stage',['All',*sorted(u.phase.unique())],'rv_phase',on_change=context_changed,help='All stages, including the Production-shaped fixture, are mock data; no production feed.')
 if len(dates)!=2:st.info('Select both a start date and an end date.');return None
 cohort,ev=m.select_data(u,e,dates,version,phase,agent)
 with c:topic=select('Topic',['All',*sorted(cohort.topic.unique())],'rv_topic')
 with d:
  if ops:dimension=select('Quality measure',['All',*m.CRITERIA],'rv_dimension')
  else:outcome=select('How the question was handled',['All',*r.OUTCOMES],'rv_outcome')
 if topic!='All':cohort=cohort.loc[cohort.topic.eq(topic)]
 if not ops and outcome!='All':cohort=cohort.loc[cohort['Reporting outcome'].eq(outcome)]
 ev=ev.loc[ev.unit_id.isin(cohort.unit_id)]
 if ops and dimension!='All':ev=ev.loc[ev.criterion.eq(dimension)]
 ev=ev.loc[ev.source.eq('LLM Judge')]
 remember()
 return cohort,ev,tuple(dates),grain

def title(text,help=None):st.markdown('**'+text+'**',help=help)

def case_data(u,e):
 # Full case detail retains independent historical source assessments; no review KPI is inferred.
 _,all_e=r.data()
 bounds=st.session_state['rv_dates']
 version=st.session_state.get('rv_version','mock-v1')
 full=m.current(all_e,bounds[1],version).merge(u,on=['unit_id','agent'],validate='many_to_one')
 data=m.evidence(u,full).rename(columns={'Response outcome':'Source outcome (illustrative label)','Review status':'Historical review signal (KIV)'})
 # Preserve original responses and verdicts; add separate source signals.
 extra=u.set_index('unit_id')
 for name in ['Reporting outcome','Original topic','Safety rule triggered','Handling defect','Fallback signal','Potential gap candidate']:
  data[name]=data['Case ID'].map(extra[name])
 return data

def cases(ui,u,e,height=205):
 data=case_data(u,e)
 a,b=st.columns([6,1],vertical_alignment='center');a.markdown('**Actual Questions and Responses**',help='Synthetic examples only. Stable question/response ID; repeated wording is not deduplicated. Original text and independent source signals remain available in full case detail.')
 identity=str(st.session_state.get('report_epoch',0))+'_'+str(st.session_state.report_page)
 event=st.dataframe(data[['Case ID','Parent Question','AI Response','Topic','Reporting outcome','Agent','Date']],height=height,width='stretch',hide_index=True,on_select='rerun',selection_mode='single-row-required',key='review_cases_'+identity,row_height=30,column_config={'Parent Question':st.column_config.TextColumn(width=310),'AI Response':st.column_config.TextColumn(width=370),'Reporting outcome':st.column_config.TextColumn(width=220)})
 chosen=data.iloc[event.selection.rows[0]].to_dict() if event.selection.rows and event.selection.rows[0]<len(data) else None
 b.button('View case',width='stretch',disabled=chosen is None,on_click=open_view,args=(ui,'case',chosen))


def answerability(ui):
 result=filters()
 if result is None:return
 u,e,dates,grain=result
 total=len(u);summary=r.outcome_counts(u)
 ui.metrics([('Questions received',total,'Unique question/response IDs in the selected question-date cohort; final reporting unit pending business confirmation.'),('Conversations',u.conversation_id.nunique(),'Distinct conversation IDs in the same cohort; not interchangeable with questions.'),('Answered',int(summary.loc[r.OUTCOMES[0],'Questions']),'Direct and conditional answers; provisional primary classification.'),('Fallback responses',int(summary.loc[r.OUTCOMES[1],'Questions']),'Explicit source outcome only; not automatically a failure or knowledge gap.')])
 a,b=st.columns([4,7])
 with a:ui.matrix('How questions were handled',summary,target='rv_outcome',height=180,compact=True)
 with b:
  matrix=pd.crosstab(u.topic,u['Reporting outcome']).reindex(columns=r.OUTCOMES,fill_value=0)
  matrix.columns=['Answered','Fallback','Safety / scope decline','Unable · potential gap','Other']
  ui.matrix('Topics that need answerability attention',matrix,target='rv_topic',height=180,compact=True,top_margin=50)
 st.caption('Each question has one primary outcome; all outcomes total 100%. Partial / conditional answers count as Answered provisionally. Safety triggers and defects are separate case fields. Potential gaps are not confirmed causes.')
 cases(ui,u,e,height=160)
 st.caption('Synthetic question-date cohort only. Topic labels align with Parent Needs through documented aliases; no record-level join to GA or Main conversation logs. Use View case for full text, source labels and safety signals.')


def performance_table(u,e):
 a=r.performance(e);rows=[]
 for agent in sorted(u.agent.unique()):
  row={'AI component':agent}
  for dimension in m.CRITERIA:
   cell=a.loc[a.agent.eq(agent)&a.criterion.eq(dimension)]
   row[dimension]=f'{cell.iloc[0]["Pass rate"]:.1%} ({int(cell.iloc[0].Passed)}/{int(cell.iloc[0].Evaluated)})' if len(cell) else 'N/A'
  rows.append(row)
 return pd.DataFrame(rows,columns=['AI component',*m.CRITERIA])


def operations(ui,tables,legacy):
 restore()
 view=st.segmented_control('Operations view',['Evaluation performance','Failure investigation','Service operations'],default=st.session_state.get('rv_ops_view','Evaluation performance'),key='rv_ops_view') or 'Evaluation performance'
 if view=='Service operations':
  bounds=legacy._available_date_bounds(tables);a,b,c=st.columns([3,2,2],vertical_alignment='bottom')
  with a:dates=st.date_input('Reporting dates (source UTC)',value=bounds,min_value=bounds[0],max_value=bounds[1],key='service_dates')
  with b:grain=st.selectbox('Time granularity',['Day','Week','Month'],index=1,key='service_grain')
  with c:st.button('Clear filters',on_click=lambda:st.session_state.update(service_dates=bounds,service_grain='Week'),width='stretch')
  if len(dates)==2:
   with st.container(key='service_operations'):ui.operations(tables,dates,grain)
  return
 result=filters(ops=True)
 if result is None:return
 u,e,dates,grain=result
 valid=e.loc[e.result.isin(['Pass','Fail'])];failed=valid.loc[valid.result.eq('Fail')];eligible=int(u.eligible.sum());evaluated=valid.unit_id.nunique()
 if view=='Evaluation performance':
  ui.metrics([('Eligible questions',eligible,'Selected eligible question/response units.'),('AI-assessed questions',evaluated,'Unique units with any valid automated Judge assessment; not criterion count.'),('Assessment coverage',ui.fraction(evaluated,eligible),'Assessed distinct questions / eligible question units.'),('Passed assessments',int(valid.result.eq('Pass').sum()),'Current valid criterion evaluations; one question may have several criteria.'),('Failed assessments',len(failed),'Current failed criterion evaluations; distinct from failed-question count.')])
  a,b=st.columns([7,4])
  with a:
   title('AI pass rates over time',help='Pass / (Pass + Fail), recalculated from all applicable records in each period. Automated evaluator (LLM Judge) results only. N/A is excluded, never counted as zero. Select one AI component for its trend. Provisional reference lines are not approved standards.')
   st.plotly_chart(r.trend(e,grain,dates,st.session_state.get('review_targets'),height=245),width='stretch',config=dict(displayModeBar=False))
  with b:
   title('Performance by AI component',help='Pass percentage and passed / valid assessment counts for each applicable criterion. Unsupported combinations remain N/A.')
   st.dataframe(performance_table(u,e),height=245,width='stretch',hide_index=True,row_height=37)
  targets=st.session_state.get('review_targets',r.TARGETS)
  target_labels=', '.join(f'{name} {value:.0%}' for name,value in targets.items())
  st.caption(f'Configured provisional targets: {target_labels}; pending confirmation. Edit in Targets & definitions. UTC question dates; assessments latest as of end date. Missing / inapplicable criteria remain N/A.')
  a,b=st.columns([2,7]);a.button('Investigate failures',width='stretch',on_click=lambda:st.session_state.update(rv_ops_view='Failure investigation'));b.caption('Manual quality checks: KIV — awaiting the Post-Ops sampling template, review process and final sign-off rules.')
 else:
  reason=st.session_state.get('rv_reason','All')
  links=m.reasons(e,'LLM Judge')
  a,b,c=st.columns([4,4,4])
  with a:ui.chart('Why responses did not meet requirements',ui.bars(links.head(6),'reason','Questions',ui.COLOURS[2]),height=185,key='review_failreasons',target='rv_reason')
  if reason!='All':
   selected=failed.loc[failed.reason.str.split(';').map(lambda labels:reason in [s.strip() for s in labels] or reason=='Unclassified / not supplied' and not any(s.strip() for s in labels))]
   ids=set(selected.unit_id)
  else:ids=set(failed.unit_id)
  scoped=u.loc[u.unit_id.isin(ids)]
  with b:ui.chart('Affected topics · failed questions',ui.bars(ui.counts(scoped,'topic','Questions'),'topic','Questions'),height=185,key='review_failtopics',target='rv_topic')
  with c:ui.chart('Affected AI components',ui.bars(ui.counts(scoped,'agent','Questions'),'agent','Questions'),height=185,key='review_failagents',target='rv_agent')
  st.caption(f'{len(failed)} failed assessments / {len(valid)} valid assessments; {len(ids)} selected failed questions. Reasons may overlap and remain AI-suggested; no human-confirmed root causes inferred. Selected reason: {reason}. Missing reason codes remain unclassified.')
  cases(ui,scoped,e.loc[e.unit_id.isin(ids)],height=170)
  st.caption('A failed assessment does not establish a knowledge gap. Appropriate safety refusals are not automatically failures. Review requirements are KIV pending Post-Ops input.')
 remember()


def detail(ui,payload):
 kind,data=payload
 a,b=st.columns([6,1]);a.subheader({'signals':'Safety Rules & Potential Information Gaps','case':'Actual Question and Response','definitions':'Metric Definitions & Provisional Targets','ga':'GA Metric Assessment'}[kind]);b.button('Back to report',on_click=ui.close_detail,width='stretch')
 if kind=='signals':
  st.caption('Explicit source flags only. Appropriate refusal, rule trigger and handling defect are different concepts. No trigger flag is inferred from response wording. Candidate gaps remain unvalidated.')
  rows=[]
  for topic,g in data.groupby('topic'):
   row={'Topic':topic,'Questions':len(g),'Potential gap candidates':int(g['Potential gap candidate'].sum())}
   for label,field in [('Rule triggers','Safety rule triggered'),('Handling defects','Handling defect'),('Fallback signals','Fallback signal')]:
    known=g[field].isin(['Yes','No']).sum();n=g[field].eq('Yes').sum();row[label]=f'{n}/{known}' if known else 'N/A'
   rows.append(row)
  ui.matrix('Topics with safety or information signals',pd.DataFrame(rows).set_index('Topic'),target='rv_topic',height=360,compact=True)
  st.caption('Signal n/N = flagged questions / questions with a recorded flag. Potential gap candidates are illustrative, not confirmed gaps. Select a topic then Back to report to inspect its questions.')
 elif kind=='case':
  st.caption('MOCK DATA — FOR DESIGN REVIEW. Full original source text; no production conversations.')
  with st.container(height=620,border=True):
   st.markdown('#### Parent Question');st.write(data['Parent Question']);st.markdown('#### AI Response');st.write(data['AI Response'])
   for key,value in data.items():
    if key not in ['Parent Question','AI Response']:st.write(f'**{key}:** {value}')
 elif kind=='ga':
  st.caption('Original GA exports not available in this checkout. Standard concepts are not proof of production instrumentation. Empty UAT reports do not establish missing production events.')
  st.dataframe(ga.table(),height=570,width='stretch',hide_index=True,column_config={c:st.column_config.TextColumn(width='large') for c in ga.table().columns})
 else:
  st.caption('Provisional meeting targets — pending confirmation; not industry benchmarks. Manual quality checks remain KIV pending Post-Ops.')
  cols=st.columns(3);targets=st.session_state.get('review_targets',r.TARGETS).copy()
  for col,criterion in zip(cols,m.CRITERIA):
   with col:targets[criterion]=st.number_input(criterion+' target (%) · provisional',min_value=0.,max_value=100.,value=float(targets[criterion]*100),step=1.,key='target_'+criterion)/100
  st.session_state.review_targets=targets
  st.dataframe(r.definition_rows(),height=490,width='stretch',hide_index=True,column_config={c:st.column_config.TextColumn(width='large') for c in r.definition_rows().columns})
