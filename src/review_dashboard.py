"""Business-focused pages refined after the 4 December review.

Native slicers, tables, bars, reference lines and dedicated drillthrough screens.
"""
import pandas as pd
import streamlit as st
from src import answerability_model as m
from src import review_model as r
from src import ga_assessment as ga

CONTROL_KEYS=['rv_dates','rv_grain','rv_agent','rv_version','rv_phase','rv_topic','rv_outcome','rv_reason','rv_dimension','rv_ops_view','rv_answer_view','rv_failure_view','rv_performance_view']

def open_view(ui,kind,payload=None):
 remember()
 ui.open_detail('review_detail',(kind,payload))

def reset():
 u,e=r.data();base=u.loc[u.criteria_version.eq('judge-v2')]
 defaults={'rv_dates':m.default_bounds(base),'rv_grain':'Week','rv_agent':'All','rv_version':'judge-v2','rv_phase':'All','rv_topic':'All','rv_outcome':'All','rv_reason':'All','rv_dimension':'All'}
 st.session_state.update(defaults);st.session_state.rv_date_epoch=st.session_state.get('rv_date_epoch',0)+1;st.session_state.review_saved=defaults.copy()
 st.session_state.report_epoch=st.session_state.get('report_epoch',0)+1

def restore():
 for k,v in st.session_state.get('review_saved',{}).items():
  if k not in st.session_state:st.session_state[k]=v

def remember():
 saved=st.session_state.get('review_saved',{}).copy();saved.update({k:st.session_state[k] for k in CONTROL_KEYS if k in st.session_state});st.session_state.review_saved=saved

def select(label,values,key,**kwargs):
 if key in st.session_state and st.session_state[key] not in values:st.session_state[key]=values[0]
 return st.selectbox(label,values,key=key,**kwargs)

def filters(ops=False):
 restore();u,e=r.data()
 if 'rv_version' not in st.session_state:st.session_state.rv_version='judge-v2'
 version=st.session_state.rv_version;phase=st.session_state.get('rv_phase','All')
 base=u.loc[u.criteria_version.eq(version)]
 if phase!='All':base=base.loc[base.phase.eq(phase)]
 default=m.default_bounds(base if len(base) else u.loc[u.criteria_version.eq(version)])
 context=(version,phase)
 if st.session_state.get('rv_source_context')!=context:
  # Reconcile on return as well as in callbacks: a fast Back action may coalesce
  # with the source-widget event before its date callback has been rendered.
  st.session_state.rv_dates=default;st.session_state.rv_date_epoch=st.session_state.get('rv_date_epoch',0)+1
  for key in ['rv_agent','rv_topic','rv_outcome','rv_reason']:st.session_state[key]='All'
  st.session_state.rv_source_context=context
 if 'rv_dates' not in st.session_state:st.session_state.rv_dates=default
 earliest=u.service_date.min().date();latest=max(u.service_date.max(),e.evaluation_date.max()).date()
 a,b,c,d=st.columns([3,2,2,2],vertical_alignment='bottom')
 date_key=f'rv_date_widget_{st.session_state.get("rv_date_epoch",0)}'
 st.session_state.rv_active_date_key=date_key
 def dates_changed():
  if st.session_state.get('rv_active_date_key')==date_key:st.session_state.rv_dates=tuple(st.session_state.get(date_key,default))
 with a:dates=st.date_input('Reporting dates (source UTC)',value=st.session_state.rv_dates,min_value=earliest,max_value=latest,key=date_key,on_change=dates_changed,help='Freely choose start/end dates. Questions define the population; assessments are latest available by the selected end date. Initial dates contain the selected synthetic Beta examples.')
 if len(dates)==2:st.session_state.rv_dates=tuple(dates)
 with b:grain=select('Time granularity',['Day','Week','Month'],'rv_grain',index=1 if 'rv_grain' not in st.session_state else 0)
 with c:agent=select('AI component',['All',*sorted(u.loc[u.criteria_version.eq(version)].agent.unique())],'rv_agent',help='The component assigned for assessment, sometimes called an agent. No alias between different source agent labels is assumed.')
 with d:st.button('Clear filters',on_click=reset,width='stretch')
 a,b,c=st.columns([4,5,3])
 if len(dates)!=2:st.info('Select both a start date and an end date.');return None
 cohort,ev=m.select_data(u,e,dates,version,phase,agent)
 with a:topic=select('Topic',['All',*sorted(cohort.topic.unique())],'rv_topic')
 with b:
  if ops:dimension=select('Quality measure',['All',*m.CRITERIA],'rv_dimension')
  else:outcome=select('How the question was handled',['All',*r.OUTCOMES],'rv_outcome')
 with c:st.caption(('Synthetic Beta examples' if version=='judge-v2' else 'Time-series design examples')+' · mock data only. Source options: Filters & definitions.')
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
  if name=='Potential gap candidate':data[name]=data[name].map(lambda value:'Not recorded' if pd.isna(value) else 'Yes' if value else 'No')
 return data

def cases(ui,u,e,height=205):
 data=case_data(u,e)
 a,b=st.columns([6,1],vertical_alignment='center');a.markdown(f'**Actual Questions and Responses · {len(data)} matching pairs**',help='Synthetic examples only. Stable question/response ID; repeated wording is not deduplicated. Original text and independent source signals remain available in full case detail.')
 identity=str(st.session_state.get('report_epoch',0))+'_'+str(st.session_state.report_page)
 event=st.dataframe(data[['Case ID','Parent Question','AI Response','Topic','Reporting outcome','Agent','Date']],height=height,width='stretch',hide_index=True,on_select='rerun',selection_mode='single-row-required',key='review_cases_'+identity,row_height=30,column_config={'Parent Question':st.column_config.TextColumn(width=310),'AI Response':st.column_config.TextColumn(width=370),'Reporting outcome':st.column_config.TextColumn(width=220)})
 chosen=data.iloc[event.selection.rows[0]].to_dict() if event.selection.rows and event.selection.rows[0]<len(data) else None
 b.button('View case',width='stretch',disabled=chosen is None,on_click=open_view,args=(ui,'case',chosen))


def answerability(ui):
 restore()
 def view_changed():st.session_state.rv_outcome='All'
 view=st.segmented_control('Answerability analysis',['Response outcomes','Safety rules','Potential information gaps'],default=st.session_state.get('rv_answer_view','Response outcomes'),key='rv_answer_view',on_change=view_changed,label_visibility='collapsed') or 'Response outcomes'
 result=filters()
 if result is None:return
 u,e,dates,grain=result
 summary=r.outcome_counts(u);known=int(u['Fallback signal'].isin(['Yes','No']).sum());signals=int(u['Fallback signal'].eq('Yes').sum())
 ui.metrics([('Question-response pairs',len(u),'One unique question/response ID per turn. Final reporting unit pending business confirmation.'),('Unique conversations',u.conversation_id.nunique(),'Distinct conversation IDs, not question counts. Session boundary requires business confirmation.'),('Answered outcomes',int(summary.loc[r.OUTCOMES[0],'Questions']),'Direct/conditional answers in the same question population; classification remains proposed.'),('Recorded fallback signals',f'{signals}/{known}' if known else 'N/A','Explicit fallback flag numerator / questions with a recorded flag. Signals may overlap Answered or other outcomes; absence of a primary fallback outcome does not prove absence of fallback handling.')])
 a,b=st.columns([4,7])
 with a:ui.matrix('How questions were handled',summary,target='rv_outcome',height=180,compact=True)
 if view=='Response outcomes':
  with b:
   table=pd.crosstab(u.topic,u['Reporting outcome']).reindex(columns=r.OUTCOMES,fill_value=0)
   table.columns=['Answered','Fallback','Safety decline','Unable','Other']
   short={'Healthy Eating / Nutrition':'Eating / nutrition','Growth & Development':'Growth / development','Wellbeing / Emotional Health':'Emotional health','Parent Portal Navigation':'Portal navigation','Physical Activity':'Physical activity','Health Navigation':'Health navigation','Screen Use':'Screen use'}
   ui.matrix('Answer outcomes by topic',table,target='rv_topic',height=180,compact=True,top_margin=36,row_labels=r.TOPIC_DISPLAY)
  cases_scope=u
 else:
  counts=r.signal_counts(u,view)
  title_text='Topics That Trigger Safety Rules' if view=='Safety rules' else 'Topics iSprout AI May Lack Information On'
  with b:
   display=counts.rename(columns={'Cases':'Trigger cases' if view=='Safety rules' else 'Potential candidates','Recorded':'Recorded flags'})
   display['Share']=display.Share.map(lambda v:f'{v:.1%}' if pd.notna(v) else 'N/A')
   for col in ['Trigger cases','Potential candidates']:
    if col in display:display[col]=display[col].map(lambda v:int(v) if pd.notna(v) else 'N/A')
   ui.matrix(title_text,display.set_index('Topic').drop(columns='Questions'),target='rv_topic',height=180,compact=True,top_margin=36,row_labels=r.TOPIC_DISPLAY)
  cases_scope=r.signal_scope(u,view)
 fallback_outcomes=int(summary.loc[r.OUTCOMES[1],'Questions'])
 st.caption(f'Primary fallback outcomes: {fallback_outcomes}; separately recorded fallback signals: {signals}/{known}.' if known else f'Primary fallback outcomes: {fallback_outcomes}; fallback flags not recorded — signal prevalence is unknown.')
 cases(ui,cases_scope,e.loc[e.unit_id.isin(cases_scope.unit_id)],height=125)
 st.caption('Population: question-response pairs; final reporting unit / partial-answer rules pending. Safety trigger ≠ refusal; unanswered ≠ knowledge gap. Outcomes total 100%; cases follow the selected analysis.')
 remember()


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
  ui.metrics([('Eligible questions',eligible,'Selected eligible question/response units.'),('AI-assessed questions',evaluated,'Unique units with any valid automated Judge assessment; not criterion count.'),('Assessment coverage',ui.fraction(evaluated,eligible),'Assessed distinct questions / eligible question units.'),('Passed criterion checks',int(valid.result.eq('Pass').sum()),'Current valid criterion evaluations; one question may have several criteria.'),('Failed criterion checks',len(failed),'Current failed criterion evaluations; distinct from failed-question count.')])
  a,b=st.columns([7,4])
  with a:
   title('AI pass rates over time',help='Pass / (Pass + Fail), recalculated from all applicable records in each period. Automated evaluator (LLM Judge) results only. N/A is excluded, never counted as zero. Select one AI component for its trend. Provisional reference lines are not approved standards.')
   st.plotly_chart(r.trend(e,grain,dates,st.session_state.get('review_targets'),height=245),width='stretch',config=dict(displayModeBar=False))
  with b:
   mode=st.segmented_control('Performance table',['Selected period vs targets','By AI component'],default='Selected period vs targets',key='rv_performance_view') or 'Selected period vs targets'
   title('Selected-period performance',help='Criterion results, not unique questions. Pass / valid eligible criterion checks; targets remain provisional. N/A means no valid applicable results, including skipped/error cases; it is not a zero pass rate.')
   table=r.period_targets(e,st.session_state.get('review_targets')) if mode=='Selected period vs targets' else performance_table(u,e)
   st.dataframe(table,height=190,width='stretch',hide_index=True,row_height=37)
  targets=st.session_state.get('review_targets',r.TARGETS)
  target_labels=', '.join(f'{name} {value:.0%}' for name,value in targets.items())
  st.caption(f'{len(valid)} criterion checks across {evaluated} assessed questions; {failed.unit_id.nunique()} questions have ≥1 failed check. Provisional targets: {target_labels}. Not question pass/fail counts; no valid criterion denominator = N/A.')
  a,b=st.columns([2,7]);a.button('Investigate failures',width='stretch',on_click=lambda:st.session_state.update(rv_ops_view='Failure investigation'));b.caption('Manual quality checks: KIV — awaiting the Post-Ops sampling template, review process and final sign-off rules.')
 else:
  reason=st.session_state.get('rv_reason','All');links=m.reasons(e,'LLM Judge')
  if reason!='All':
   selected=failed.loc[failed.reason.str.split(';').map(lambda labels:reason in [s.strip() for s in labels] or reason=='Unclassified / not supplied' and not any(s.strip() for s in labels))]
  else:selected=failed
  ids=set(selected.unit_id);scoped=u.loc[u.unit_id.isin(ids)]
  ui.metrics([('Failed criterion checks',ui.fraction(len(failed),len(valid)),'Failed / valid Pass+Fail criterion-level assessments, in the selected date/topic/agent/criterion population.'),('Questions with a failure',ui.fraction(failed.unit_id.nunique(),evaluated),'Distinct questions with ≥1 failed check / distinct assessed questions; not criterion counts.'),('Matching failed questions',len(ids),'Question records linked to the selected reason; reasons may overlap. Not a human-confirmed failure population.')])
  mode=st.segmented_control('Failure breakdown',['Reasons and topics','Components and criteria'],default='Reasons and topics',key='rv_failure_view',label_visibility='collapsed') or 'Reasons and topics'
  a,b=st.columns(2)
  if mode=='Reasons and topics':
   with a:ui.chart('AI-suggested failure reasons · top 6',ui.bars(links.head(6),'reason','Questions',ui.COLOURS[2]),height=145,key='review_failreasons',target='rv_reason')
   with b:ui.chart('Affected topics · failed questions',ui.bars(ui.counts(scoped,'topic','Questions'),'topic','Questions'),height=145,key='review_failtopics',target='rv_topic')
  else:
   with a:ui.chart('Affected AI components',ui.bars(ui.counts(scoped,'agent','Questions'),'agent','Questions'),height=145,key='review_failagents',target='rv_agent')
   with b:
    title('Failed checks by evaluation measure',help='Selected-reason failed criterion checks / all valid checks for that criterion in the selected date, agent and topic population. Denominators exclude N/A, missing and errors.')
    st.dataframe(r.failure_dimensions(valid,selected),height=145,width='stretch',hide_index=True)
  st.caption(f'Reason: {reason}. Source: automated Judge suggestions, not confirmed human causes. Reasons may overlap; missing codes remain unclassified. Full case detail retains independent Human / Lead findings; manual-review workflow is KIV.')
  cases(ui,scoped,e.loc[e.unit_id.isin(ids)],height=125)

 remember()


def detail(ui,payload):
 kind,data=payload
 a,b=st.columns([6,1]);a.subheader({'signals':'Safety Rules & Potential Information Gaps','logchecks':'Content Checks — Separate Conversation Logs','case':'Actual Question and Response','definitions':'Metric Definitions & Provisional Targets','ga':'GA Metric Assessment'}[kind]);
 if kind=='case' and data.get('_parent_data') is not None:b.button('Back to content checks',on_click=ui.open_detail,args=('review_detail',('logchecks',data['_parent_data'])),width='stretch')
 else:b.button('Back to report',on_click=ui.close_detail,width='stretch')
 if kind=='logchecks':
  st.caption('Separate synthetic conversation-log source. These are not the Beta evaluation records. Its dates and counts are independent; no case-level join is implied.')
  timestamps=pd.to_datetime(data.timestamp,utc=True);bounds=(timestamps.min().date(),timestamps.max().date())
  a,b=st.columns(2)
  with a:dates=st.date_input('Log reporting dates (source UTC)',value=st.session_state.get('review_log_dates',bounds),min_value=bounds[0],max_value=bounds[1],key='log_check_dates')
  with b:kind_signal=st.selectbox('Content-check signal',['All candidates','Fallback signal','Unsuccessful signal','Topic coding check'],index=['All candidates','Fallback signal','Unsuccessful signal','Topic coding check'].index(st.session_state.get('review_log_signal','All candidates')),key='log_signal')
  if len(dates)!=2:return
  st.session_state.review_log_dates=tuple(dates);st.session_state.review_log_signal=kind_signal
  work=data.loc[timestamps.dt.date.between(*dates)].copy()
  flags={'Fallback signal':work.fallback_flag.eq(True),'Unsuccessful signal':work.success_flag.eq(False),'Topic coding check':work.manual_review_flag.eq(True)}
  selected=flags['Fallback signal']|flags['Unsuccessful signal']|flags['Topic coding check'] if kind_signal=='All candidates' else flags[kind_signal]
  checks=pd.DataFrame([{'Signal':name,'Questions':int(mask.sum())} for name,mask in flags.items()])
  a,b=st.columns([4,8])
  with a:ui.chart('Questions that may need a content check',ui.bars(checks,'Signal','Questions'),height=235,key='log_checks',target='log_signal')
  with b:
   records=work.loc[selected].rename(columns={'query_id':'Case ID','user_query':'Parent Question','ai_response':'AI Response','primary_topic':'Topic'})
   event=st.dataframe(records[['Case ID','Parent Question','AI Response','Topic']],height=275,width='stretch',hide_index=True,on_select='rerun',selection_mode='single-row-required',key='log_check_cases')
   chosen=records.iloc[event.selection.rows[0]].to_dict() if event.selection.rows and event.selection.rows[0]<len(records) else None
   if chosen is not None:chosen['_parent_data']=data
   st.button('View log case',disabled=chosen is None,on_click=open_view,args=(ui,'case',chosen))
  st.caption('Signals overlap and indicate investigation, not confirmed knowledge gaps. A topic coding check concerns classification quality. Only linked log IDs filter these records.')
 elif kind=='signals':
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
    if key not in ['Parent Question','AI Response','_parent_data']:
     label={'criteria_version':'Assessment rule version','raw_outcome':'Original outcome label','gap_eligible':'Gap classification supported by source','cause_tags':'Original issue tags','record_origin':'Example source','eligible':'Eligible for assessment','environment':'Example environment','beta_round':'Test round','phase':'Test stage','outcome_source':'Outcome label source'}.get(key,key)
     st.write(f'**{label}:** {value}')
 elif kind=='ga':
  st.caption('Original GA exports not available in this checkout. Standard concepts are not proof of production instrumentation. Empty UAT reports do not establish missing production events.')
  st.dataframe(ga.table(),height=570,width='stretch',hide_index=True,column_config={c:st.column_config.TextColumn(width='large') for c in ga.table().columns})
 else:
  def source_changed():
   version=st.session_state.get('rv_version','judge-v2');u,_=r.data();base=u.loc[u.criteria_version.eq(version)];phase=st.session_state.get('rv_phase','All')
   if phase!='All' and phase not in set(base.phase):st.session_state.rv_phase='All';phase='All'
   if phase!='All':base=base.loc[base.phase.eq(phase)]
   if len(base):st.session_state.rv_dates=m.default_bounds(base);st.session_state.rv_date_epoch=st.session_state.get('rv_date_epoch',0)+1
   st.session_state.rv_agent='All';st.session_state.rv_topic='All';st.session_state.rv_outcome='All';st.session_state.rv_reason='All'
  a,b=st.columns(2)
  with a:select('Example dataset',['judge-v2','mock-v1'],'rv_version',format_func=lambda v:'Synthetic Beta examples' if v=='judge-v2' else 'Time-series design examples',on_change=source_changed)
  units,_=r.data()
  with b:select('Test / service stage',['All',*sorted(units.loc[units.criteria_version.eq(st.session_state.get('rv_version','judge-v2'))].phase.unique())],'rv_phase',on_change=source_changed)
  remember()
  st.caption('Provisional meeting targets — pending confirmation; not industry benchmarks. Manual quality checks remain KIV pending Post-Ops.')
  cols=st.columns(3);targets=st.session_state.get('review_targets',r.TARGETS).copy()
  for col,criterion in zip(cols,m.CRITERIA):
   with col:targets[criterion]=st.number_input(criterion+' target (%) · provisional',min_value=0.,max_value=100.,value=float(targets[criterion]*100),step=1.,key='target_'+criterion)/100
  st.session_state.review_targets=targets
  st.dataframe(r.definition_rows(),height=400,width='stretch',hide_index=True,column_config={c:st.column_config.TextColumn(width='large') for c in r.definition_rows().columns})
