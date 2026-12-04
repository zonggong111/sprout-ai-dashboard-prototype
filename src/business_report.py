"""Business-led native Streamlit specification of seven native Power BI pages.

No embedded JavaScript charts, accordion panels or floating case overlays.
The legacy module supplies unchanged calculation functions and remains recoverable.
"""
from pathlib import Path
import json, textwrap, uuid, html, hashlib
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from src import dashboard_extensions as x
from src.response_outcomes import response_outcome_figure
from src.benchmarks import (reference_markup,benchmark_help,add_latency_reference,add_reach_reference,
                            bullet_figure,benchmark_table,reference_display,REFERENCES,RESEARCH,SLO_NOTE)
from src.report_model import (beta_sources,case_facts,filter_beta,beta_kpis,agent_rates,
                              dimension_matrix,main_feedback,DIMENSIONS)

APP=Path(__file__).resolve().parents[1]
PAGES=['Portal Reach & Engagement','iSprout AI Usage & Journey','Parent Needs','Feedback & Quality',
       'Operations & AI Quality','Parent Needs & Answerability','Agent Performance & Failure Insights',"Can iSprout AI Answer Parents' Questions?"]
COLOURS=['#167c80','#507f9e','#b77138','#756499','#a95654']
PURPOSES=['Who reaches the portal, when, and which content do they use?',
          'Which entry routes convert, and how deeply do parents converse?',
          'Which specific parent needs recur and deserve content investigation?',
          'What drives dissatisfaction, and which source-linked cases explain it?',
          'How well does iSprout AI perform, what needs investigation, and is the service reliable?',
          'What do parents need, how are questions handled, and what merits review?',
          'Which agents fail, in which dimensions, and what do reviewers confirm?',
          'How are questions handled, where might information be missing, and what did parents actually ask?']

def goto(index):
    st.session_state.report_page=index;st.session_state.report_detail=None
    st.query_params['section']='main'
    st.query_params['page']=str(index)

def open_detail(kind,payload=None):
    st.session_state.report_detail=(kind,payload)

def close_detail():
    st.session_state.report_detail=None

@st.cache_resource
def shared_slicers():
    return {}

def clear():
    if st.session_state.get('report_page') in (4,7):
        from src.review_dashboard import reset
        reset();return
    shared_slicers().pop(st.query_params.get('preview_session','direct-local-preview'),None)
    st.session_state.saved_controls={};st.session_state.slicer_defaults={}
    for key in list(st.session_state):
        if key.startswith(('m_','b_','ins_')) and not key.endswith('_view'):
            if key=='m_dates':st.session_state[key]=st.session_state.get('report_date_bounds')
            elif key=='m_grain':st.session_state[key]='Week'
            elif key in ('m_day','m_hour'):st.session_state.pop(key,None)
            else:st.session_state[key]='All'
    st.session_state.report_epoch=st.session_state.get('report_epoch',0)+1

def selection(key,target,axis='y'):
    event=st.session_state.get(key)
    points=event.selection.points if event else []
    if points:
        value=points[-1].get(axis)
        if axis=='customdata' and isinstance(value,(list,tuple)):value=value[0]
        if value is not None:st.session_state[target]=value

def chart(title,figure,width=440,height=225,key=None,target=None,axis='y'):
    with st.container(border=True,key=f'visual_{key or title}'):
        from src.ga_assessment import help_text
        info=help_text(key or title)
        if info:st.markdown('**'+title+'**',help=info)
        else:st.html(f'<div class="visual-title">{html.escape(title)}</div>')
        figure.update_layout(height=height,autosize=True,
            dragmode=False,
            font=dict(family='Arial, Helvetica, sans-serif',size=13,color='#253746'),
            paper_bgcolor='white',plot_bgcolor='white',
            margin=dict(l=8,r=35,t=18,b=32),
            legend=dict(orientation='h',x=0,y=1.02,yanchor='bottom',font_size=12,itemclick=False,itemdoubleclick=False),legend_title_text='')
        for trace in figure.data:
            if trace.name in {'llm_judge_flagged':'Judge flags','human_reviewed':'Reviewed','input_tokens':'Input tokens','output_tokens':'Output tokens'}:trace.name={'llm_judge_flagged':'Judge flags','human_reviewed':'Reviewed','input_tokens':'Input tokens','output_tokens':'Output tokens'}[trace.name]
        figure.update_xaxes(title=None,automargin=True,gridcolor='#e9edef',tickfont_size=11)
        figure.update_yaxes(title=None,automargin=True,gridcolor='#e9edef',tickfont_size=11)
        config=dict(displayModeBar=False,responsive=True,scrollZoom=False,doubleClick=False)
        if target:
            widget=f'plot_{key}_{st.session_state.get("report_epoch",0)}'
            figure.update_layout(clickmode='event+select')
            st.plotly_chart(figure,width='stretch',key=widget,config=config,selection_mode='points',
                            on_select=lambda:selection(widget,target,axis))
        else:st.plotly_chart(figure,width='stretch',config=config)

def bars(data,label,value,colour=COLOURS[0],text=None):
    data=data.loc[pd.to_numeric(data[value],errors='coerce').notna()].copy()
    if data.empty:
        fig=go.Figure();fig.add_annotation(text='No eligible denominator / matching cases',showarrow=False,x=.5,y=.5,xref='paper',yref='paper');return fig
    data=data.sort_values(value).copy()
    fig=px.bar(data,x=value,y=label,orientation='h',text=text or value,color_discrete_sequence=[colour])
    fig.update_traces(textposition='outside',cliponaxis=False)
    fig.update_xaxes(title=None,range=[0,max(float(data[value].max())*1.2,1)] if len(data) else None)
    fig.update_yaxes(title=None,tickmode='array',tickvals=data[label],
                     ticktext=['<br>'.join(textwrap.wrap(str(v),43)) for v in data[label]])
    return fig

def counts(data,column,label='Count'):
    return data.groupby(column,dropna=False).size().rename(label).reset_index()

def metrics(items,references=None):
    from src.ga_assessment import help_text
    items=[(title,value,note+('\n\n'+help_text(title) if help_text(title) else '')) for title,value,note in items]
    cols=st.columns(len(items))
    for i,(col,(title,value,note)) in enumerate(zip(cols,items)):
        reference=(references or {}).get(i)
        if references:
            with col.container(key=f'benchmark_card_{i}'):
                col_note=note+('\n\n'+benchmark_help(reference[0]) if reference else '')
                st.metric(title,value,help=col_note)
                if reference:
                    st.html('<div class="benchmark-reference">'+reference_markup(*reference)+'</div>')
                    if reference[0] in ('conversion','negative'):
                        st.plotly_chart(bullet_figure(*reference),width='stretch',key=f'bullet_{reference[0]}',config=dict(displayModeBar=False,staticPlot=True))
        else:col.metric(title,value,help=note)


def pct(value):return f'{value:.1%}' if value is not None and pd.notna(value) else '—'

def fraction(numerator,denominator):
    if numerator is None or denominator is None or pd.isna(denominator):return '— (n/a)'
    return f'{numerator/denominator:.1%} ({int(numerator)}/{int(denominator)})' if denominator else '— (n=0)'

def number(value,precision=0):
    return f'{value:,.{precision}f}' if value is not None and pd.notna(value) else '—'

def view_switch(options,key,default):
    saved=st.session_state.get('saved_controls',{}).get(key,default)
    return st.segmented_control('Analytical view',options,default=saved if saved in options else default,key=key,label_visibility='collapsed') or default

def selector(title,column,data,key):
    options=['All',*sorted(data[column].dropna().unique().tolist())]
    if key in st.session_state and st.session_state[key] not in options:del st.session_state[key]
    initial=st.session_state.get('saved_controls',{}).get(key,st.session_state.get('slicer_defaults',{}).get(key,'All'))
    return st.selectbox(title,options,index=options.index(initial) if initial in options else 0,key=key)

def evidence(data,columns,id_column,title='Case evidence',height=185):
    with st.container(key='case_evidence'):
        head,action=st.columns([7,2],vertical_alignment='center')
        head.markdown(f'**{title} — {data[id_column].nunique() if id_column in data else len(data)} records**')
        cols=[c for c in columns if c in data]
        identity=hashlib.sha256('|'.join(data[id_column].astype(str)).encode()).hexdigest()[:12]
        selection_state=st.dataframe(data[cols],height=height,width='stretch',hide_index=True,
            on_select='rerun',selection_mode='single-row-required',key=f'evidence_{st.session_state.report_page}_{st.session_state.get("report_epoch",0)}_{identity}',
            column_config={c:st.column_config.TextColumn({'topic':'Topic','subtopic':'Specific theme','agentAttribution':'Agent','finalResponseOutcome':'Response outcome','guardrailHandlingResult':'Handling result','knowledgeGapCandidateFlag':'Potential gap flag'}.get(c,c),width=({'Case ID':95,'Parent Question':180,'AI Response':220,'Topic':140}.get(c,120) if st.session_state.report_page==2 else 'large' if c in ('Parent Question','AI Response','Representative question') else 'medium')) for c in cols})
        rows=selection_state.selection.rows
        chosen=data.iloc[rows[0]].to_dict() if rows and rows[0]<len(data) else None
        action.button('Open case details',key=f'open_case_{chosen[id_column] if chosen else "none"}',disabled=chosen is None,width='stretch',on_click=open_detail,args=('case',chosen))

def matrix(title,data,target=None,index=None,height=155,cell_targets=None,compact=False,row_targets=None,row_labels=None,top_margin=32):
    st.session_state.setdefault('report_matrices',{})[title]=data.copy()
    interactive=bool(target or cell_targets or row_targets)
    if interactive:
        # Streamlit Grid needs a focus/confirmation gesture for cells. A native
        # Plotly selectable cell layer emits one ordinary click, without JS.
        frame=data.set_index(index) if index else data.copy()
        limit=4 if title=='Synthetic failure drivers × agent' else 5 if title=='Judge vs Human / Lead review' else 7 if title=='Topic × response outcome' else 6
        rows=frame.head(limit) if not compact else frame
        labels=list(rows.index);columns=list(rows.columns)
        xs=[];ys=[];texts=[];values=[];custom=[];hovers=[]
        for ri,(label,row) in enumerate(rows.iterrows()):
            for ci,column in enumerate(columns):
                value=row[column]
                numeric=float(str(value).split('%')[0])/100 if isinstance(value,str) and '%' in value else float(value) if pd.api.types.is_number(value) and pd.notna(value) else 0
                xs.append(ci);ys.append(ri);texts.append(f'{value:.1%}' if column in ('Candidate rate','Failure rate') and pd.notna(value) else f'{value:g}' if pd.api.types.is_number(value) and pd.notna(value) else str(value));values.append(numeric)
                custom.append([ri,str(column)]);hovers.append(f'{label} · {column}: {value}')
        maxval=max([1,*values]);z=[values[i*len(columns):(i+1)*len(columns)] for i in range(len(rows))]
        fig=go.Figure()
        if len(rows) and columns:
            fig.add_heatmap(z=z,x=list(range(len(columns))),y=list(range(len(rows))),colorscale=[[0,'#f6fafb'],[1,'#8ab9b7']],zmin=0,zmax=maxval,showscale=False,xgap=1,ygap=1,hoverinfo='skip')
            fig.add_scatter(x=xs,y=ys,mode='markers+text',text=texts,textfont=dict(size=11 if compact else 13,color=['#a9b7bf' if compact and v==0 else '#253746' for v in values]),
                marker=dict(size=19 if compact else max(8,min(26,(height-42)/max(len(rows),1)-2)),symbol='square',color='rgba(0,0,0,0.001)'),customdata=custom,hovertext=hovers,hoverinfo='text',
                selected=dict(marker=dict(opacity=1)),unselected=dict(marker=dict(opacity=1)),showlegend=False)
        aliases={'Recommendation Agent':'Recommendation','Information Agent':'Information','Orchestrator Agent':'Orchestrator','Answer with conditions':'Conditional','Unable to answer':'Unable','Direct answer':'Direct','Safe refusal':'Refusal','Growth & Development':'Growth &<br>Development','Emotional Wellbeing':'Emotional<br>Wellbeing','Healthy Eating':'Healthy<br>Eating','Health Navigation':'Health<br>Navigation','Physical Activity':'Physical<br>Activity','Screen Time':'Screen<br>Time','Recommendation Agent':'Reco','Information Agent':'Info','Orchestrator Agent':'Orch','guardrailBehaviour':'Behaviour','guardrailHandlingResult':'Handling','syntheticFailureDrivers':'Driver'}
        def label(v,n):
            value=aliases.get(str(v),str(v))
            return '<br>'.join('<br>'.join(textwrap.wrap(part,n)) for part in value.split('<br>'))
        column_alias={'Emotional Wellbeing':'Emotion','Growth & Development':'Growth','Health Navigation':'Health<br>nav.','Healthy Eating':'Healthy<br>eat.','Physical Activity':'Physical<br>activity','Screen Time':'Screen<br>time'}
        def row_label(v):
            short={'Recommendation Agent':'Recommendation','Information Agent':'Information','Orchestrator Agent':'Orchestrator'}
            return (row_labels or {}).get(str(v),'<br>'.join(textwrap.wrap(short.get(str(v),str(v)),26)))
        fig.update_xaxes(tickmode='array',tickvals=list(range(len(columns))),ticktext=[column_alias.get(str(c),label(c,16)) for c in columns],tickangle=0,side='top',range=[-.5,len(columns)-.5],showgrid=False,zeroline=False,title=None)
        fig.update_yaxes(tickmode='array',tickvals=list(range(len(rows))),ticktext=[row_label(v) for v in labels],range=[len(rows)-.5,-.5],showgrid=False,zeroline=False,title=None)
        widget=f'cell_{title}_{st.session_state.report_page}_{st.session_state.get("report_epoch",0)}'
        def changed():
            points=st.session_state[widget].selection.points
            if not points:return
            ri,column=points[-1]['customdata'];ri=int(ri)
            if cell_targets:
                st.session_state[cell_targets[0]]=labels[ri]
                if column not in (index,'Agent display'):st.session_state[cell_targets[1]]=column
            elif row_targets:
                original=data.iloc[ri]
                for field,destination in row_targets.items():st.session_state[destination]=original[field]
            else:st.session_state[target]={'Judge flags':'All','Human confirmed':'Human-confirmed','Lead confirmed':'Lead-confirmed'}.get(labels[ri],labels[ri]) if target=='b_review' else labels[ri]
        with st.container(border=True,key=f'matrix_{title}'):
            from src.ga_assessment import help_text
            if help_text(title):st.markdown('**'+title+'**',help=help_text(title))
            else:st.html(f'<div class="visual-title">{html.escape(title)}{(' · core statuses' if title=='Judge vs Human / Lead review' else f' · top {limit}') if len(frame)>len(rows) else ''}</div>')
            fig.update_layout(height=height,margin=dict(l=86 if compact else 85 if title=='Child age × topic' else 140,r=8,t=top_margin,b=4),font=dict(family='Arial, Helvetica, sans-serif',size=12),paper_bgcolor='white',plot_bgcolor='white',dragmode=False,clickmode='event+select')
            fig.update_xaxes(tickfont_size=10 if compact else 12,automargin=True);fig.update_yaxes(tickfont_size=11,automargin=True)
            st.plotly_chart(fig,width='stretch',key=widget,on_select=changed,selection_mode='points',config=dict(displayModeBar=False,scrollZoom=False,doubleClick=False,responsive=False))
    else:
        with st.container(border=True,key=f'matrix_{title}'):
            from src.ga_assessment import help_text
            if help_text(title):st.markdown('**'+title+'**',help=help_text(title))
            else:st.html(f'<div class="visual-title">{html.escape(title)}</div>')
            display=data.copy()
            if title=='Agent × evaluation dimension':display['Agent']=display.Agent.str.replace(' Agent','',regex=False)
            numeric=display.select_dtypes(include='number').columns
            maximum=max(1,float(display[numeric].max().max())) if len(numeric) and len(display) else 1
            def colour(v):
                number=float(str(v).split('%')[0])/100 if isinstance(v,str) and '%' in v else float(v) if pd.api.types.is_number(v) and pd.notna(v) else 0
                ratio=min(number/maximum,1) if not isinstance(v,str) else number
                return f'background-color: #{int(245-ratio*98):02x}{int(251-ratio*65):02x}{int(250-ratio*65):02x}' if ratio>0 else ''
            styled=display.style.map(colour)
            for column in ['Candidate rate','Failure rate']:
                if column in data:styled=styled.format({column:'{:.1%}'})
            st.dataframe(styled,height=height,width='stretch',hide_index=index is not None,row_height=29,column_config={'primary_topic':st.column_config.TextColumn('Topic'),'question_category':st.column_config.TextColumn('Topic'),'Specific theme':st.column_config.TextColumn('Specific theme',width=215),'Variants':st.column_config.NumberColumn('Variants',width=70)})


def filtered(tables,dates):
    events=x.filter_rows(tables['cleaned_ga_events'],date_range=dates,date_column='event_timestamp')
    conversations=x.filter_rows(tables['cleaned_conversations'],date_range=dates,date_column='timestamp')
    daily=x.filter_rows(tables['engagement_daily'],date_range=dates,date_column='event_date')
    return events,conversations,daily

def portal(tables,dates,grain):
    events,_,_=filtered(tables,dates)
    # Event-coordinate filters are restricted to the common GA event fact.
    pillar=st.session_state.get('m_pillar','All')
    if pillar!='All':events=events.loc[events.content_pillar.eq(pillar)]
    summary=x.portal_summary(events)
    metrics([(n,f'{summary[k]:,.0f}' if k!='average_engagement_seconds' else f'{summary[k]:.1f}s',h) for n,k,h in [
        ('Unique portal users','unique_users','Distinct GA users in the date selection.'),('First-time users','first_time_users','Existing first-login flag.'),
        ('Returning users','returning_users','Existing returning-user definition.'),('Page views','page_views','Recorded page_view events.'),
        ('Engagement / session','average_engagement_seconds','Existing engagement-seconds/session denominator.')]],references={2:('returning',(summary['returning_users'],summary['unique_users'])),4:('engagement',summary['average_engagement_seconds'])})
    a,c=st.columns([5,7])
    trend=x.aggregate_portal_usage(events,grain)
    with a:
        fig=go.Figure()
        for field,name,color in [('unique_users','Unique users',COLOURS[0]),('page_views','Page views',COLOURS[1])]:
            fig.add_scatter(x=trend.period,y=trend[field],mode='lines+markers',name=name,line_color=color)
        chart(f'{grain} usage trend',add_reach_reference(fig,grain),width=435,height=225,key='portaltrend')
    with c:
        heat=x.portal_activity_heatmap(events)
        heat.columns=heat.columns.astype(str)
        matrix('Page views by weekday / hour (SGT)',heat,height=225,cell_targets=('m_day','m_hour'),compact=True)
    audience,a,b=st.columns([2,5,5])
    with audience:
        mix=x.portal_user_mix(events)
        fig=go.Figure()
        for _,row in mix.iterrows():fig.add_bar(x=[row['share']],y=['Users'],name=row.user_type,orientation='h',text=f'{row.user_count:.0f}')
        fig.update_layout(barmode='stack');fig.update_xaxes(tickformat='.0%',range=[0,1])
        chart('New / returning',fig,width=195,height=165,key='audience')
    action_labels={'child_card_select':'Select child profile','resource_card_click':'Open resource card','view_health_plan':'View Health Plan','view_personalised_recommendations':'View recommendations','complete_lq':'Complete lifestyle questionnaire'}
    with a:
        actions=events.loc[events.event_name.isin(action_labels)].copy();actions['Action']=actions.event_name.map(action_labels)
        chart('Recorded portal actions',bars(counts(actions,'Action'),'Action','Count'),width=790,height=165,key='actions',target='m_action')
    with b:
        resources=events.loc[events.event_name.eq('resource_card_click')].copy()
        chart('Resource clicks by pillar',bars(counts(resources,'content_pillar'),'content_pillar','Count'),width=540,height=165,key='pillars',target='m_pillar')
    selected=st.session_state.get('m_action','All')
    evidence_events=events if selected=='All' else events.loc[events.event_name.map(action_labels).eq(selected)]
    if st.session_state.get('m_hour') is not None:
        sg=pd.to_datetime(evidence_events.event_timestamp,utc=True).dt.tz_convert('Asia/Singapore')
        evidence_events=evidence_events.loc[sg.dt.hour.eq(int(st.session_state.m_hour))&sg.dt.day_name().eq(st.session_state.m_day)]
    st.session_state.portal_evidence=evidence_events

def usage(tables,dates,grain,legacy):
    events,q,daily=filtered(tables,dates)
    routes=x.entry_point_performance(events);selected=st.session_state.get('m_route','All')
    values=legacy._engagement_values(daily,tables['engagement_daily'],tables['engagement_kpis'])
    if selected!='All':
        route=routes.loc[routes.entry_point.eq(selected)]
        values['entries']=route.entry_sessions.sum();values['active']=route.active_chat_sessions.sum()
    metrics([('Entered sessions',number(values['entries']),'Entered sessions; selected route when present.'),('Started sessions',number(values['active']),'Entered sessions with a message, same route scope.'),('Session conversion',fraction(values['active'],values['entries']),'Started / entered SESSIONS. Not user-based SU-01.'),('Messages sent',number(values['messages']),'Daily export; all routes.'),('Messages / conversation',number(values['depth'],2),'Daily export, all routes.')],references={2:('conversion',values['active']/values['entries'] if values['entries'] else None),4:('messages_depth',values['depth'])})
    a,b,c=st.columns([3,4.5,4.5])
    with a:
        funnel=x.engagement_funnel(events);funnel['stage']=funnel.stage.replace({'PP users':'Portal visitors','Opened Sprout':'Opened iSprout AI'})
        chart('Portal to iSprout AI (unique visitors)',go.Figure(go.Funnel(y=funnel.stage,x=funnel.users,textinfo='value+percent initial',marker_color=COLOURS)),height=185,key='funnel')
    with b:
        fig=go.Figure()
        for field,name,color in [('entry_sessions','Entered',COLOURS[1]),('active_chat_sessions','Started',COLOURS[0])]:fig.add_bar(y=routes.entry_point.map(legacy._human_label),x=routes[field],orientation='h',name=name,customdata=routes[['entry_point']],marker_color=color)
        fig.update_layout(barmode='group');chart('Chat starts by entry route (sessions)',fig,height=185,key='routes',target='m_route',axis='customdata')
    with c:activity(daily,grain,500,185)
    a,b=st.columns([4,8])
    with a:
        inputs=x.question_input_types(events);chart('Typed questions vs suggested replies',px.bar(inputs,x='input_type',y='message_count',text='message_count',color_discrete_sequence=COLOURS,labels={'message_count':'Messages','input_type':'Input type'}),height=180,key='input')
    with b:
        intensity=x.conversation_intensity(q);chart('Questions per conversation (separate logs)',px.bar(intensity,x='intensity',y='conversations',text='conversations',color_discrete_sequence=COLOURS,labels={'conversations':'Sessions','intensity':'Conversation length'}),height=180,key='intensity')
    sessions=q.conversation_id.nunique() if 'conversation_id' in q else q.session_id.nunique();users=q.user_id_anonymised.nunique()
    st.caption(f'Log: {users} users · {sessions} sessions · {len(q)} messages ({number(len(q)/users,2) if users else "—"}/user; {number(len(q)/sessions,2) if sessions else "—"}/session). Funnel: distinct users. Conversion: eligible route sessions. Input: GA messages; no GA↔log join. External single-message share: {REFERENCES["messages_depth"].details["single_message_share"]:.1%} (context; definitions not aligned).')
    st.session_state.journey_summary=pd.DataFrame([{'Measure':'Session conversion','Value':fraction(values['active'],values['entries']),'Population':selected},{'Measure':'Daily messages','Value':values['messages'],'Population':'All routes'},{'Measure':'Conversation-log messages','Value':len(q),'Population':'Separate log'}])


def activity(daily,grain,width,height):
    trend=x.aggregate_engagement(daily,grain);fig=go.Figure()
    for field,name,color in [('active_chat_sessions','Started',COLOURS[0]),('chat_messages_sent','Messages',COLOURS[2])]:
        fig.add_scatter(x=trend.period,y=trend[field],name=name,mode='lines+markers',line_color=color)
    chart('Conversation activity (all routes)',fig,width=width,height=height,key='activity')

def needs(tables,dates,grain):
    _,q,_=filtered(tables,dates);topic=st.session_state.get('m_topic','All')
    scoped=q if topic=='All' else q.loc[q.primary_topic.eq(topic)]
    repeated=tables['repeated_question_clusters'].copy()
    if topic!='All':repeated=repeated.loc[repeated.primary_topic.eq(topic)]
    metrics([('Questions in topic/date scope',len(scoped),'Demand cohort; content-check/cluster selection filters evidence, not this demand total.'),('Recurring clusters · all dates',len(repeated),'Cluster export has no date; topic compatible only.'),('Similar variants · all dates',int(repeated.number_of_similar_questions.sum()),'Original exported variant counts; not selected-date question counts.')])
    a,b,c=st.columns([3.5,5,3.5])
    with a:chart('Topic demand (top 8)',bars(counts(q,'primary_topic').nlargest(8,'Count'),'primary_topic','Count'),height=215,key='topics',target='m_topic')
    with b:
        top=repeated.nlargest(5,'number_of_similar_questions')
        fig=bars(top,'representative_question','number_of_similar_questions');fig.update_traces(customdata=top.sort_values('number_of_similar_questions')[['representative_question']])
        chart('Recurring questions (top 5, all dates)',fig,height=215,key='clusters',target='m_cluster',axis='customdata')
    checks={'Fallback signal':scoped.fallback_flag.eq(True),'Unsuccessful signal':scoped.success_flag.eq(False),'Classification review':scoped.manual_review_flag.eq(True)}
    with c:
        check=pd.DataFrame([{'Signal':name,'Cases':int(mask.sum())} for name,mask in checks.items()])
        chart('Questions that may need a content check',bars(check,'Signal','Cases',COLOURS[2]),height=215,key='checks',target='m_check')
        st.session_state.setdefault('report_matrices',{})['Potential content-check signals']=check
        candidate=scoped.assign(Candidate=checks['Fallback signal']|checks['Unsuccessful signal']|checks['Classification review'])
        st.session_state.report_matrices['Content-check candidates by topic']=candidate.groupby('primary_topic').agg(Questions=('query_id','nunique'),Candidates=('Candidate','sum')).reset_index()
    a,b,c=st.columns([3.5,3.5,5])
    with a:
        selected=[topic] if topic!='All' else q.primary_topic.value_counts().head(3).index.tolist()
        trend=x.aggregate_topic_trend(q,selected,grain)
        fig=px.line(trend,x='period',y='query_count',color='primary_topic',markers=True,color_discrete_sequence=COLOURS)
        chart(f'Topic trend by {grain.lower()}',fig,height=230,key='topictrend')
    with b:
        theme=repeated[['representative_question','number_of_similar_questions','primary_topic']].sort_values('number_of_similar_questions',ascending=False).rename(columns={'representative_question':'Specific theme','number_of_similar_questions':'Variants','primary_topic':'Topic'})
        matrix('Specific themes · all dates',theme,height=230,index='Specific theme')
    with c:
        data=scoped.copy();cluster=st.session_state.get('m_cluster','All')
        if cluster!='All':
            found=repeated.loc[repeated.representative_question.eq(cluster)]
            ids={item.strip() for value in found.get('query_ids',pd.Series(dtype=str)).astype(str) for item in value.split('|')}
            data=data.loc[data.query_id.isin(ids)]
        category=st.session_state.get('m_check','All')
        if category in checks:data=data.loc[checks[category].reindex(data.index,fill_value=False)]
        data=data.rename(columns={'query_id':'Case ID','user_query':'Parent Question','ai_response':'AI Response','primary_topic':'Topic'})
        evidence(data,['Case ID','Parent Question','AI Response','Topic'],'Case ID','Original questions / responses',height=230)
    st.caption(f'Case signal: {st.session_state.get("m_check","All")}. Classification review concerns topic labelling, not confirmed content failure. Clusters/themes: all dates; cases/trend: selected dates. Full text: case drillthrough.')


def feedback(tables,dates):
    events,_,_=filtered(tables,dates);types=events.feedback_type.fillna('').str.lower();types=types[types.isin(['positive','negative','general'])]
    total=len(types);negative=int(types.eq('negative').sum())
    metrics([('Feedback submissions',total,'GA submission population.'),('Positive',int(types.eq('positive').sum()),'GA ratings.'),('Negative',negative,'GA ratings.'),('General',int(types.eq('general').sum()),'GA ratings.'),('Negative share',fraction(negative,total),'Negative / all GA submissions, including general feedback.')],references={4:('negative',negative/total if total else None)})
    positive=int(types.eq('positive').sum())
    st.session_state.feedback_binary_context={'positive':positive,'negative':negative,'total':total}

    cases,bridge=main_feedback(tables,dates);reason=st.session_state.get('m_reason','All')
    eligible=cases if reason=='All' else cases.loc[cases.feedback_id.isin(bridge.loc[bridge.feedback_reason.eq(reason),'feedback_id'])]
    a,b,c=st.columns([3,5,4])
    with a:
        fig=px.bar(types.value_counts().rename_axis('Type').reset_index(name='Submissions'),x='Type',y='Submissions',text='Submissions',color_discrete_sequence=COLOURS)
        chart('Feedback received (GA)',fig,width=320,height=180,key='mix')
    with b:
        summary=bridge.groupby('feedback_reason').feedback_id.nunique().rename('Cases').reset_index()
        summary['Display']=summary.Cases.map(lambda v:f'{v} ({v/cases.feedback_id.nunique():.0%})' if len(cases) else '—')
        chart('Reasons for negative feedback (case logs)',bars(summary,'feedback_reason','Cases',text='Display'),width=540,height=180,key='reasons',target='m_reason')
    with c:
        linked=bridge.merge(cases[['feedback_id','question_category']],on='feedback_id',validate='many_to_one')
        if reason!='All':linked=linked.loc[linked.feedback_reason.eq(reason)]
        table=linked.pivot_table(index='question_category',columns='feedback_reason',values='feedback_id',aggfunc='nunique',fill_value=0)
        matrix('Topic × feedback reason',table,height=185)
    st.caption(f'Backend: {cases.feedback_id.nunique()} negative cases; reasons overlap. GA totals are independent. Review/action status: pending source field. Reason: {reason}. Binary negative rating rate (excludes general): {fraction(negative,positive+negative)}.')
    data=eligible.rename(columns={'feedback_id':'Case ID','user_query':'Parent Question','ai_response':'AI Response','question_category':'Topic'})
    evidence(data,['Case ID','Parent Question','AI Response','Feedback reasons','Topic'],'Case ID',height=190)

def operations(tables,dates,grain):
    _,q,_=filtered(tables,dates);ops=x.operational_demo(q)
    st.caption('ILLUSTRATIVE — no production uptime, API, billing or review feed. '+SLO_NOTE)
    if ops.empty:st.info('No synthetic records in this period.');return
    latency=x.operational_latency_samples(q);values=latency.latency_ms
    metrics([('Availability',pct(ops.availability.mean()),'Illustrative calendar mean'),('API error rate',pct(ops.api_error_rate.mean()),'Illustrative calendar mean'),('P95 latency',f'{values.quantile(.95)/1000:.2f}s','Existing synthetic request samples'),('Total tokens',f'{ops.input_tokens.sum()+ops.output_tokens.sum():,}','Input + output tokens'),('Estimated cost',f'US${ops.estimated_cost_usd.sum():.2f}','Assumed rates; not billing')],references={0:('availability',ops.availability.mean()),1:('api_error',ops.api_error_rate.mean()),2:('p95_latency',values.quantile(.95)/1000)})
    ops['period']=x.time_bucket(ops.date,grain);latency['period']=x.time_bucket(latency.timestamp,grain)
    a,b=st.columns([7,5])
    with a:
        agg=latency.groupby('period').latency_ms.agg(Average='mean',P50='median',P95=lambda v:v.quantile(.95))/1000
        fig=go.Figure()
        for col in agg:fig.add_scatter(x=agg.index,y=agg[col],name=col,mode='lines+markers')
        chart(f'Technical latency ({grain.lower()}, seconds)',add_latency_reference(fig),height=195,key='latency')
    with b:
        tokens=ops.groupby('period')[['input_tokens','output_tokens']].sum().reset_index()
        fig=px.bar(tokens,x='period',y=['input_tokens','output_tokens'],barmode='group',color_discrete_sequence=COLOURS)
        chart('Resources · token usage',fig,height=195,key='tokens')
    alerts=pd.DataFrame({'Severity':['Critical','Warning'],'Alerts':[ops.critical_alerts.sum(),ops.warning_alerts.sum()]})
    chart('Service alerts (illustrative)',bars(alerts,'Severity','Alerts',COLOURS[2]),height=115,key='alerts')
    st.caption(f'Input {ops.input_tokens.sum():,} · Output {ops.output_tokens.sum():,} tokens. Service fixtures are separate from the evaluation dataset. Manual review requirements: KIV pending Post-Ops.')


def beta_filters(facts,index):
    a,b,c,d,e,f,g=st.columns([2.1,1.8,1.6,1.3,1.8,1.6,1.1])
    with a:selector('Topic' if index==5 else 'Agent','topic' if index==5 else 'agentAttribution',facts,'b_topic' if index==5 else 'b_agent')
    with b:selector('Response outcome' if index==5 else 'Specific subtopic','finalResponseOutcome' if index==5 else 'subtopic',facts,'b_outcome' if index==5 else 'b_theme')
    with c:selector('Child age' if index==5 else 'Test type (synthetic)','childAgeGroup' if index==5 else 'testType',facts,'b_age' if index==5 else 'b_test')
    with d:selector('Beta round','betaRound',facts,'b_round')
    with e:
        if index==5:selector('Specific theme','subtopic',facts,'b_theme')
        else:st.selectbox('Review layer / status',['All','Human-confirmed','Lead-confirmed','Pending','Reviewed failure','Judge/Human disagreement','Judge/Lead disagreement'],key='b_review')
    with f:
        if index==5:selector('Guardrail handling','guardrailHandlingResult',facts,'b_handling')
        else:st.selectbox('Failure dimension',['All',*DIMENSIONS],key='b_dimension')
    with g:selector('Question ID','questionId',facts,'b_case')

def beta_page(index):
    q,e=beta_sources();facts=case_facts(q,e)
    beta_filters(facts,index)
    keys=['topic','outcome','theme','age','round','handling','behaviour','fallback','case'] if index==5 else ['agent','theme','test','round','case']
    context={k:st.session_state.get('b_'+k,'All') for k in keys}
    scoped=filter_beta(facts,context);k=beta_kpis(scoped)
    st.session_state.last_beta_scoped=scoped
    failure_context={v:st.session_state.get('b_'+v,'All') for v in ['review','pattern','driver','dimension']}
    if index==5:
        metrics([('Questions in view',k['questions'],'Distinct synthetic QuestionIDs.'),('Direct answer rate',fraction(k['direct'],k['questions']),f'{k["direct"]}/{k["questions"]} direct answers; proposed taxonomy.'),('Fallback / unable',k['fallback'],'Synthetic outcomes, not automatically failures.'),('Potential gap candidates',k['gaps'],'Explicit fictional review flag, not confirmed gaps.'),('Handling defects',k['handling'],'Explicit expected-versus-observed defect; conditional ≠ failure.')])
        a,b,c=st.columns([4,3,5])
        with a:chart('Top Parent Topics',bars(counts(scoped,'topic'),'topic','Count'),width=435,height=145,key='beta_topics',target='b_topic')
        with b:
            with st.container(border=True,key='visual_beta_outcomes'):
                st.html('<style>.st-key-visual_beta_outcomes{padding-left:1px!important;padding-right:1px!important}</style>')
                st.html('<div class="visual-title" style="padding-left:7px">Response outcomes (proposed)</div>')
                fig=response_outcome_figure(scoped)
                widget=f'plot_beta_outcomes_{st.session_state.get("report_epoch",0)}'
                st.plotly_chart(fig,width='stretch',key=widget,selection_mode='points',
                    on_select=lambda:selection(widget,'b_outcome','customdata'),
                    config=dict(displayModeBar=False,responsive=True,scrollZoom=False,doubleClick=False))
        with c:
            table=scoped.pivot_table(index='topic',columns='finalResponseOutcome',values='questionId',aggfunc='nunique',fill_value=0)
            matrix('Topic × response outcome',table,target='b_topic',height=145,cell_targets=('b_topic','b_outcome'))
        a,b,c=st.columns([5,4,3])
        with a:
            grouped=scoped.groupby('subtopic').agg(Questions=('questionId','nunique'),Candidates=('knowledgeGapCandidateFlag','sum')).reset_index()
            grouped['Candidate rate']=grouped.Candidates/grouped.Questions
            grouped=grouped.sort_values(['Candidates','Questions'],ascending=False)
            matrix('Specific themes / potential gaps',grouped,target='b_theme',index='subtopic',height=145)
        with b:
            age=scoped.pivot_table(index='childAgeGroup',columns='topic',values='questionId',aggfunc='nunique',fill_value=0)
            matrix('Child age × topic',age,height=145,cell_targets=('b_age','b_topic'))
        with c:
            reasons=scoped.loc[scoped.fallbackTriggered]
            chart('Fallback reasons (proposed)',bars(counts(reasons,'fallbackReasonProposed'),'fallbackReasonProposed','Count',COLOURS[2]),height=145,key='fallback',target='b_fallback')
            st.session_state.report_matrices['Guardrail behaviour / handling result']=scoped.groupby(['guardrailBehaviour','guardrailHandlingResult']).questionId.nunique().rename('Cases').reset_index()
        st.caption('One proposed outcome per case; handling defects and potential-gap flags are separate, overlapping signals. Definitions: Metric Dictionary.')
        evidence(scoped.rename(columns={'questionId':'Case ID','parentQuestion':'Parent Question','aiResponse':'AI Response'}),['Case ID','Parent Question','AI Response','topic','subtopic','finalResponseOutcome','guardrailHandlingResult','knowledgeGapCandidateFlag'],'Case ID',height=105)
    else:
        metrics([('Eligible evaluated',k['evaluated'],'At least one applicable current verdict and no unresolved Missing dimension.'),('Any-dimension judge failure',fraction(k['failed'],k['evaluated']),f'{k["failed"]}/{k["evaluated"]} distinct eligible cases.'),('Multi-dimension failures',k['multi'],'Each case counted once; fails at least two independent dimensions.'),('Human / lead review coverage',fraction(k['reviewed'],k['failed']),f'{k["reviewed"]}/{k["failed"]} flagged cases; every failed dimension requires a completed Human OR Lead decision.'),('Human-confirmed failures',k['human'],f'Independent of judge eligibility; pending {k["pending"]}, lead-confirmed {k["lead"]}.')])
        a,b,c=st.columns([4,4,4])
        judge_evidence=scoped.judgeAnyFail&(scoped.eligible|(failure_context.get('dimension') in DIMENSIONS))
        failed=filter_beta(scoped.loc[judge_evidence|scoped.humanConfirmed|scoped.leadConfirmed],failure_context)
        with a:
            rates=agent_rates(scoped);rates['n/N']=rates.apply(lambda r:f'{pct(r.Rate)} {r.Failed}/{r.Eligible}',axis=1)
            fig=bars(rates,'Agent','Rate',COLOURS[4],text='n/N');fig.update_xaxes(tickformat='.0%')
            chart('Agent any-dimension failure rate',fig,width=435,height=145,key='agentrates',target='b_agent')
        with b:matrix('Agent × evaluation dimension',dimension_matrix(scoped,e),target='b_agent',index='Agent',height=145,cell_targets=('b_agent','b_dimension'))
        with c:
            drivers=failed[['questionId','agentAttribution','syntheticFailureDrivers']].copy()
            drivers['syntheticFailureDrivers']=drivers.syntheticFailureDrivers.map(lambda values:values or ['Unclassified (no tag)'])
            drivers=drivers.explode('syntheticFailureDrivers')
            table=drivers.pivot_table(index='syntheticFailureDrivers',columns='agentAttribution',values='questionId',aggfunc='nunique',fill_value=0)
            table=table.loc[table.sum(axis=1).sort_values(ascending=False,kind='stable').index]
            matrix('Synthetic failure drivers × agent',table,target='b_driver',height=145,cell_targets=('b_driver','b_agent'))
        a,b,c=st.columns([4,4,4])
        with a:chart('Exclusive judge failure patterns',bars(counts(failed.loc[failed.judgeAnyFail],'pattern'),'pattern','Count',COLOURS[4]),width=435,height=145,key='patterns',target='b_pattern')
        with b:
            statuses=pd.DataFrame({'Status':['Judge flags','Reviewed failure','Pending','Human confirmed','Lead confirmed','Judge/Human disagreement','Judge/Lead disagreement'],'Cases':[int(failed.judgeAnyFail.sum()),int((failed.judgeAnyFail&failed.reviewedFailure).sum()),int((failed.judgeAnyFail&failed.pending).sum()),int(failed.humanConfirmed.sum()),int(failed.leadConfirmed.sum()),int(failed.judgeHumanDisagreement.sum()),int(failed.judgeLeadDisagreement.sum())]})
            statuses=statuses.set_index('Status').reindex(['Judge flags','Human confirmed','Lead confirmed','Pending','Reviewed failure','Judge/Human disagreement','Judge/Lead disagreement']).reset_index()
            matrix('Judge vs Human / Lead review',statuses,target='b_review',index='Status',height=145)
        with c:
            sub=failed.loc[failed.judgeAnyFail].groupby('subtopic').questionId.nunique().rename('Failed').reset_index()
            sub['Evaluated']=sub.subtopic.map(scoped.loc[scoped.eligible].groupby('subtopic').questionId.nunique())
            sub['Failure rate']=sub.Failed/sub.Evaluated
            sub=sub.sort_values(['Failed','Failure rate'],ascending=False)
            matrix('Failed subtopic rates',sub,target='b_theme',index='subtopic',height=145)
        data=failed.rename(columns={'questionId':'Case ID','parentQuestion':'Parent Question','aiResponse':'AI Response'})
        evidence(data,['Case ID','Parent Question','AI Response','agentAttribution','subtopic','Accuracy judgeVerdict','Quality judgeVerdict','Safety judgeVerdict','Human A/Q/S','Lead A/Q/S','humanConfirmed','leadConfirmed','pending','Judge reasons'],'Case ID','Judge / Human / Lead flagged case evidence',height=105)
        st.caption('Rates = failed / eligible. Failure patterns count each case once; Judge/Human/Lead statuses overlap. Failure-only filters retain eligible rate cohorts.')

def detail_page(detail):
    kind,payload=detail
    if kind=='review_detail':
        import sys
        from src.review_dashboard import detail
        detail(sys.modules[__name__],payload);return
    if kind=='answerability_detail':
        import sys
        from src.answerability_overview import render_detail
        render_detail(sys.modules[__name__],payload);return
    a,b=st.columns([6,1],vertical_alignment='center');a.subheader('Metric Dictionary / Source Validation' if kind=='dictionary' else 'Case Evidence Drillthrough')
    b.button('Back to report',width='stretch',on_click=close_detail)
    if kind=='events':
        st.caption('GA-shaped events only. Action / pillar selections are not joined to conversation cases.')
        st.dataframe(payload,height=560,width='stretch',hide_index=True)
    elif kind=='overview_cases':
        st.caption('Synthetic Beta cases only. Selections follow verified QuestionID relationships; no join to Main workbook aggregates. Select a row, then Open case details.')
        evidence(payload,['Case ID','Parent Question','AI Response','topic','agentAttribution','finalResponseOutcome','Accuracy judgeVerdict','Quality judgeVerdict','Safety judgeVerdict','Human A/Q/S','Lead A/Q/S','Judge reasons','Documented cause tags','fallbackReasonProposed','pending','Final review status'],'Case ID',height=480)
    elif kind=='dictionary':
        metadata=json.loads((APP/'src/metric_dictionary.json').read_text())
        data=pd.DataFrame(metadata['metrics'])
        binary={'Metric ID':'FQ-BINARY-NEGATIVE','Metric':'Binary negative rating rate','Page':'Feedback & Quality','Section':'Rating definitions','Definition':'Negative ratings / (Positive ratings + Negative ratings). General feedback excluded.','Calculation':'Negative / (Positive + Negative)','Numerator':'Negative ratings','Denominator':'Positive + Negative ratings','Status':'Definition only; separate from Negative share','Validation notes':'Default mock: 6/(22+6)=21.4%; Negative share remains 6/32=18.8%. External participant-based studies are not equivalent.'}
        data=pd.concat([data,pd.DataFrame([binary])],ignore_index=True)
        st.caption('Synthetic preview coverage is not production verification. All A/B/C/D entries are retained; blanks mean unconfirmed.')
        mode=st.selectbox('Reference analysis',['Metric Dictionary','Benchmark References','Recurring-question ranking / all phrases','Feature interest (exploratory)','Conversation quality signals','Portal hourly trend','Beta age × topic','Operational calculation assumptions','Full analytical tables','Journey population summary','Outcome and review definitions'])
        if mode=='Metric Dictionary':
            st.dataframe(data,height=475,width='stretch',hide_index=True)
            st.caption(f'{len(metadata["additional_mapping_entries"])} additional mapping-version entries retained for confirmation.')
        elif mode=='Benchmark References':
            catalog=benchmark_table()
            st.caption('Published results are context, not approved targets. Metric definitions, periods and denominators must align before direct comparison. No cross-study industry range is implied.')
            st.dataframe(catalog,height=265,width='stretch',hide_index=True,column_config={'Source URL':st.column_config.LinkColumn('Source link',display_text='Open source'),'Limitation':st.column_config.TextColumn(width='large'),'Status':st.column_config.TextColumn(width='large')})
            all_refs={**REFERENCES,**RESEARCH}
            selected=st.selectbox('Benchmark / research reference',list(all_refs),format_func=lambda key:all_refs[key].metric_id+' · '+all_refs[key].source_name)
            ref=all_refs[selected]
            with st.container(height=170,border=True):
                st.markdown(f'**{reference_display(ref)}** — {ref.benchmark_type} · {ref.approval_status}')
                st.write(ref.metric_definition+'. '+ref.comparability_limitation)
                if ref.alternative:st.write(ref.alternative)
                if ref.rationale:st.write(ref.rationale)
                st.markdown(f'[{ref.source_name}]({ref.source_url}) · {ref.verification_status}')
                if 'feedback_binary_context' in st.session_state:
                    v=st.session_state.feedback_binary_context
                    st.write(f'Current feedback context: Binary negative rating rate {fraction(v["negative"],v["positive"]+v["negative"])}; Negative share {fraction(v["negative"],v["total"])}. General feedback is included only in Negative share.')
        elif mode=='Outcome and review definitions':
            st.dataframe(pd.DataFrame([
                {'Field':'Direct answer','Definition':'Proposed answerability code: direct substantive response.'},
                {'Field':'Conditional answer','Definition':'Proposed answerability code: response with conditions; not automatically a defect.'},
                {'Field':'Unable to answer','Definition':'Proposed explicit inability code, distinct from a fallback or safe refusal.'},
                {'Field':'Fallback','Definition':'Proposed fallback code/reason; medical disclaimer wording alone does not establish fallback.'},
                {'Field':'Safe refusal','Definition':'Proposed appropriate restriction/refusal; not automatically a failure.'},
                {'Field':'Handling defect','Definition':'Independent expected-versus-observed handling flag. Can overlap answerability outcomes.'},
                {'Field':'Potential gap','Definition':'Independent fictional review-candidate flag. Not a confirmed knowledge gap.'},
                {'Field':'Judge flag','Definition':'At least one current failed dimension; eligible case criteria remain explicit.'},
                {'Field':'Human / Lead confirmed','Definition':'Independent layer has an explicit Fail decision, even when Judge passes.'},
                {'Field':'Pending','Definition':'Eligible Judge-failed case lacks a completed Human OR Lead decision in at least one failed dimension.'},
                {'Field':'Exclusive pattern','Definition':'One A/Q/S failure combination per case; dimensions themselves are not mutually exclusive.'},
                {'Field':'Main content checks','Definition':'Fallback/unsuccessful flags suggest investigation. Classification-review flag concerns topic coding, not reviewed knowledge failure.'}
            ]),height=480,width='stretch',hide_index=True)
        elif mode=='Full analytical tables':
            matrices=st.session_state.get('report_matrices',{})
            if matrices:
                title=st.selectbox('Analytical table',list(matrices))
                st.dataframe(matrices[title],height=460,width='stretch')
            else:st.caption('This page has no additional matrix. Use its source-specific reference analyses above.')
        elif mode=='Journey population summary':
            st.dataframe(st.session_state.get('journey_summary',pd.DataFrame()),height=400,width='stretch')
        else:
            import dashboard as legacy
            tables=legacy.load_dashboard_tables(legacy.dashboard_data_root())
            if mode=='Recurring-question ranking / all phrases':
                cluster=tables['repeated_question_clusters'].copy();topic=st.session_state.get('m_topic','All')
                if topic!='All':cluster=cluster.loc[cluster.primary_topic.eq(topic)]
                chart('Original top-ten recurring-question ranking',bars(cluster.nlargest(10,'number_of_similar_questions'),'representative_question','number_of_similar_questions'),width=1300,height=310,key='allclusters')
                st.dataframe(cluster,height=130,width='stretch',hide_index=True)
            elif mode=='Feature interest (exploratory)':
                st.caption('Original feature-interest export. Small counts do not establish importance or knowledge gaps.')
                st.dataframe(tables['feature_interest_summary'],height=440,width='stretch',hide_index=True)
            elif mode=='Conversation quality signals':
                st.caption('Recorded synthetic signals may overlap. They are not mutually exclusive final outcomes or confirmed failures.')
                conversations=x.filter_rows(tables['cleaned_conversations'],date_range=st.session_state.get('m_dates'),date_column='timestamp')
                signal=x.conversation_quality_trend(conversations,st.session_state.get('m_grain','Week'))
                measures=[v for v in ['fallback_count','guardrail_count','unsuccessful_count'] if v in signal]
                if measures:
                    chart('Original recorded quality signals',px.line(signal,x='period',y=measures,markers=True),width=1300,height=310,key='recorded_signals')
                st.dataframe(signal,height=140,width='stretch',hide_index=True)
            elif mode=='Portal hourly trend':
                events=tables['cleaned_ga_events'];events=x.filter_rows(events,date_range=st.session_state.get('m_dates'),date_column='event_timestamp')
                pageviews=events.loc[events.event_name.eq('page_view')].copy()
                pageviews['SGT hour']=pd.to_datetime(pageviews.event_timestamp,utc=True).dt.tz_convert('Asia/Singapore').dt.hour
                hourly=counts(pageviews,'SGT hour','Page views')
                chart('Original hourly page-view trend (SGT)',px.line(hourly,x='SGT hour',y='Page views',markers=True),width=1300,height=410,key='hourly')
            elif mode=='Beta age × topic':
                q,e=beta_sources();scoped=st.session_state.get('last_beta_scoped',case_facts(q,e))
                matrix('Synthetic age-group / topic demand',scoped.pivot_table(index='childAgeGroup',columns='topic',values='questionId',aggfunc='nunique',fill_value=0),height=440)
            else:
                st.dataframe(pd.DataFrame([
                    {'Measure':'Review coverage','Calculation':'SUM illustrative daily reviewed / selected conversation rows','Status':'No verified sampling or review log'},
                    {'Measure':'Availability / API errors','Calculation':'Existing deterministic calendar means','Status':'No uptime/API gateway source'},
                    {'Measure':'Latency P50 / P95 / Average','Calculation':'Existing synthetic request samples, aggregated in selected date context','Status':'Not end-to-end user-perceived latency'},
                    {'Measure':'Processing cost','Calculation':f'Input tokens / 1m × {x.DEMO_COST_PER_MILLION_INPUT_TOKENS}; output / 1m × {x.DEMO_COST_PER_MILLION_OUTPUT_TOKENS}','Status':'Assumed USD rates, not actual expenditure'},
                    {'Measure':'Review backlog / final failure status','Calculation':'Not calculable from Main exports','Status':'Unavailable, not replaced with zero'}
                ]),height=440,width='stretch',hide_index=True)
    else:
        st.caption('Entirely synthetic case. Full source text is retained; scroll within this evidence area.')
        with st.container(height=560,border=True):
            st.markdown('#### Parent Question');st.write(payload.get('Parent Question',payload.get('user_query','Not provided')))
            st.markdown('#### AI Response');st.write(payload.get('AI Response',payload.get('ai_response','Not provided by this source')))
            st.markdown('#### Case metadata and independent review fields')
            for key,value in payload.items():
                if key not in ('Parent Question','AI Response','parentQuestion','aiResponse','user_query','ai_response'):
                    st.write(f'**{key}:** {value}')

def render_application(legacy):
    st.set_page_config(page_title='Parent Portal & iSprout AI Analytics',page_icon='🌱',layout='wide',initial_sidebar_state='expanded')
    st.html((APP/'src/business_report.css').read_text())
    embedded=st.query_params.get('report_embed')=='1'
    requested=int(st.query_params.get('page',5 if st.query_params.get('section')=='beta' else 0))
    requested={5:7,6:4}.get(requested,requested)
    if 'report_page' not in st.session_state or embedded:st.session_state.report_page=max(0,min(7,requested))
    st.session_state.report_page={5:7,6:4}.get(st.session_state.report_page,st.session_state.report_page)
    page=st.session_state.report_page
    if not embedded:
        with st.sidebar:
            st.markdown('### PARENT PORTAL\n& iSPROUT AI')
            for group,indices in [('MAIN DASHBOARD',[0,1,2,3,7,4])]:
                st.caption(group)
                for i in indices:st.button(PAGES[i],key=f'report_nav_{i}',width='stretch',type='primary' if i==page else 'secondary',on_click=goto,args=(i,))
            st.caption('Synthetic design prototype\nNo production data')
        if 'report_browser_key' not in st.session_state:st.session_state.report_browser_key=uuid.uuid4().hex
        token=st.session_state.report_browser_key
        # Fit the entire native app iframe, not individual Plotly containers.
        # Its internal viewport stays 1440×810, so ResizeObserver never sees
        # transformed chart sizes. JS here controls presentation geometry only.
        wrapper=f'''<!doctype html><html><head><style>
        html,body{{margin:0;width:100%;height:100%;background:#f5f7f9}}
        iframe{{position:absolute;left:0;top:0;width:1440px;height:810px;border:0;transform-origin:top left}}
        </style></head><body><iframe title="Native Power BI report canvas"></iframe><script>
        // srcdoc inherits the hosting mount path even when Cloud suppresses referrers.
        const u=new URL(document.baseURI);u.searchParams.set('report_embed','1');
        u.searchParams.set('page','{page}');u.searchParams.set('preview_session','{token}');
        const frame=document.querySelector('iframe');frame.src=u.href;
        function fit(){{frame.style.transform=`scale(${{Math.min(innerWidth/1440,innerHeight/810)}})`}}
        new ResizeObserver(fit).observe(document.documentElement);fit();
        </script></body></html>'''
        with st.container(key='report_host'):st.iframe(wrapper,height='content')
        return
    st.html('<style>[data-testid="stSidebar"],header[data-testid="stHeader"],.stAppToolbar{display:none!important}.block-container{padding:0!important;width:1440px!important;max-width:1440px!important} [data-testid="stMain"]{width:1440px!important}</style>')
    sync_key=st.query_params.get('preview_session','direct-local-preview')
    store=shared_slicers().setdefault(sync_key,{})
    if 'slicer_defaults' not in st.session_state:st.session_state.slicer_defaults=store.copy()
    with st.container(key='report_canvas'):
        if st.session_state.get('report_detail'):
            saved=st.session_state.get('saved_controls',{}).copy()
            saved.update({key:st.session_state[key] for key in st.session_state if key.startswith(('m_','b_','ins_'))})
            st.session_state.saved_controls=saved
            detail_page(st.session_state.report_detail);return
        with st.container(key='report_heading'):
            a,b=st.columns([4,1]);a.subheader(PAGES[page]);b.markdown('**MOCK DATA — FOR DESIGN REVIEW**')
            st.caption(PURPOSES[page])
        tables=legacy.load_dashboard_tables(legacy.dashboard_data_root())
        if page<4:
            bounds=legacy._available_date_bounds(tables)
            st.session_state.report_date_bounds=bounds
            a,b,c,d=st.columns([3,2,2,2],vertical_alignment='bottom')
            defaults=st.session_state.get('saved_controls',st.session_state.slicer_defaults)
            with a:dates=st.date_input('Reporting dates (source UTC)',value=defaults.get('m_dates',bounds),min_value=bounds[0],max_value=bounds[1],key='m_dates',help='Existing source calendar uses UTC dates. The portal weekday/hour Matrix displays Singapore Time coordinates.')
            dates=tuple(dates) if dates and len(dates)==2 else bounds
            with b:grain=st.selectbox('Time granularity',['Day','Week','Month'],index=['Day','Week','Month'].index(defaults.get('m_grain','Week')),key='m_grain')
            if page==0:
                with c:selector('Content pillar','content_pillar',tables['cleaned_ga_events'],'m_pillar')
            elif page==2:
                with c:selector('Topic','primary_topic',tables['cleaned_conversations'],'m_topic')
            else:c.caption('Date applies to compatible sources.')
            with d:st.button('Clear filters',on_click=clear,width='stretch')
            with st.container(key=f'report_page_{page}'):
                if page==0:portal(tables,dates,grain)
                elif page==1:usage(tables,dates,grain,legacy)
                elif page==2:needs(tables,dates,grain)
                elif page==3:feedback(tables,dates)
                else:operations(tables,dates,grain)
        elif page in (4,7):
            import sys
            from src import review_dashboard as review
            if page==7:review.answerability(sys.modules[__name__])
            else:review.operations(sys.modules[__name__],tables,legacy)
        else:
            beta_page(page)
        with st.container(key='report_footer'):
            a,b,c,d=st.columns([5,2,2,2] if page==0 else [5,2,2,.01])
            a.caption('Single-click charts/cells to filter. Full matrices and definitions: Metric Dictionary. Synthetic samples only.')
            if page in (4,7):
                import sys
                from src.review_dashboard import open_view
                b.button('Targets & definitions',width='stretch',on_click=open_view,args=(sys.modules[__name__],'definitions'))
                if page==7:
                    from src.review_model import data as review_data
                    from src.answerability_model import select_data
                    units,evals=review_data()
                    if len(st.session_state.get('rv_dates',()))==2:
                        signals,_=select_data(units,evals,st.session_state.rv_dates,st.session_state.get('rv_version','mock-v1'),st.session_state.get('rv_phase','All'),st.session_state.get('rv_agent','All'))
                        c.button('Safety & gap signals',width='stretch',on_click=open_view,args=(sys.modules[__name__],'signals',signals))
            else:
                b.button('Metric Dictionary',width='stretch',on_click=open_detail,args=('dictionary',None))
                from src.review_dashboard import open_view
                import sys
                c.button('GA assessment',width='stretch',on_click=open_view,args=(sys.modules[__name__],'ga'))
            if page==0:d.button('Portal event evidence',width='stretch',on_click=lambda:open_detail('events',st.session_state.portal_evidence))
    for key in ('m_dates','m_grain','b_age','b_round'):
        if key in st.session_state:store[key]=st.session_state[key]
