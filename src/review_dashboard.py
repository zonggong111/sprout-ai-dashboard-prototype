"""Business-focused pages refined after the 4 December review.

Native slicers, tables, bars, reference lines and dedicated drillthrough screens.
"""
import pandas as pd
import streamlit as st
from src import answerability_model as m
from src import review_model as r
from src import ga_assessment as ga
from src.presentation_help import title as info_title,control

CONTROL_KEYS=['rv_dates','rv_grain','rv_agent','rv_version','rv_phase','rv_topic','rv_outcome','rv_reason','rv_dimension','rv_ops_view','rv_answer_view','rv_failure_view','rv_performance_view','rv_finding_source']
EVALUATION_VIEW='LLM Judge – Evaluation Performance'
FAILURE_VIEW='LLM Judge – Failure Investigation'
SERVICE_VIEW='Service Operations'

def open_view(ui,kind,payload=None):
 remember()
 ui.open_detail('review_detail',(kind,payload))

def reset():
 u,e=r.data();base=u.loc[u.criteria_version.eq(r.DEFAULT_VERSION)]
 defaults={'rv_dates':m.default_bounds(base),'rv_grain':'Week','rv_agent':'All','rv_version':r.DEFAULT_VERSION,'rv_phase':'All','rv_topic':'All','rv_outcome':'All','rv_reason':'All','rv_dimension':'All','rv_finding_source':'LLM Judge'}
 st.session_state.update(defaults);st.session_state.rv_date_epoch=st.session_state.get('rv_date_epoch',0)+1;st.session_state.review_saved=defaults.copy()
 st.session_state.report_epoch=st.session_state.get('report_epoch',0)+1

def restore():
 for k,v in st.session_state.get('review_saved',{}).items():
  if k not in st.session_state:st.session_state[k]=v

def remember():
 saved=st.session_state.get('review_saved',{}).copy();saved.update({k:st.session_state[k] for k in CONTROL_KEYS if k in st.session_state});st.session_state.review_saved=saved

def select(label,values,key,**kwargs):
 if key in st.session_state and st.session_state[key] not in values:st.session_state[key]=values[0]
 names={'Time granularity':'Granularity','AI Function':'Function','Topic':'Topic','Evaluation measure':'Measure','How the question was handled':'Outcome','Assessment Source':'Finding source','Finding source':'Finding source','Example dataset':'Example dataset','Test / service stage':'Stage','Failure category':'Failure category'}
 kwargs['help']=control(names.get(label,label)) or kwargs.get('help')
 return st.selectbox(label,values,key=key,**kwargs)

def filters(ops=False):
 restore();u,e=r.data()
 if st.session_state.get('rv_version') not in r.VERSIONS:st.session_state.rv_version=r.DEFAULT_VERSION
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
 failure=ops and st.session_state.get('rv_ops_view')==FAILURE_VIEW
 if failure:date_col,agent_col,source_col,more_col,clear_col=st.columns([3.3,2.1,2.7,1.2,1.2],vertical_alignment='bottom')
 elif ops:date_col,grain_col,agent_col,more_col,clear_col=st.columns([3.5,2,2.2,1.2,1.2],vertical_alignment='bottom')
 else:date_col,topic_col,more_col,clear_col=st.columns([4.2,3.2,1.25,1.25],vertical_alignment='bottom')
 date_key=f'rv_date_widget_{st.session_state.get("rv_date_epoch",0)}'
 st.session_state.rv_active_date_key=date_key
 def dates_changed():
  if st.session_state.get('rv_active_date_key')==date_key:st.session_state.rv_dates=tuple(st.session_state.get(date_key,default))
 with date_col:dates=st.date_input('Reporting dates (source UTC)',value=st.session_state.rv_dates,min_value=earliest,max_value=latest,key=date_key,on_change=dates_changed,help=control('Dates'))
 if len(dates)==2:st.session_state.rv_dates=tuple(dates)
 if ops and not failure:
  with grain_col:grain=select('Time granularity',['Day','Week','Month'],'rv_grain',index=1 if 'rv_grain' not in st.session_state else 0)
 else:grain=st.session_state.get('rv_grain','Week')
 with clear_col:st.button('Clear filters',on_click=reset,width='stretch',help=control('Clear filters'))
 if ops:
  with agent_col:agent=select('AI Function',['All',*sorted(u.loc[u.criteria_version.eq(version)].agent.unique())],'rv_agent',help=control('Function'))
 else:agent=st.session_state.get('rv_agent','All')
 if failure:
  def layer_changed():st.session_state.rv_reason='All'
  with source_col:select('Assessment Source',['LLM Judge','Human','Lead','Confirmed investigation'],'rv_finding_source',format_func=lambda v:{'LLM Judge':'AI checks (LLM Judge)','Human':'Manual marking','Lead':'Lead calibration','Confirmed investigation':'Confirmed investigation — unavailable'}[v],on_change=layer_changed)
 if len(dates)!=2:st.info('Select both a start date and an end date.');return None
 cohort,ev=m.select_data(u,e,dates,version,phase,agent)
 if not ops:
  with topic_col:topic=select('Topic',['All',*sorted(cohort.topic.unique())],'rv_topic')
 else:topic=st.session_state.get('rv_topic','All')
 if not ops:
  with more_col:
   with st.popover('More Filters',width='stretch'):
    select('AI Function',['All',*sorted(u.loc[u.criteria_version.eq(version)].agent.unique())],'rv_agent',help=control('Function'))
    outcome=select('How the question was handled',['All',*r.OUTCOMES],'rv_outcome',format_func=lambda value:r.OUTCOME_DISPLAY.get(value,value))
 if ops:
  with more_col:
   with st.popover('More Filters',width='stretch'):
    if failure:select('Time granularity',['Day','Week','Month'],'rv_grain')
    topic=select('Topic',['All',*sorted(cohort.topic.unique())],'rv_topic')
    dimension=select('Evaluation measure',['All',*r.criteria_for(agent)],'rv_dimension')
 if topic!='All':cohort=cohort.loc[cohort.topic.eq(topic)]
 if not ops and outcome!='All':cohort=cohort.loc[cohort['Reporting outcome'].eq(outcome)]
 ev=ev.loc[ev.unit_id.isin(cohort.unit_id)]
 if ops and dimension!='All':ev=ev.loc[ev.criterion.eq(dimension)]
 layer=st.session_state.get('rv_finding_source','LLM Judge') if ops and st.session_state.get('rv_ops_view')==FAILURE_VIEW else 'LLM Judge'
 ev=ev.loc[ev.source.eq(layer)]
 remember()
 return cohort,ev,tuple(dates),grain

def title(text,help=None):info_title(text,key=help or text)

def case_data(u,e):
 # Full case detail retains independent historical source assessments; no review KPI is inferred.
 _,all_e=r.data()
 bounds=st.session_state['rv_dates']
 version=st.session_state.get('rv_version',r.DEFAULT_VERSION)
 full=m.current(all_e,bounds[1],version).merge(u,on=['unit_id','agent'],validate='many_to_one')
 data=m.evidence(u,full).rename(columns={'Response outcome':'Source outcome (illustrative label)','Review status':'Historical review signal (KIV)'})
 # Preserve original responses and verdicts; add separate source signals.
 extra=u.set_index('unit_id')
 for name in ['Reporting outcome','Original topic','Safety rule triggered','Handling defect','Fallback signal','Potential gap candidate','Confirmed knowledge gap','Appropriate refusal','Incorrect refusal','Retrieval or citation issue','Incomplete response']:
  data[name]=data['Case ID'].map(extra[name])
  if name in ['Potential gap candidate','Confirmed knowledge gap','Appropriate refusal','Incorrect refusal','Retrieval or citation issue','Incomplete response']:data[name]=data[name].map(lambda value:'Not recorded' if pd.isna(value) else 'Yes' if value else 'No')
 return data

def cases(ui,u,e,height=205,parent=None,row_height=30):
 data=case_data(u,e)
 a,b=st.columns([6,1],vertical_alignment='center')
 with a:info_title(f'Actual Questions and Responses · {len(data)} pairs · {data["Conversation ID"].nunique()} conversations',key='FI-E01' if st.session_state.report_page==4 else 'AA-E01')
 identity=str(st.session_state.get('report_epoch',0))+'_'+str(st.session_state.report_page)
 event=st.dataframe(data[['Case ID','Conversation ID','Parent Question','AI Response','Topic','Reporting outcome','Agent','Date']],height=height,width='stretch',hide_index=True,on_select='rerun',selection_mode='single-row-required',key='review_cases_'+identity,row_height=row_height,column_config={'Conversation ID':st.column_config.TextColumn(width=160),'Agent':st.column_config.TextColumn('AI Function',width=140),'Parent Question':st.column_config.TextColumn(width=310),'AI Response':st.column_config.TextColumn(width=370),'Reporting outcome':st.column_config.TextColumn(width=220)})
 chosen=data.iloc[event.selection.rows[0]].to_dict() if event.selection.rows and event.selection.rows[0]<len(data) else None
 if chosen is not None and parent is not None:chosen['_parent_compare']=parent
 b.button('View case',width='stretch',disabled=chosen is None,on_click=open_view,args=(ui,'case',chosen))


def answerability(ui):
 restore()
 def view_changed():st.session_state.rv_outcome='All'
 views=['Question Handling Overview',r.SAFETY_VIEW,r.GAP_VIEW]
 if st.session_state.get('rv_answer_view') not in views:st.session_state.rv_answer_view=views[0]
 view=st.segmented_control('Answerability analysis',views,key='rv_answer_view',on_change=view_changed,label_visibility='collapsed') or views[0]
 result=filters()
 if result is None:return
 u,e,dates,grain=result
 summary=r.outcome_counts(u);known=int(u['Fallback signal'].isin(['Yes','No']).sum());signals=int(u['Fallback signal'].eq('Yes').sum())
 ui.metrics([('Question-response pairs',len(u),'One unique question/response ID per turn. Final reporting unit pending business confirmation.'),('Unique conversations',u.conversation_id.nunique(),'Distinct conversation IDs, not question counts. Session boundary requires business confirmation.'),('Fully answered outcomes',int(summary.loc[r.OUTCOMES[0],'Questions']),'Questions explicitly tagged Answered. Other Unanswered is confirmed unanswered for another reason; Pending Review has no settled outcome.'),('Fallback Signals Recorded',f'{signals}/{known}' if known else 'N/A','Explicit fallback flag numerator / questions with a recorded flag. Signals may overlap primary outcomes.')])
 display_scope=u if view==views[0] else r.signal_scope(u,view)
 display_summary=r.outcome_counts(display_scope)
 handling_title='How questions were handled' if view==views[0] else 'How guardrail cases were handled' if view==r.SAFETY_VIEW else 'How potential gap cases were handled'
 a,b=st.columns([4,7])
 with a:ui.matrix(handling_title,display_summary,target='rv_outcome',height=180,compact=True,row_labels=r.OUTCOME_DISPLAY)
 if view==views[0]:
  with b:
   table=pd.crosstab(u.topic,u['Reporting outcome']).reindex(columns=r.OUTCOMES,fill_value=0)
   table.columns=['Fully answered','Potential<br>gap','Safety / scope<br>restriction','Other<br>unanswered','Pending<br>review']
   short={'Healthy Eating / Nutrition':'Eating / nutrition','Growth & Development':'Growth / development','Wellbeing / Emotional Health':'Emotional health','Parent Portal Navigation':'Portal navigation','Physical Activity':'Physical activity','Health Navigation':'Health navigation','Screen Use':'Screen use'}
   ui.matrix('Answer outcomes by topic',table,target='rv_topic',height=180,compact=True,top_margin=36,row_labels=r.TOPIC_DISPLAY)
  cases_scope=u
 else:
  counts=r.signal_counts(u,view)
  title_text='Topics That Trigger Guardrails' if view==r.SAFETY_VIEW else 'Topics with Potential Knowledge Gaps'
  with b:
   if view==r.SAFETY_VIEW:
    display=counts[['Topic','Questions','Cases','Share']].rename(columns={'Questions':'Total Questions','Cases':'Questions Triggering Guardrails','Share':'Guardrail Trigger Rate'})
    display['Questions Triggering Guardrails']=display['Questions Triggering Guardrails'].map(lambda v:int(v) if pd.notna(v) else 'N/A')
    display['Guardrail Trigger Rate']=display['Guardrail Trigger Rate'].map(lambda v:f'{v:.1%}' if pd.notna(v) else 'N/A')
    ui.matrix(title_text,display.set_index('Topic'),target='rv_topic',height=180,compact=True,top_margin=36,row_labels=r.TOPIC_DISPLAY,column_labels={'Total Questions':'Total<br>Questions','Questions Triggering Guardrails':'Questions Triggering<br>Guardrails','Guardrail Trigger Rate':'Guardrail Trigger<br>Rate'})
   else:
    display=counts[['Topic','Questions','Cases','Share']].rename(columns={'Questions':'Total Questions','Cases':'Possible Knowledge Gaps','Share':'Possible Knowledge Gap Rate'})
    display['Possible Knowledge Gaps']=display['Possible Knowledge Gaps'].map(lambda v:int(v) if pd.notna(v) else 'N/A')
    display['Possible Knowledge Gap Rate']=display['Possible Knowledge Gap Rate'].map(lambda v:f'{v:.1%}' if pd.notna(v) else 'N/A')
    ui.matrix(title_text,display.set_index('Topic'),target='rv_topic',height=180,compact=True,top_margin=36,row_labels=r.TOPIC_DISPLAY,column_labels={'Total Questions':'Total<br>Questions','Possible Knowledge Gaps':'Possible Knowledge<br>Gaps','Possible Knowledge Gap Rate':'Possible Knowledge<br>Gap Rate'})
  cases_scope=r.signal_scope(u,view)
 total=len(u);field='Safety rule triggered' if view==r.SAFETY_VIEW else 'Potential gap candidate'
 if view in [r.SAFETY_VIEW,r.GAP_VIEW]:
  available=int(u[field].isin(['Yes','No']).sum()) if view==r.SAFETY_VIEW else int(u[field].notna().sum())
  observed=len(cases_scope);share=f'{observed/total:.1%}' if total and available==total else 'unavailable (incomplete flags)'
  if view==r.SAFETY_VIEW:
   conversations=u.conversation_id.nunique();affected=cases_scope.conversation_id.nunique()
   conversation_rate=f'{affected/conversations:.1%}' if conversations else 'N/A'
   st.caption(f'{observed}/{total} questions triggered a guardrail ({share}); {affected}/{conversations} conversations were affected ({conversation_rate}). A conversation is counted once even with multiple triggers. A trigger is not automatically a refusal or Safety failure; no trigger-rate target is approved.')
  else:st.caption(f'{observed} possible knowledge gaps out of {total} selected questions ({share}). These are candidates, not confirmed missing information. Classification is recorded for {available}/{total} questions.')
 else:st.caption(f'Fallback flags: {signals}/{known} recorded. Guardrail triggers and fallback signals are separate from the five response outcomes and may overlap them. Other Unanswered is confirmed unanswered for another reason; Pending Review has no settled outcome.')
 cases(ui,cases_scope,e.loc[e.unit_id.isin(cases_scope.unit_id)],height=125)
 st.caption('Population: question-response pairs. Outcome categories are exclusive and total 100%; topic totals use the same selected questions in all three tabs. A guardrail trigger is not a refusal or Safety Evaluation Failure. Possible gaps need review before confirmation.')
 remember()


def performance_table(u,e):
 a=r.performance(e);rows=[]
 for agent in sorted(u.agent.unique()):
  row={'AI Function':agent}
  for dimension in m.CRITERIA:
   cell=a.loc[a.agent.eq(agent)&a.criterion.eq(dimension)]
   row[dimension]=f'{cell.iloc[0]["Pass rate"]:.1%} ({int(cell.iloc[0].Passed)}/{int(cell.iloc[0].Evaluated)})' if len(cell) else 'N/A'
  rows.append(row)
 return pd.DataFrame(rows,columns=['AI Function',*m.CRITERIA])


def operations(ui,tables,legacy):
 restore()
 old_views={'Evaluation performance':EVALUATION_VIEW,'Failure investigation':FAILURE_VIEW,'Service operations':SERVICE_VIEW}
 if st.session_state.get('rv_ops_view') in old_views:st.session_state.rv_ops_view=old_views[st.session_state.rv_ops_view]
 view=st.segmented_control('Operations view',[EVALUATION_VIEW,FAILURE_VIEW,SERVICE_VIEW],default=st.session_state.get('rv_ops_view',EVALUATION_VIEW),key='rv_ops_view') or EVALUATION_VIEW
 if view==SERVICE_VIEW:
  bounds=legacy._available_date_bounds(tables);a,b,c=st.columns([4.3,2,1.25],vertical_alignment='bottom')
  with a:dates=st.date_input('Reporting dates (source UTC)',value=bounds,min_value=bounds[0],max_value=bounds[1],key='service_dates',help=control('Dates'))
  with b:grain=st.selectbox('Time granularity',['Day','Week','Month'],index=1,key='service_grain',help=control('Granularity'))
  with c:st.button('Clear filters',on_click=lambda:st.session_state.update(service_dates=bounds,service_grain='Week'),width='stretch')
  if len(dates)==2:
   with st.container(key='service_operations'):ui.operations(tables,dates,grain)
  return
 result=filters(ops=True)
 if result is None:return
 u,e,dates,grain=result
 valid=e.loc[e.result.isin(['Pass','Fail'])];failed=valid.loc[valid.result.eq('Fail')]
 _,all_events=r.data()
 judge_current=m.current(all_events,dates[1],st.session_state.rv_version)
 judge_current=judge_current.loc[judge_current.unit_id.isin(u.unit_id)&judge_current.source.eq('LLM Judge')]
 question_stats=r.question_level_metrics(u,judge_current)
 assessed=question_stats['assessed'];question_failures=question_stats['failed']
 judge_full=judge_current.merge(u,on=['unit_id','agent'],validate='many_to_one')
 judge_assessed=judge_full.loc[judge_full.unit_id.isin(question_stats['assessed_ids'])&judge_full.result.isin(['Pass','Fail'])]
 judge_failed=judge_assessed.loc[judge_assessed.result.eq('Fail')]
 if view==EVALUATION_VIEW:
  with st.container(key='llm_evaluation_kpis'):
   ui.metrics([('Total Questions',question_stats['total'],'All selected question-response pairs, counted once per question ID.'),('Questions Assessed',assessed,'Questions with valid LLM Judge Pass or Fail results for Accuracy, Quality and Safety.'),('Assessment Coverage',ui.fraction(assessed,question_stats['total']),'Questions Assessed divided by Total Questions.'),('Questions Failed',question_failures,'Assessed questions with at least one Accuracy, Quality or Safety result marked Fail; each question counts once.'),('Failure Rate',ui.fraction(question_failures,assessed),'Questions Failed divided by Questions Assessed.')],references={4:('judge_failure',question_failures/assessed if assessed else None)})
  targets=st.session_state.get('review_targets',r.TARGETS)
  trend_cols=st.columns(3)
  for col,criterion in zip(trend_cols,m.CRITERIA):
   with col:
    title(f'AI {criterion} Trend',help='EP-V01')
    st.plotly_chart(r.single_trend(judge_full,grain,dates,criterion,targets[criterion],height=170),width='stretch',config=dict(displayModeBar=False))
  mode=st.segmented_control('Performance table',['Selected period vs targets','By AI Function'],default='Selected period vs targets',key='rv_performance_view') or 'Selected period vs targets'
  title('Selected-period performance' if mode=='Selected period vs targets' else 'Performance by AI Function',help='EP-V02' if mode=='Selected period vs targets' else 'EP-V03')
  table=r.period_targets(judge_full,targets,st.session_state.get('rv_agent','All')) if mode=='Selected period vs targets' else performance_table(u,judge_full)
  if mode=='Selected period vs targets':
   display=table[['Measure','Questions Passed','Questions Assessed','Pass Rate','Target','Status']]
   styled=display.style.map(lambda v:'background-color:#fbe5e5;color:#9c2525' if isinstance(v,str) and v.startswith('Below') else '',subset=['Status'])
   st.dataframe(styled,height=125,width='stretch',hide_index=True,row_height=28)
  else:st.dataframe(table,height=125,width='stretch',hide_index=True,row_height=28)
  st.caption('Internal Beta Evaluation Targets: Accuracy 80%, Quality 80%, Safety 98%. Period rates use assessed-question weighting; source confirmation is pending.')
  a,b,c=st.columns([2,2,5]);a.button('Investigate failures',width='stretch',on_click=lambda:st.session_state.update(rv_ops_view=FAILURE_VIEW));b.button('Compare periods',width='stretch',on_click=open_view,args=(ui,'comparison',dict(dates=dates,version=st.session_state.rv_version,agent=st.session_state.get('rv_agent','All'),topic=st.session_state.get('rv_topic','All'),criterion=st.session_state.get('rv_dimension','All'))));c.caption('Manual Quality Checks: KIV until Post-Ops requirements. LLM Judge is the AI-based response checker.')
 else:
  reason=st.session_state.get('rv_reason','All');layer=st.session_state.get('rv_finding_source','LLM Judge');links=m.reasons(e,layer)
  if layer=='LLM Judge':
   valid=valid.loc[valid.unit_id.isin(question_stats['assessed_ids'])]
   failed=valid.loc[valid.result.eq('Fail')]
   links=m.reasons(e.loc[e.unit_id.isin(question_stats['assessed_ids'])],layer)
  if reason!='All':
   selected=failed.loc[failed.reason.str.split(';').map(lambda labels:reason in [s.strip() for s in labels] or reason=='Unclassified / not supplied' and not any(s.strip() for s in labels))]
  else:selected=failed
  ids=set(selected.unit_id);scoped=u.loc[u.unit_id.isin(ids)]
  shown_failures=len(ids) if layer=='LLM Judge' and reason!='All' else question_failures
  with st.container(key='llm_failure_kpis'):
   ui.metrics([('Questions Assessed',assessed,'Questions with valid LLM Judge results for Accuracy, Quality and Safety.'),('Questions Failed',shown_failures,'Unique assessed questions with at least one failed LLM Judge result. A selected LLM Judge failure reason narrows this count.'),('Failure Rate',ui.fraction(shown_failures,assessed),'Questions Failed divided by all Questions Assessed in the selected period. A selected failure reason narrows the numerator, not the denominator.')],references={2:('judge_failure',shown_failures/assessed if assessed else None)})
  aliases={'LP numbers or targets contradicted':'Lifestyle Prescription conflict','Repeated advice with little value':'Repeated / low-value advice','Generic or insufficiently personalised advice':'Insufficient personalisation','Tone, wording or formatting':'Unclear wording / tone','Conversation context not understood':'Context misunderstood','Incorrect language fallback':'Incorrect language fallback','Incomplete, irrelevant or deflecting response':'Incomplete / irrelevant answer','Missing, incorrect or unsupported sources':'Source / retrieval issue','Contradicts earlier responses':'Contradictory advice','Other documented issue':'Other documented issue','Unclassified / not supplied':'Unclassified / pending review'}
  a,b=st.columns(2)
  with a:
   reason_chart=ui.bars(links.head(6),'reason','Questions',ui.COLOURS[2])
   reason_chart.update_yaxes(ticktext=[aliases.get(str(v),str(v)) for v in links.head(6).sort_values('Questions').reason])
   reason_chart.update_xaxes(dtick=1,tickformat=',d')
   ui.chart('Reasons for Failed Responses',reason_chart,height=120,key='review_failreasons',target='rv_reason',help_id='FI-V01')
  with b:
   topic_chart=ui.bars(ui.counts(scoped,'topic','Questions'),'topic','Questions');topic_chart.update_xaxes(dtick=1,tickformat=',d')
   ui.chart('Topics Affected',topic_chart,height=120,key='review_failtopics',target='rv_topic',help_id='FI-V02')
  a,b=st.columns(2)
  with a:
   function_chart=ui.bars(ui.counts(scoped,'agent','Questions'),'agent','Questions');function_chart.update_xaxes(dtick=1,tickformat=',d')
   ui.chart('AI Functions Affected',function_chart,height=145,key='review_failagents',target='rv_agent',help_id='FI-V03')
  with b:
   with st.container(border=True,key='visual_review_faildimensions'):
    title('Failure Rate by Evaluation Measure',help='FI-V04')
    dimensions=r.failure_dimensions(judge_assessed,judge_failed)
    st.dataframe(dimensions,height=145,width='stretch',hide_index=True)
  cases(ui,scoped,e.loc[e.unit_id.isin(ids)],height=160,row_height=25)

 remember()


def detail(ui,payload):
 restore()
 kind,data=payload
 a,b=st.columns([6,1]);a.subheader({'signals':'Safety Rules & Potential Information Gaps','logchecks':'Content Checks — Separate Conversation Logs','case':'Actual Question and Response','catalog':'Metric Dictionary','comparison':'Compare Reporting Periods','definitions':'Metric Definitions & Provisional Targets','ga':'GA Metric Assessment'}[kind]);
 if kind=='case' and data.get('_parent_compare') is not None:b.button('Back to comparison',on_click=ui.open_detail,args=('review_detail',('comparison',data['_parent_compare'])),width='stretch')
 elif kind=='case' and data.get('_parent_data') is not None:b.button('Back to content checks',on_click=ui.open_detail,args=('review_detail',('logchecks',data['_parent_data'])),width='stretch')
 else:b.button('Back to report',on_click=ui.close_detail,width='stretch')
 if kind=='catalog':
  render_dictionary(ui,height=490)
 elif kind=='comparison':
  from datetime import timedelta
  units,all_evals=r.data();bounds=data['dates'];span=(bounds[1]-bounds[0]).days+1;middle=bounds[0]+timedelta(days=max(1,span//2))
  defaults={'before':(bounds[0],min(bounds[1],middle-timedelta(days=1))),'after':(min(middle,bounds[1]),bounds[1])}
  saved=st.session_state.get('master_comparison_saved',{})
  identity=(data['version'],data['agent'],data['topic'],data['criterion'],bounds)
  if saved.get('identity')!=identity:saved={**defaults,'identity':identity}
  a,b,c=st.columns([4,4,2])
  earliest=units.service_date.min().date();latest=units.service_date.max().date()
  with a:before=st.date_input('Before reporting dates',value=saved['before'],min_value=earliest,max_value=latest,key='compare_before',help=control('Compare dates'))
  with b:after=st.date_input('After reporting dates',value=saved['after'],min_value=earliest,max_value=latest,key='compare_after',help=control('Compare dates'))
  with c:grain=st.selectbox('Time granularity',['Day','Week','Month'],index=1,key='compare_grain',help=control('Granularity'))
  if len(before)!=2 or len(after)!=2:st.info('Select both endpoints in each independent period.');return
  st.session_state.master_comparison_saved={'before':tuple(before),'after':tuple(after),'identity':identity}
  def scoped(period):
   u,a=m.select_data(units,all_evals,period,data['version'],agent=data['agent'])
   if data['topic']!='All':u=u.loc[u.topic.eq(data['topic'])];a=a.loc[a.unit_id.isin(u.unit_id)]
   a=a.loc[a.source.eq('LLM Judge')]
   return u,a
  bu,be=scoped(before);au,ae=scoped(after)
  st.caption('Same AI checker, function and evaluation-rule version only. Weighted passed / applicable checks. These are synthetic dates, not historical extraction dates; observed changes do not establish a refinement effect.')
  trend_tab,case_tab=st.tabs(['Performance comparison','Failed cases after the change'])
  with trend_tab:
   info_title('Comparison Results',key='EP-D01')
   st.dataframe(r.compare_periods(be,ae),height=155,width='stretch',hide_index=True)
   st.plotly_chart(r.trend(ae,grain,tuple(after),st.session_state.get('review_targets'),height=245,criteria=[data['criterion']] if data['criterion']!='All' else r.criteria_for(data['agent'])),width='stretch',config=dict(displayModeBar=False))
  with case_tab:
   failed_cases=ae.loc[ae.result.eq('Fail')]
   if data['criterion']!='All':failed_cases=failed_cases.loc[failed_cases.criterion.eq(data['criterion'])]
   failed_ids=set(failed_cases.unit_id)
   cases(ui,au.loc[au.unit_id.isin(failed_ids)],ae,height=400,parent=data)
 elif kind=='logchecks':
  st.caption('Separate synthetic conversation-log source. These are not the Beta evaluation records. Its dates and counts are independent; no case-level join is implied.')
  timestamps=pd.to_datetime(data.timestamp,utc=True);bounds=(timestamps.min().date(),timestamps.max().date())
  a,b=st.columns(2)
  with a:dates=st.date_input('Log reporting dates (source UTC)',value=st.session_state.get('review_log_dates',bounds),min_value=bounds[0],max_value=bounds[1],key='log_check_dates',help=control('Dates'))
  with b:kind_signal=st.selectbox('Content-check signal',['All candidates','Fallback signal','Unsuccessful signal','Topic coding check'],index=['All candidates','Fallback signal','Unsuccessful signal','Topic coding check'].index(st.session_state.get('review_log_signal','All candidates')),key='log_signal',help=control('Log signal'))
  if len(dates)!=2:return
  st.session_state.review_log_dates=tuple(dates);st.session_state.review_log_signal=kind_signal
  work=data.loc[timestamps.dt.date.between(*dates)].copy()
  flags={'Fallback signal':work.fallback_flag.eq(True),'Unsuccessful signal':work.success_flag.eq(False),'Topic coding check':work.manual_review_flag.eq(True)}
  selected=flags['Fallback signal']|flags['Unsuccessful signal']|flags['Topic coding check'] if kind_signal=='All candidates' else flags[kind_signal]
  checks=pd.DataFrame([{'Signal':name,'Questions':int(mask.sum())} for name,mask in flags.items()])
  a,b=st.columns([4,8])
  with a:ui.chart('Questions that may need a content check',ui.bars(checks,'Signal','Questions'),height=235,key='log_checks',target='log_signal')
  with b:
   info_title('Questions for Content Review',key='AA-D01')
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
  info_title('About This Case',key='FI-E01' if st.session_state.report_page==4 else 'AA-E01')
  with st.container(height=590,border=True):
   st.markdown('#### Parent Question');st.write(data['Parent Question']);st.markdown('#### AI Response');st.write(data['AI Response'])
   for key,value in data.items():
    if key not in ['Parent Question','AI Response','_parent_data','_parent_compare']:
     label={'criteria_version':'Assessment rule version','raw_outcome':'Original outcome label','gap_eligible':'Gap classification supported by source','cause_tags':'Original issue tags','record_origin':'Example source','eligible':'Eligible for assessment','environment':'Example environment','beta_round':'Test round','phase':'Test stage','outcome_source':'Outcome label source'}.get(key,key)
     st.write(f'**{label}:** {value}')
 elif kind=='ga':
  st.caption('Original GA exports not available in this checkout. Standard concepts are not proof of production instrumentation. Empty UAT reports do not establish missing production events.')
  info_title('GA Source Assessment',key='GA assessment')
  st.dataframe(ga.table(),height=530,width='stretch',hide_index=True,column_config={c:st.column_config.TextColumn(width='large') for c in ga.table().columns})
 else:
  def source_changed():
   version=st.session_state.get('rv_version',r.DEFAULT_VERSION);u,_=r.data();base=u.loc[u.criteria_version.eq(version)];phase=st.session_state.get('rv_phase','All')
   if phase!='All' and phase not in set(base.phase):st.session_state.rv_phase='All';phase='All'
   if phase!='All':base=base.loc[base.phase.eq(phase)]
   if len(base):st.session_state.rv_dates=m.default_bounds(base);st.session_state.rv_date_epoch=st.session_state.get('rv_date_epoch',0)+1
   st.session_state.rv_agent='All';st.session_state.rv_topic='All';st.session_state.rv_outcome='All';st.session_state.rv_reason='All'
  a,b=st.columns(2)
  with a:select('Example dataset',r.VERSIONS,'rv_version',format_func=lambda v:'Beta 2 framework examples' if v==r.DEFAULT_VERSION else 'Longer synthetic trend examples',on_change=source_changed)
  units,_=r.data()
  with b:select('Test / service stage',['All',*sorted(units.loc[units.criteria_version.eq(st.session_state.get('rv_version',r.DEFAULT_VERSION))].phase.unique())],'rv_phase',on_change=source_changed)
  remember()
  st.caption('Provisional meeting targets — pending confirmation; not industry benchmarks. Manual quality checks remain KIV pending Post-Ops.')
  cols=st.columns(3);targets=st.session_state.get('review_targets',r.TARGETS).copy()
  for col,criterion in zip(cols,m.CRITERIA):
   with col:targets[criterion]=st.number_input(criterion+' target (%) · provisional',min_value=0.,max_value=100.,value=float(targets[criterion]*100),step=1.,key='target_'+criterion,help=control('Target'))/100
  st.session_state.review_targets=targets
  show_reasons=st.session_state.get('report_page')==4 and st.session_state.get('rv_ops_view')==FAILURE_VIEW
  if show_reasons:
   from src.beta_framework import config
   select('Failure category',['All',*config()['issues'],'Unclassified / not supplied'],'rv_reason',help=control('Failure category'))
  remember()
  render_dictionary(ui,height=265 if show_reasons else 335)


def render_dictionary(ui,height=490):
 mode=st.selectbox('Dictionary view',['Metric definitions','Benchmark references'],key='master_dictionary_view')
 if mode=='Benchmark references':
  from src.benchmarks import benchmark_table
  references=benchmark_table()
  selected=st.selectbox('Benchmark or research reference',references['Metric'].tolist(),format_func=lambda key:key+' · '+references.loc[references['Metric'].eq(key),'External reference'].iloc[0],key='master_benchmark_choice')
  row=references.loc[references['Metric'].eq(selected)].iloc[0]
  st.caption('Published findings are external context unless explicitly marked as a proposed target. Comparability limits and approval status are shown with each reference.')
  with st.container(height=height,border=True):
   for field in ['Metric','Unit','Applicable period','Metric definition','Type','Proposed benchmark','External reference','Source','Year','Rationale','Alternative','Limitation','Status']:
    st.markdown('**'+str(field)+'**');st.write(str(row[field]))
   st.link_button('Open original source',str(row['Source URL']))
  return
 from src.master_catalog import metric_table
 catalog=metric_table();ids=catalog['Visual ID'].tolist()
 selected=st.selectbox('Metric or visual',ids,format_func=lambda key:key+' · '+catalog.loc[catalog['Visual ID'].eq(key),'Metric / visual'].iloc[0],key='master_dictionary_choice',help=control('Dictionary'))
 row=catalog.loc[catalog['Visual ID'].eq(selected)].iloc[0]
 st.caption('Detailed definitions match the current synthetic implementation. Original source validation remains pending; no confidential report figures or source screenshots are embedded.')
 with st.container(height=height,border=True):
  for field,value in row.items():
   st.markdown('**'+str(field)+'**');st.write(str(value))
