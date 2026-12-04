"""Management overview over fictional Beta cases only; no workbook joins."""
import pandas as pd
import streamlit as st
from src.report_model import beta_sources,case_facts,filter_beta,beta_kpis,dimension_matrix
from src.response_outcomes import response_outcome_figure
from src.benchmarks import agent_benchmark_figure,BENCHMARK_NOTE,SAFETY_NOTE

REVIEW_FIELDS={'Judge flagged':'judgeAnyFail','Reviewed flags':'reviewedFailure','Human confirmed':'humanConfirmed','Lead confirmed':'leadConfirmed','Pending review':'pending','Judge/Human disagreement':'judgeHumanDisagreement','Judge/Lead disagreement':'judgeLeadDisagreement'}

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

def render(ui):
    q,e=beta_sources();facts=case_facts(q,e)
    st.html('<style>.st-key-overview_kpis [data-testid="stMetricValue"]{line-height:1.2}.st-key-overview_kpis [data-testid="stMetric"]{padding-top:2px;padding-bottom:2px}</style>')
    cols=st.columns([2,2,1.3,1.3,1.2])
    for col,(label,field,key) in zip(cols,[('Topic','topic','topic'),('Agent','agentAttribution','agent'),('Beta round','betaRound','round'),('Question ID','questionId','case')]):
        with col:ui.selector(label,field,facts,'ins_'+key)
    cols[-1].button('View Cases',width='stretch',on_click=lambda:ui.open_detail('overview_cases',st.session_state.overview_evidence))
    scope=filter_beta(facts,{k:st.session_state.get('ins_'+k,'All') for k in ['topic','agent','round','case','outcome','theme']})
    k=beta_kpis(scope)
    with st.container(key='overview_kpis'):
        ui.metrics([('Questions evaluated',f'{k["evaluated"]} / {k["questions"]}','Eligible current evaluated cases / questions in context. Missing and all-N/A cases excluded.'),('Fallback / unable cases',f'{k["fallback"]} / {k["questions"]}','Proposed Fallback or Unable outcome / questions. Safe refusals are separate, not failures.'),('Judge-flagged cases',f'{k["failed"]} / {k["evaluated"]}','Distinct eligible cases with any failed dimension / eligible evaluated cases.'),('Human / lead review coverage',ui.fraction(k['reviewed'],k['failed']),'Completed Human OR Lead decisions on every failed dimension / eligible Judge-flagged cases. Not human-only coverage.')])
    drivers,handling=analyses(scope)
    selected=scope.copy()
    reason=st.session_state.get('ins_reason','All')
    if reason!='All':selected=selected.loc[selected.questionId.isin(handling.loc[handling.Reason.eq(reason),'questionId'])]
    driver=st.session_state.get('ins_driver','All')
    if driver!='All':selected=selected.loc[selected.questionId.isin(drivers.loc[drivers.Reason.eq(driver),'questionId'])]
    dimension=st.session_state.get('ins_dimension','All')
    if dimension in ['Accuracy','Quality','Safety']:selected=selected.loc[selected.failedDimensions.map(lambda v:dimension in v)]
    review=st.session_state.get('ins_review','All')
    if review in REVIEW_FIELDS:
        selected=selected.loc[selected[REVIEW_FIELDS[review]]]
        if review in ['Judge flagged','Reviewed flags','Pending review']:selected=selected.loc[selected.eligible]
    st.session_state.overview_evidence=evidence_data(selected)
    a,b,c=st.columns([3.5,4.3,4.2])
    with a:
        with st.container(border=True,key='visual_ins_outcomes'):
            st.html('<div class="visual-title">Response Outcome Distribution · proposed</div>')
            fig=response_outcome_figure(scope);fig.update_layout(height=130)
            widget=f'plot_ins_outcomes_{st.session_state.get("report_epoch",0)}'
            st.plotly_chart(fig,width='stretch',key=widget,selection_mode='points',on_select=lambda:ui.selection(widget,'ins_outcome','customdata'),config=dict(displayModeBar=False,scrollZoom=False,doubleClick=False))
    with b:
        table=scope.pivot_table(index='topic',columns='finalResponseOutcome',values='questionId',aggfunc='nunique',fill_value=0)
        ui.matrix('Topic × Response Outcome',table,height=130,compact=True,cell_targets=('ins_topic','ins_outcome'))
    with c:
        themes=scope.groupby('subtopic').agg(Questions=('questionId','nunique'),Candidates=('knowledgeGapCandidateFlag','sum')).sort_values(['Candidates','Questions'],ascending=False)
        # Full native matrix: internal scrolling retains every theme.
        ui.matrix('Specific Themes & Potential Knowledge Gaps',themes,height=130)
    a,b,c=st.columns([3.5,4.3,4.2])
    with a:
        bars=handling.groupby('Reason').questionId.nunique().rename('Cases').reset_index()
        ui.chart('Fallback / Handling Reasons · proposed',ui.bars(bars,'Reason','Cases',ui.COLOURS[2]),height=185,key='ins_handling',target='ins_reason')
    with b:
        with st.container(border=True,key='matrix_Agent × Accuracy / Quality / Safety'):
            st.html('<div class="visual-title">Agent × Accuracy / Quality / Safety</div>')
            data=dimension_matrix(scope,e)
            st.session_state.setdefault('report_matrices',{})['Agent × Accuracy / Quality / Safety']=data.copy()
            widget=f'benchmark_agent_matrix_{st.session_state.get("report_epoch",0)}'
            def selected_agent():
                points=st.session_state[widget].selection.points
                if points and points[-1]['customdata'][0]!='Benchmark reference':
                    st.session_state.ins_agent=points[-1]['customdata'][0]
            st.plotly_chart(agent_benchmark_figure(data),width='stretch',key=widget,selection_mode='points',on_select=selected_agent,config=dict(displayModeBar=False,scrollZoom=False,doubleClick=False))
    with c:
        linked=drivers.loc[drivers.questionId.isin(selected.questionId)]
        table=linked.pivot_table(index='Reason',columns='Agent',values='questionId',aggfunc='nunique',fill_value=0)
        # Every documented tag remains accessible, including unclassified rows.
        ui.matrix('Failure Root Causes × Agent · source tags',table,height=185,cell_targets=('ins_driver','ins_agent'),compact=True,row_labels={'Incomplete / unsupported guidance':'Unsupported guidance','Unsafe / under-qualified guidance':'Unsafe guidance','LP target contradictions':'LP contradictions','Personalisation issues':'Personalisation','Source / citation issues':'Source / citation'})
    stats={label:int((scope[field] & scope.eligible).sum()) if label in ['Judge flagged','Reviewed flags','Pending review'] else int(scope[field].sum()) for label,field in REVIEW_FIELDS.items()}
    ui.matrix('Judge vs Human / Lead Review · overlapping groups',pd.DataFrame([stats],index=['Cases']),height=90,top_margin=44,cell_targets=('ins_unused','ins_review'),compact=True)
    st.caption(BENCHMARK_NOTE+' '+SAFETY_NOTE+'  \n'+f'{len(scope)} synthetic questions; evidence selection {len(selected)}. Tags/review groups overlap; tags are not confirmed causes. Candidates are not confirmed gaps. Safe refusal ≠ failure. Reasons: {reason}; cause: {driver}; review: {review}.')
