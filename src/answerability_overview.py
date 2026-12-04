"""Six native-Power-BI-feasible panels and dedicated, non-modal drillthrough."""
from datetime import timedelta
import hashlib,html
import pandas as pd
import plotly.express as px
import streamlit as st
from src import answerability_model as m
from src.benchmarks import agent_benchmark_figure

CONTROLS=['aq_window','aq_dates','aq_grain','aq_phase','aq_agent','aq_source','aq_version','aq_topic','aq_outcome']
DETAIL_CONTROLS=['aq_detail_agent','aq_detail_source','aq_detail_version','aq_detail_before','aq_detail_after','aq_detail_grain']
EVIDENCE_COLUMNS=['Case ID','Parent Question','AI Response','Topic','Response outcome','Failure reason','Agent','Evaluation source','Review status','Date','Evaluation dates']

def remember():
    saved=st.session_state.get('answerability_saved_controls',{}).copy()
    saved.update({k:st.session_state[k] for k in CONTROLS if k in st.session_state})
    st.session_state.answerability_saved_controls=saved


def open_view(ui,kind,payload=None):
    remember();st.session_state.answerability_detail_saved={k:st.session_state[k] for k in DETAIL_CONTROLS if k in st.session_state}
    ui.open_detail('answerability_detail',(kind,payload))


def open_dictionary(ui):open_view(ui,'dictionary')


def reset():
    units,evals=m.mock_data()
    defaults={'aq_window':'Latest 3 months','aq_dates':m.default_bounds(units,evals),'aq_grain':'Monthly','aq_phase':'All','aq_agent':'All','aq_source':'LLM Judge','aq_version':'mock-v1','aq_topic':'All','aq_outcome':'All','aq_reason':'All'}
    date_epoch=st.session_state.get('aq_date_epoch',0)+1
    defaults.update(aq_date_epoch=date_epoch,aq_active_date_key=f'aq_date_widget_{date_epoch}')
    st.session_state.aq_active_date_key=defaults['aq_active_date_key']
    for key in list(st.session_state):
        if (key.startswith('aq_') and key not in defaults) or key.startswith('answerability_'):st.session_state.pop(key,None)
    st.session_state.update(defaults)
    st.session_state.answerability_saved_controls={k:v for k,v in defaults.items() if k in CONTROLS}
    st.session_state.report_epoch=st.session_state.get('report_epoch',0)+1


def options(label,values,key,default='All'):
    values=list(values)
    if key in st.session_state and st.session_state[key] not in values:st.session_state.pop(key)
    return st.selectbox(label,values,index=values.index(default) if default in values else 0,key=key)


def cell_title(text):st.html(f'<div class="visual-title">{html.escape(text)}</div>')

def note(text):
    text=html.escape(text).replace('  \n','<br>').replace('\n','<br>')
    st.html('<div class="aq-note" style="font-size:12px;line-height:14.4px;min-height:30px;color:#64727d">'+text+'</div>')


def evidence_table(ui,data,height=170,parent=None,key='main'):
    header,action=st.columns([5,2],vertical_alignment='center')
    header.caption(f'{len(data)} question records · full text in case detail')
    identity=hashlib.sha256('|'.join(data['Case ID'].astype(str)).encode()).hexdigest()[:10]
    event=st.dataframe(data[EVIDENCE_COLUMNS],height=height,width='stretch',hide_index=True,on_select='rerun',selection_mode='single-row-required',key=f'aq_evidence_{key}_{identity}_{st.session_state.get("report_epoch",0)}',row_height=27,column_config={'Parent Question':st.column_config.TextColumn(width=260),'AI Response':st.column_config.TextColumn(width=320),'Case ID':st.column_config.TextColumn(width=90)})
    rows=event.selection.rows;chosen=data.iloc[rows[0]].to_dict() if rows and rows[0]<len(data) else None
    action.button('Open case',key=f'aq_open_{key}',disabled=chosen is None,width='stretch',on_click=open_view,args=(ui,'case',{'case':chosen,'parent':parent}))


def render(ui):
    for key,value in st.session_state.get('answerability_saved_controls',{}).items():
        if key not in st.session_state:st.session_state[key]=value
    try:units,evals=m.mock_data()
    except (ValueError,OSError) as exc:
        st.error('Synthetic fixture validation: '+str(exc));return
    earliest=units.service_date.min().date();latest=max(units.service_date.max(),evals.evaluation_date.max()).date();default=m.default_bounds(units,evals)
    def preset():
        mode=st.session_state.get('aq_window','Latest 3 months')
        if mode!='Custom range':
            st.session_state.aq_dates=default if mode=='Latest 3 months' else (earliest,latest)
            st.session_state.aq_date_epoch=st.session_state.get('aq_date_epoch',0)+1
            st.session_state.aq_active_date_key=f'aq_date_widget_{st.session_state.aq_date_epoch}'
    if st.session_state.get('aq_latest_available')!=latest:
        if st.session_state.get('aq_window','Latest 3 months')=='Latest 3 months':
            st.session_state.aq_dates=default
            st.session_state.aq_date_epoch=st.session_state.get('aq_date_epoch',0)+1
        st.session_state.aq_latest_available=latest
    a,b,c,d,e=st.columns([1.2,2.6,1.2,1.5,1.8])
    with a:st.selectbox('Reporting window',['Latest 3 months','Custom range','All available dates'],key='aq_window',on_change=preset)
    date_key=f'aq_date_widget_{st.session_state.get("aq_date_epoch",0)}'
    st.session_state.aq_active_date_key=date_key
    def date_changed():
        if st.session_state.get('aq_active_date_key')!=date_key:return
        value=st.session_state.get(date_key)
        if value is not None and tuple(value)!=tuple(st.session_state.get('aq_dates',default)):
            st.session_state.aq_dates=tuple(value);st.session_state.aq_window='Custom range'
    with b:bounds=st.date_input('Question dates · start / end',value=st.session_state.get('aq_dates',default),min_value=earliest,max_value=latest,key=date_key,on_change=date_changed)
    if isinstance(bounds,(tuple,list)) and len(bounds)==2:st.session_state.aq_dates=tuple(bounds)
    with c:grain=st.selectbox('Aggregation',['Daily','Weekly','Monthly'],index=2,key='aq_grain')
    with d:phase=st.selectbox('Environment / round',['All','Beta Round 1','Beta Round 2','Production'],key='aq_phase')
    with e:agent=options('Agent',['All',*sorted(units.agent.unique())],'aq_agent')
    a,b,c,d,e=st.columns([1.4,1.3,1.7,2.4,1.2],vertical_alignment='bottom')
    with a:source=st.selectbox('Rate / reason source',['LLM Judge','Human','Lead'],key='aq_source')
    with b:version=st.selectbox('Evaluation rubric',sorted(evals.version.unique()),index=sorted(evals.version.unique()).index('mock-v1'),key='aq_version')
    if not isinstance(bounds,(tuple,list)) or len(bounds)!=2:st.info('Select both a start date and an end date.');return
    cohort,assessments=m.select_data(units,evals,bounds,version,phase,agent)
    with c:topic=options('Topic',['All',*sorted(cohort.topic.unique())],'aq_topic')
    with d:outcome=options('Response outcome',['All',*m.OUTCOMES],'aq_outcome')
    params=dict(bounds=tuple(bounds),version=version,phase=phase,agent=agent,source=source,topic=topic,outcome=outcome)
    with e:st.button('Agent details',width='stretch',on_click=open_view,args=(ui,'agent',params))
    if topic!='All':cohort=cohort.loc[cohort.topic.eq(topic)]
    denominator_cohort=cohort.copy()
    if outcome!='All':cohort=cohort.loc[cohort.outcome.eq(outcome)]
    assessments=assessments.loc[assessments.unit_id.isin(cohort.unit_id)]
    series=assessments.loc[assessments.source.eq(source)]
    stats,paired=m.review(assessments,int(cohort.eligible.sum()))
    st.caption(f'{len(cohort)} questions / {int(cohort.eligible.sum())} eligible · Question-date cohort; evaluations as of end date · Gap labels illustrative, production classifier TBC · AIGWC benchmarks TBC.')
    a,b,c=st.columns([3.3,3.6,5.1])
    with a:
        with st.container(border=True,key='visual_aq_outcomes'):
            cell_title('1 · AI Answerability')
            eligible=cohort.loc[cohort.eligible];counts=eligible.outcome.value_counts().reindex(m.OUTCOMES,fill_value=0)
            st.dataframe(pd.DataFrame({'Outcome':counts.index,'Questions':counts.values,'Share':[f'{n/len(eligible):.1%}' if len(eligible) else 'N/A' for n in counts]}),hide_index=True,height=166,width='stretch',row_height=32,column_config={'Outcome':st.column_config.TextColumn(width=210),'Questions':st.column_config.NumberColumn(width=60),'Share':st.column_config.TextColumn(width=65)})
            note('Mock outcome labels; gap attribution TBC. Valid guardrails are not failures.')
    with b:
        gaps=m.topic_gaps(denominator_cohort).set_index('topic')
        display=gaps[['Questions','Eligible']].copy();display['Gaps']=gaps.Gaps.map(lambda v:str(int(v)) if pd.notna(v) else 'N/A');display['Gap rate']=gaps['Gap rate'].map(lambda v:f'{v:.1%}' if pd.notna(v) else 'N/A')
        ui.matrix('2 · Knowledge Gaps by Topic',display,target='aq_topic',height=166,compact=True)
        st.caption('Gaps ÷ classified eligible questions; unknown = N/A. Outcome filter excluded.')
    with c:
        with st.container(border=True,key='visual_aq_evidence'):
            cell_title('3 · Question-level Evidence')
            data=m.evidence(cohort,assessments)
            reason=st.session_state.get('aq_reason','All')
            if reason!='All':
                links=series.loc[series.result.eq('Fail')&series.reason.str.split(';').map(lambda labels:reason in [s.strip() for s in labels])]
                data=data.loc[data['Case ID'].isin(links.unit_id)]
            evidence_table(ui,data,height=166)
    a,b,c=st.columns([3.1,5.6,3.3])
    with a:
        with st.container(border=True,key='visual_aq_reasons'):
            cell_title('4 · AI Failure Reasons')
            table=m.reasons(assessments,source)
            title='LLM suggestions' if source=='LLM Judge' else 'Explicit human reason codes only' if source=='Human' else 'Explicit lead reason codes only'
            st.html('<div style="font-size:12px;line-height:14px">'+html.escape(title+' · causes unconfirmed' if source=='LLM Judge' else title)+'</div>')
            fig=ui.bars(table.head(6),'reason','Questions',ui.COLOURS[2])
            widget=f'aq_reason_plot_{st.session_state.get("report_epoch",0)}'
            fig.update_layout(height=208,margin=dict(l=8,r=25,t=8,b=28),font=dict(family='Arial',size=12),clickmode='event+select',dragmode=False,paper_bgcolor='white',plot_bgcolor='white')
            fig.update_yaxes(tickfont_size=11);fig.update_xaxes(tickfont_size=11,title=None)
            st.plotly_chart(fig,width='stretch',key=widget,on_select=lambda:ui.selection(widget,'aq_reason'),selection_mode='points',config=dict(displayModeBar=False,scrollZoom=False,doubleClick=False))
            note('Top 6; all source codes in Agent details. Missing codes stay unclassified.')
    with b:
        with st.container(border=True,key='visual_aq_trend'):
            cell_title('5 · Agent Failure-rate Trends · '+source)
            fig=m.figure(series,grain,bounds,height=135)
            fig.update_layout(font=dict(family='Arial',size=12),margin=dict(l=32,r=8,t=25,b=24),legend_title_text='',legend=dict(orientation='h',x=0,y=1.02,xanchor='left',yanchor='bottom',font_size=11));fig.update_xaxes(title=None,tickfont_size=11);fig.update_yaxes(title=None,tickfont_size=11)
            st.plotly_chart(fig,width='stretch',config=dict(displayModeBar=False,scrollZoom=False,doubleClick=False))
            span=(bounds[1]-bounds[0]).days+1;prior=(bounds[0]-timedelta(days=span),bounds[0]-timedelta(days=1))
            previous,pe=m.select_data(units,evals,prior,version,phase,agent)
            if topic!='All':pe=pe.loc[pe.topic.eq(topic)]
            if outcome!='All':pe=pe.loc[pe.outcome.eq(outcome)]
            compare=m.comparison(pe.loc[pe.source.eq(source)],series,('Prior','Selected'))
            st.dataframe(compare,hide_index=True,height=94,row_height=21,width='stretch',column_config={'Matched agents':st.column_config.NumberColumn('Agents',width=55),'Criterion':st.column_config.TextColumn(width=85),'Prior':st.column_config.TextColumn(width=110),'Selected':st.column_config.TextColumn(width=110),'Change (pp)':st.column_config.TextColumn('Δ pp',width=65)})
            note(f'Prior {prior[0]}–{prior[1]} · Selected {bounds[0]}–{bounds[1]}.  \nWeighted n/N; matched agents / rubric. Gaps = N/A. Case mix may differ; not causal.')
    with c:
        with st.container(border=True,key='visual_aq_review'):
            cell_title('6 · LLM Judge and Human Review')
            st.dataframe(pd.DataFrame([{'Measure':{'Agreement · paired criteria':'Agreement · pairs','Discrepancies · paired criteria':'Discrepancies · pairs'}.get(name,name),'Count':n,'Eligible':d,'Rate':f'{n/d:.1%}' if d else 'N/A'} for name,n,d in stats]),hide_index=True,height=193,row_height=27,width='stretch',column_config={'Measure':st.column_config.TextColumn(width=172),'Count':st.column_config.NumberColumn(width=50),'Eligible':st.column_config.NumberColumn(width=55),'Rate':st.column_config.TextColumn(width=60)})
            note('Coverage = any valid Judge criterion. Human is sampled; agreement counts paired criteria.')
            st.button('Review discrepancies',width='stretch',on_click=open_view,args=(ui,'review',params))
    remember()


def detail_scope(units,evals,bounds,version,phase,agent,context):
    cohort,assessments=m.select_data(units,evals,bounds,version,phase,agent)
    for key,column in [('topic','topic'),('outcome','outcome')]:
        if context.get(key,'All')!='All':cohort=cohort.loc[cohort[column].eq(context[key])]
    return cohort,assessments.loc[assessments.unit_id.isin(cohort.unit_id)]


def render_detail(ui,detail):
    kind,payload=detail
    for key,value in st.session_state.get('answerability_detail_saved',{}).items():
        if key not in st.session_state:st.session_state[key]=value
    a,b=st.columns([6,1],vertical_alignment='center')
    a.subheader({'agent':'Agent Performance Drillthrough','review':'Judge–Human Review Drillthrough','dictionary':'Answerability Metric Dictionary','case':'Case Evidence Drillthrough'}[kind])
    st.caption('MOCK DATA — FOR DESIGN REVIEW · Synthetic records; production mappings and AIGWC thresholds TBC.')
    parent=payload.get('parent') if kind=='case' else None
    if parent:
        parent_kind=parent.get('kind','agent');parent_payload=parent.get('params',parent)
        b.button('Back to '+('Review' if parent_kind=='review' else 'Agent details'),on_click=ui.open_detail,args=('answerability_detail',(parent_kind,parent_payload)),width='stretch')
    else:b.button('Back to report',on_click=ui.close_detail,width='stretch')
    if kind=='dictionary':
        st.caption('Mock-only source mappings. Production schema, gap classifier, ingestion / refresh and AIGWC thresholds TBC. Question dates define the cohort; evaluation dates control as-of visibility.')
        st.dataframe(m.metric_dictionary(),height=580,width='stretch',hide_index=True,column_config={name:st.column_config.TextColumn(width='large') for name in ['Purpose','Definition','Source','Fields','Limitations','Confirmation']})
        return
    if kind=='case':
        case=payload['case']
        with st.container(height=610,border=True):
            st.markdown('#### Parent Question');st.write(case['Parent Question']);st.markdown('#### AI Response');st.write(case['AI Response'])
            for key,value in case.items():
                if key not in ['Parent Question','AI Response']:st.write(f'**{key}:** {value}')
        return
    units,evals=m.mock_data()
    if kind=='review':
        cohort,assessments=detail_scope(units,evals,payload['bounds'],payload['version'],payload['phase'],payload['agent'],payload)
        stats,paired=m.review(assessments,int(cohort.eligible.sum()))
        st.caption('Valid same-unit / agent / criterion / rubric Judge–Human pairs only. Human review is sampled; discrepancies are not adjudicated errors.')
        scope=st.selectbox('Review selection',['Discrepancies','All matched criteria','Pending human review','Not Judge-evaluated'])
        if scope in ['Discrepancies','All matched criteria']:
            show=paired.loc[~paired.agree] if scope=='Discrepancies' else paired
            st.dataframe(show[['unit_id','agent','criterion','version','result_judge','result_human','evaluation_date_judge','evaluation_date_human']],height=210,width='stretch',hide_index=True)
            ids=show.unit_id
        else:
            ids=m.pending_ids(assessments) if scope=='Pending human review' else set(cohort.unit_id)-set(assessments.loc[assessments.source.eq('LLM Judge')&assessments.result.isin(['Pass','Fail']),'unit_id'])
        cases=m.evidence(cohort.loc[cohort.unit_id.isin(ids)],assessments)
        evidence_table(ui,cases,height=210,key='review',parent={'kind':'review','params':payload})
        return
    a,b,c,d=st.columns([2,1.3,1.4,1.2])
    with a:agent=options('Detailed agent',['All',*sorted(units.agent.unique())],'aq_detail_agent',payload['agent'])
    with b:source=options('Detailed source',['LLM Judge','Human','Lead'],'aq_detail_source',payload['source'])
    with c:version=options('Detailed rubric',sorted(evals.version.unique()),'aq_detail_version',payload['version'])
    with d:grain=options('Detail aggregation',['Daily','Weekly','Monthly'],'aq_detail_grain','Weekly')
    earliest=units.service_date.min().date();latest=max(units.service_date.max(),evals.evaluation_date.max()).date();bounds=payload['bounds'];span=(bounds[1]-bounds[0]).days+1
    last=max(earliest,bounds[0]-timedelta(days=1));first=max(earliest,last-timedelta(days=span-1))
    a,b=st.columns(2)
    with a:before=st.date_input('Before · independent range',(first,last),min_value=earliest,max_value=latest,key='aq_detail_before')
    with b:after=st.date_input('After · independent range',bounds,min_value=earliest,max_value=latest,key='aq_detail_after')
    if len(before)!=2 or len(after)!=2:st.info('Select both endpoints in each range.');return
    bu,be=detail_scope(units,evals,before,version,payload['phase'],agent,payload);au,ae=detail_scope(units,evals,after,version,payload['phase'],agent,payload)
    left=be.loc[be.source.eq(source)];right=ae.loc[ae.source.eq(source)]
    st.caption('Equivalent source / rubric / agent–criterion pairs only. Case mix and sampling may differ; changes do not establish a causal refinement effect.'+(' Windows overlap.' if before[0]<=after[1] and after[0]<=before[1] else ''))
    trend,heat=st.tabs(['Comparison & trend','Agent heatmap & cases'])
    with trend:
        st.dataframe(m.comparison(left,right,('Before','After')),height=125,width='stretch',hide_index=True)
        st.plotly_chart(m.figure(right,grain,after,height=265),width='stretch',config=dict(displayModeBar=False))
        st.caption('After-window failure rates. All period values use total failures / total valid evaluations; unassessed periods are N/A. AIGWC thresholds TBC.')
    with heat:
        aggregated=m.rates(right,['agent','criterion']);rows=[]
        for name in sorted(au.agent.unique()):
            record={'Agent':name}
            for criterion in m.CRITERIA:
                cell=aggregated.loc[aggregated.agent.eq(name)&aggregated.criterion.eq(criterion)]
                record[criterion]=f'{cell.iloc[0].rate:.1%} {int(cell.iloc[0].failures)}/{int(cell.iloc[0].valid)}' if len(cell) else 'N/A'
            rows.append(record)
        st.plotly_chart(agent_benchmark_figure(pd.DataFrame(rows,columns=['Agent',*m.CRITERIA]),height=190),width='stretch',config=dict(displayModeBar=False))
        evidence_table(ui,m.evidence(au,ae),height=180,parent=payload,key='agent')
    st.session_state.answerability_detail_saved={k:st.session_state[k] for k in DETAIL_CONTROLS if k in st.session_state}

# Retained analytical adapters for the original synthetic Beta fixture/tests.

def analyses(facts):
    """Explicit record bridges retain overlapping tags and unclassified cases."""
    flagged=facts.loc[(facts.eligible&facts.judgeAnyFail)|facts.humanConfirmed|facts.leadConfirmed]
    drivers=[];handling=[]
    for _,r in flagged.iterrows():
        for tag in r.syntheticFailureDrivers or ['Unclassified (no tag)']:
            drivers.append({'questionId':r.questionId,'Reason':tag,'Agent':r.agentAttribution})
    for _,r in facts.iterrows():
        if r.fallbackTriggered:
            handling.append({'questionId':r.questionId,'Reason':r.fallbackReasonProposed or 'Unclassified fallback'})
        if r.handlingDefect:
            handling.append({'questionId':r.questionId,'Reason':'Documented handling defect'})
    return pd.DataFrame(drivers,columns=['questionId','Reason','Agent']),pd.DataFrame(handling,columns=['questionId','Reason'])

def evidence_data(facts):
    out=facts.rename(columns={'questionId':'Case ID','parentQuestion':'Parent Question','aiResponse':'AI Response'}).copy()
    out['Documented cause tags']=out.syntheticFailureDrivers.map(lambda v:'; '.join(v) or 'Unclassified (no tag)')
    out['Cause confirmation']='Synthetic source tags; reason-level human/lead confirmation unavailable'
    out['Final review status']='No final adjudication field supplied; inspect independent review results'
    return out
