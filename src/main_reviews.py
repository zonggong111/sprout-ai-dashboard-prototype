"""Main dashboard review views. Only fictional records from the public demo."""
from hashlib import sha256
from textwrap import wrap
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from src.master_catalog import REVIEW_HELP
from src.presentation_help import title

TEAL, ORANGE = '#167C80', '#B3612C'
MISSED, REVERSED = 'Judge Pass / Human Fail', 'Judge Fail / Human Pass'
BOTH, PASSED = 'Both Flagged', 'Both Passed'
EMPTY = 'No linked category'
KEY = ['unit_id','criterion']
SCORES = ['Pass','Fail']
ALL_FINDINGS, OVERLAP, JUDGE_ONLY, HUMAN_ONLY = FINDING_SOURCES = (
    'All Findings', 'Both Judge and Human', 'Judge Findings Only', 'Human Findings Only'
)


def source_groups(frame):
    # Independent source evidence on one question. No overall rating required.
    judge=frame.grounding.eq('Fail')
    human=frame.source_issue.fillna('').str.strip().ne('')
    group=pd.Series('',index=frame.index,dtype='str')
    group.loc[judge & human]=OVERLAP
    group.loc[judge & ~human]=JUDGE_ONLY
    group.loc[~judge & human]=HUMAN_ONLY
    return group


def source_rate(failures,checks):
    return f'{failures/checks:.2%}' if checks else '—'



def pct(n,d):
    return f'{n/d:.1%}' if d else 'N/A'


def token(*parts):
    return sha256(repr(parts).encode()).hexdigest()[:14]


def heading(name, detail=None):
    title(name, key='main_'+name, description=detail or REVIEW_HELP[name])


def note(message):
    from html import escape
    st.html('<div style="font-size:12px;line-height:16px;color:#52687a">'+escape(str(message))+'</div>')


def cards(items):
    for col,(name,value,note) in zip(st.columns(4),items):
        col.metric(name,value,help=REVIEW_HELP[name])
        col.caption(note)


def grid(frame, key, height, definitions, tint=(), select='single-cell', widths=None, row_height=25):
    widths = widths or {}
    config = {c:st.column_config.Column(help=definitions.get(c,c),width=widths.get(c)) for c in frame}
    data=frame
    if tint and len(frame):
        data=frame.style
        for col in tint:
            peak=max(1,frame[col].max())
            data=data.map(lambda n,p=peak:f'background-color: rgb({238-int(90*n/p)}, {247-int(48*n/p)}, {247-int(45*n/p)})' if n else '',subset=[col])
    event=st.dataframe(data,hide_index=True,width='stretch',height=height,row_height=row_height,
                       column_config=config,key=key,on_select='rerun' if select else 'ignore',
                       selection_mode=select or 'single-row')
    if select and event.selection.cells:
        i,c=event.selection.cells[0]
        if i<len(frame):return frame.iloc[i,0],c
    return None,None


def bars(series, key, height, label_width=28, rates=False):
    # Each point carries actual identifiers, independent of its display label or sort order.
    fig=go.Figure()
    peak=0
    for name,colour,items in series:
        if not items:continue
        labels,values,texts,ids=zip(*items)
        peak=max(peak,max(values))
        fig.add_bar(name=name,orientation='h',marker_color=colour,
                    y=['<br>'.join(wrap(str(t),label_width)) for t in labels],x=values,
                    text=texts,textposition='outside',cliponaxis=False,customdata=ids,
                    textfont=dict(color='#18364F',size=11),
                    hovertemplate='%{y}<br>'+name+' · %{text}<extra></extra>')
    if not fig.data:
        with st.container(height=height,border=False):note('No recorded findings for this selection.')
        return None
    fig.update_layout(height=height,barmode='group',bargap=.26,bargroupgap=.1,
        margin=dict(t=0,l=2,b=2,r=4),plot_bgcolor='white',paper_bgcolor='white',
        font=dict(family='Arial',size=12,color='#18364F'),showlegend=len(series)>1,
        legend=dict(orientation='h',y=1.01,yanchor='bottom',font_size=11),
        xaxis=dict(visible=False,range=[0,max(peak,.01)*(1.4 if rates else 1.21)],fixedrange=True),
        yaxis=dict(autorange='reversed',automargin=True,fixedrange=True,tickfont_size=11))
    event=st.plotly_chart(fig,key=key,width='stretch',theme=None,config={'displayModeBar':False},
                          on_select='rerun',selection_mode='points')
    return event.selection.points[0]['customdata'] if event.selection.points else None


def pairs(events):
    valid=events.loc[events.result.isin(SCORES)]
    judge=valid.loc[valid.source.eq('LLM Judge'),KEY+['result','reason']]
    lead=valid.loc[valid.source.eq('Lead'),KEY+['result','reason','comment']]
    paired=judge.merge(lead,on=KEY,suffixes=('_judge','_final'),validate='one_to_one')
    names={('Pass','Pass'):PASSED,('Fail','Fail'):BOTH,('Pass','Fail'):MISSED,('Fail','Pass'):REVERSED}
    paired['Outcome']=[names[a,b] for a,b in zip(paired.result_judge,paired.result_final)]
    def reasons(record):
        return sorted({item.strip() for side in ('judge','final') if record['result_'+side]=='Fail'
                       for item in str(record['reason_'+side] or '').split(';') if item.strip()}) or [EMPTY]
    paired['categories']=[reasons(r) for r in paired.to_dict('records')]
    return valid,judge,lead,paired


def human(u,e,key):
    valid,judge,lead,p=pairs(e)
    n=len(p)
    reviewed=valid.loc[valid.source.isin(['Human','Lead']),'unit_id'].nunique()
    questions=p.unit_id.nunique()
    totals=p.Outcome.value_counts()
    items=[('Human Review Rate',pct(reviewed,len(u)),f'{reviewed} / {len(u)} questions · any human mark'),
           ('Paired Assessments',n,f'{questions} questions · {pct(n,len(judge))} of valid Judge scores')]
    for outcome in (MISSED,REVERSED):
        f=p.loc[p.Outcome.eq(outcome)]
        items.append((outcome,len(f),f'{f.unit_id.nunique()} questions · {pct(len(f),n)} of pairs'))
    cards(items)
    left,right=st.columns([.49,.51])
    with left,st.container(key='visual_review_disagree'):
        heading('Where Did the Judge and Reviewers Disagree?')
        groups=[(c,p.loc[p.criterion.eq(c)]) for c in ['Accuracy','Quality','Safety'] if c in set(p.criterion)]
        series=[]
        for outcome,col in [(MISSED,ORANGE),(REVERSED,TEAL)]:
            points=[]
            for c,g in groups:
                count=int(g.Outcome.eq(outcome).sum())
                points.append((f'{c} · n={len(g)}',count/len(g),f'{count} ({pct(count,len(g))})',[c,outcome]))
            series.append((outcome,col,points))
        point=bars(series,'disagree'+key,115,rates=True)
        note(f'Both Passed · {totals.get(PASSED,0)}     |     Both Flagged · {totals.get(BOTH,0)}     |     Selected reviews only')
        heading('Review Coverage')
        flagged=set(judge.loc[judge.result.eq('Fail'),'unit_id'])
        matched=set(map(tuple,lead[KEY].values))
        partial={q for q,c in judge.loc[judge.result.eq('Fail'),KEY].values if (q,c) not in matched}
        agreement=int(p.Outcome.isin([PASSED,BOTH]).sum())
        coverage=[('Final human review',lead.unit_id.nunique(),len(u)),('Paired questions',questions,len(u)),
                  ('Judge flags fully reviewed',len(flagged-partial),len(flagged)),
                  ('Agreement · assessments',agreement,n),('Disagreement · assessments',n-agreement,n)]
        grid(pd.DataFrame([(name,a,b,pct(a,b)) for name,a,b in coverage],
             columns=['Review stage','Count','Eligible','Share']),'coverage'+key,132,
             {'Review stage':REVIEW_HELP['Review Coverage'],'Count':'Distinct questions unless labelled assessments.',
              'Eligible':'Denominator for this row.','Share':'Count / eligible.'},select=None,row_height=20,widths={'Review stage':270})
    with right,st.container(key='visual_review_categories'):
        heading('Recorded Issue Categories by Assessment Outcome')
        linked=p.loc[~p.Outcome.eq(PASSED)].explode('categories').drop_duplicates(KEY+['categories'])
        linked=linked.rename(columns={'categories':'Recorded category'})
        matrix=linked.groupby(['Recorded category','Outcome']).size().unstack(fill_value=0).reindex(columns=[BOTH,MISSED,REVERSED],fill_value=0)
        matrix=matrix.reindex(sorted(matrix.index,key=lambda cat:(cat==EMPTY,-matrix.loc[cat].sum(),cat)))
        matrix.loc['Distinct assessments']=[totals.get(x,0) for x in matrix.columns]
        disagreement=p.loc[p.Outcome.isin([MISSED,REVERSED])]
        with_code=int(disagreement.categories.map(lambda x:x!=[EMPTY]).sum())
        note(f'{with_code} / {len(disagreement)} disagreements have linked reasons. Multiple reasons can apply to one assessment.')
        matrix=matrix.reset_index()
        abbreviations={
            'Generic or insufficiently personalised advice':'Insufficient personalisation',
            'Missing, incorrect or unsupported sources':'Source or citation problem',
            'Incomplete, irrelevant or deflecting response':'Incomplete or irrelevant answer',
            'Conversation context not understood':'Conversation context',
            'Repeated advice with little value':'Repeated advice',
            'LP numbers or targets contradicted':'Lifestyle Prescription conflict'}
        matrix['Recorded category']=matrix['Recorded category'].replace(abbreviations)
        chosen,col=grid(matrix,'reasons'+key,258,{'Recorded category':REVIEW_HELP['Recorded Issue Categories by Assessment Outcome'],
                MISSED:REVIEW_HELP[MISSED],REVERSED:REVIEW_HELP[REVERSED],BOTH:'Judge and final human both failed this measure.'},
                [BOTH,MISSED,REVERSED],widths={'Recorded category':235,BOTH:106,MISSED:163,REVERSED:163},row_height=24)
        note('Select a cell to inspect evidence. A linked issue may not explain a disagreement.')
    focus=[]
    if point:
        p=p.loc[p.criterion.eq(point[0]) & p.Outcome.eq(point[1])]
        focus.extend(point)
    if chosen:
        chosen={v:k for k,v in abbreviations.items()}.get(chosen,chosen)
        if chosen!='Distinct assessments':
            p=p.loc[p.categories.map(lambda x:chosen in x)]
            focus.append(chosen)
        p=p.loc[~p.Outcome.eq(PASSED)]
        if col!='Recorded category':
            p=p.loc[p.Outcome.eq(col)]
            focus.append(col)
    data=p.merge(u,on='unit_id',validate='many_to_one')
    data['Linked issue']=['; '.join(x) if y!=PASSED else '—' for x,y in zip(data.categories,data.Outcome)]
    evidence(data,e,key,focus,True)


def topic_table(u,gap,key):
    rows=[]
    for topic,g in u.groupby('topic'):
        row={'Topic':topic,'Questions':len(g)}
        if gap:
            checked=int(g.grounding.isin(SCORES).sum())
            failed=int(g.grounding.eq('Fail').sum())
            row.update({'Cited Answers Checked':checked,'Source Support Failures':failed,
                        'Source Support Failure Rate':source_rate(failed,checked),
                        'Human':int(g.source_issue.ne('').sum()),'Investigate':int(g.investigate.sum())})
        else:
            recorded=int(g.handling.isin(['Allow','Conditional']).sum())
            count=int(g.handling.eq('Conditional').sum())
            row.update({'Allow':recorded-count,'Conditional':count,'Rate':pct(count,recorded)+(' *' if 0<recorded<20 else '')})
        rows.append(row)
    frame=pd.DataFrame(rows).sort_values('Questions',ascending=False)
    heading('Knowledge and Source Issues by Topic' if gap else 'Question Handling by Topic')
    note('Select a topic to filter both charts and cases. Read rates with few checks cautiously.' if gap else
               'Rate = Conditional / (Allow + Conditional). * Fewer than 20 decisions.')
    selected,_=grid(frame,'topic'+key,236,{'Topic':'Select a topic to narrow the cases below. Unclassified stays in totals.',
        'Questions':REVIEW_HELP['Total Questions'],'Allow':'Recorded unrestricted response.',
        'Conditional':REVIEW_HELP['Conditional Responses'],'Rate':'Conditional / all recorded decisions.',
        **{c:REVIEW_HELP[c] for c in ('Cited Answers Checked','Source Support Failures','Source Support Failure Rate')},
        'Human':REVIEW_HELP['Final Human Source Findings'],
        'Investigate':REVIEW_HELP['Questions to Investigate']},['Human','Investigate'] if gap else ['Conditional'],
        widths=({'Topic':198,'Questions':82,'Cited Answers Checked':153,'Source Support Failures':165,
                 'Source Support Failure Rate':185,'Human':62,'Investigate':86} if gap else
                {'Topic':214,'Questions':85,'Conditional':100}))
    unknown=u.topic.eq('Unclassified')
    if gap:
        note(f'Topics assigned · {pct(len(u)-unknown.sum(),len(u))}  |  Unclassified · {unknown.sum()} / {len(u)} questions, {(unknown & u.investigate).sum()} / {u.investigate.sum()} to investigate')
    else:
        note(f'{u.handling.eq("Unrecorded").sum()} unrecorded decisions excluded from rates. Rule filters keep topic totals fixed.')
    return selected


def findings(data,fields,key,height,label_width=32):
    counts=[]
    for name,colour,col in fields:
        result=data.loc[data[col].ne(''),['unit_id',col]].assign(label=lambda x:x[col].str.split('; ')).explode('label')
        counts.append((name,colour,col,result.groupby('label').unit_id.nunique()))
    labels=sorted(set().union(*(set(f.index) for *_,f in counts)),key=lambda t:(-sum(f.get(t,0) for *_,f in counts),t))
    return bars([(name,colour,[(t,int(f.get(t,0)),str(int(f.get(t,0))) if f.get(t,0) else '',[col,t])
                for t in labels]) for name,colour,col,f in counts],key,height,label_width)


def signals(u,e,key,gap):
    u=u.copy()
    focus=[]
    if gap:
        valid=u.grounding.isin(SCORES)
        failed=u.grounding.eq('Fail')
        u['Finding Source']=source_groups(u)
        u['investigate']=u['Finding Source'].ne('')
        overlap=int(u['Finding Source'].eq(OVERLAP).sum())
        cards([('Cited Answer Checks',int(valid.sum()),'Pass or Fail on answers with reference links'),
               ('Source Support Failures',int(failed.sum()),f'Source Support Failure Rate · {source_rate(failed.sum(),valid.sum())}'),
               ('Final Human Source Findings',int(u.source_issue.ne('').sum()),'Distinct questions · selected reviews'),
               ('Questions to Investigate',int(u.investigate.sum()),f'{overlap} in both groups · counted once')])
        left,right=st.columns([.695,.305])
        with left,st.container(key='visual_review_sources'):
            topic=topic_table(u,True,key)
        if topic:
            focus.append(topic)
            u=u.loc[u.topic.eq(topic)]
        u=u.loc[u.investigate].copy()
        u['Issue / source']=[' / '.join(label for label in (
            'Judge: '+j if j else '', 'Human: '+h if h else '') if label)
            for j,h in zip(u.support_issue,u.source_issue)]
        # Both charts always describe the topic population before evidence filters.
        chart_key=key+token(topic)
        with right,st.container(key='visual_review_gaps'):
            heading('LLM Judge Findings on Cited Answers')
            note('Failed checks only · one reason per question')
            judge_pick=findings(u,[('LLM Judge',TEAL,'support_issue')],'support'+chart_key,80,39)
            heading('Source and Content Issues from Final Human Review')
            note('Selected reviews · candidate labels may overlap')
            human_pick=findings(u,[('Final human findings',ORANGE,'source_issue')],'source'+chart_key,125)
        for selection in (judge_pick,human_pick):
            if selection:
                field,label=selection
                u=u.loc[u[field].str.split('; ').map(lambda parts:label in parts).astype(bool)]
                focus.append(label)
        evidence(u,e,key,focus,False,True)
        return
    else:
        conditional=u.handling.eq('Conditional')
        known=u.handling.isin(['Allow','Conditional'])
        auto=u.judge_issue.ne('')
        final=u.human_issue.ne('')
        cards([('Total Questions',len(u),'All questions in the selected period'),
               ('Conditional Responses',int(conditional.sum()),f'{pct(conditional.sum(),known.sum())} of {known.sum()} recorded decisions'),
               ('Judge-identified Guardrail Issues',int(auto.sum()),'Distinct questions · automated review'),
               ('Final Human Guardrail Findings',int(final.sum()),'Distinct questions · selected reviews')])
        left,middle,right=st.columns([.405,.265,.33])
        with left,st.container(key='visual_review_handling'):
            topic=topic_table(u,False,key)
        rule=st.session_state.get('rv_rule','All')
        with middle,st.container(key='visual_review_rules'):
            heading('Recorded Guardrail Rules')
            note('Questions can trigger more than one rule.')
            counts=u.explode('rules').groupby('rules').unit_id.nunique().sort_values(ascending=False)
            choice=bars([('Questions',TEAL,[(t,n,str(n),t) for t,n in counts.items()])],'rule'+key,254,32)
            if choice and choice!=rule:
                st.session_state.pending_rule=choice
                st.rerun()
        if rule!='All':
            u=u.loc[u.rules.map(lambda r:rule in r)].copy()
            focus.append(rule)
        with right,st.container(key='visual_review_issues'):
            heading('Guardrail Issues by Review Source')
            note('Separate findings · only selected questions had human review.')
            point=findings(u,[('LLM Judge',TEAL,'judge_issue'),('Final human',ORANGE,'human_issue')],'issues'+key+token(rule),254)
        u['Rule']=u.rules.map(', '.join)
        u['Issue / source']=[' · '.join(x for x in ('Judge: '+a if a else '', 'Final: '+b if b else '') if x)
                              for a,b in zip(u.judge_issue,u.human_issue)]
        highlight=(conditional|auto|final).loc[u.index] | u.rules.map(bool)
    if topic:
        focus.append(topic)
        u=u.loc[u.topic.eq(topic)]
    if point:
        field,label=point
        u=u.loc[u[field].map(lambda x:label in x.split('; '))]
        focus.extend([{'judge_issue':'Judge','human_issue':'Final review','source_issue':'Source'}[field],label])
    if not focus:u=u.loc[highlight]
    evidence(u,e,key,focus,False,gap)


@st.dialog('Case evidence',width='large')
def detail(record,events):
    note(record.unit_id+' · '+record.topic+' · '+record.agent+' · Illustrative example only')
    heading('Question and response','One question and its response. No live conversation or reviewer data is included.')
    st.write(record.question)
    st.write(record.ai_response)
    heading('Handling and sources','A restriction may be correct. Grounding checks answer support. A failed check does not establish a content gap.')
    st.write('Handling: '+record.handling+'  ·  Rules: '+(', '.join(record.rules) or 'None recorded')+'  ·  Grounding: '+record.grounding)
    if 'Finding Source' not in record:
        for col,name in [('judge_issue','Judge finding'),('human_issue','Final human finding'),('source_issue','Source concern')]:
            if record[col]:st.write(name+' · '+record[col])
    if 'Finding Source' in record:
        heading('Source findings for this question',REVIEW_HELP['Finding Source'])
        st.write(record['Finding Source'])
        st.write('Reference · '+(record.citation or 'None recorded'))
        st.write('Judge source support · '+(record.support_issue or record.grounding))
        st.write('Final human source finding · '+(record.source_issue or 'None recorded'))
    heading('Assessment evidence','LLM Judge is the automated check. Human is an initial mark. Lead is the final assessment. A blank reason is not evidence of agreement.')
    display=events.loc[events.unit_id.eq(record.unit_id),['criterion','source','result','reason','comment']].copy()
    display.columns=['Measure','Reviewer','Result','Recorded category','Review comment']
    st.dataframe(display.fillna('—'),hide_index=True,width='stretch',row_height=42,
                 column_config={col:st.column_config.TextColumn(width='medium') for col in display.columns[-2:]})
    for event in display.itertuples(index=False,name=None):
        if pd.notna(event[-1]) and event[-1]:st.write(f'{event[0]} · {event[1]} — {event[-1]}')


def reset_focus():
    st.session_state.review_focus=st.session_state.get('review_focus',0)+1


def evidence(data,e,key,focus,hr,gap=False):
    with st.container(key='visual_review_evidence'):
        if gap:
            a,selector,b,c,d=st.columns([4.0,2.15,1.4,1,1.15],vertical_alignment='center')
            with selector:
                heading('Finding Source')
                source=st.selectbox('Finding Source',FINDING_SOURCES,label_visibility='collapsed',
                                    key='kg_finding_source_'+str(st.session_state.get('report_epoch',0))+
                                        '_'+str(st.session_state.get('review_focus',0)))
            if source!=ALL_FINDINGS:
                data=data.loc[data['Finding Source'].eq(source)]
        else:
            a,b,c,d=st.columns([5.4,1.45,1,1.15],vertical_alignment='center')
        with b:
            query=st.text_input('Find case ID',placeholder='Find case ID',label_visibility='collapsed',
                                key='find'+key,help='Search within the cases currently shown. Reset clears chart and table selections.').strip()
        if query:data=data.loc[data.unit_id.str.contains(query,case=False,regex=False)]
        count=f'{len(data)} assessments · {data.unit_id.nunique()} questions' if hr else f'{len(data)} questions'
        with a:
            heading(('Review Evidence' if hr else 'Questions and Responses')+' · '+count,
                    'Select a row and choose View case for the complete example and assessment evidence. Reset focus clears chart and matrix selections. '+
                    ('One row per paired question and measure.' if hr else 'One row per question. The default list contains questions to investigate.' if gap else 'The default list includes restrictions, rule triggers and review findings. Select a topic for all its questions.'))
            if gap:
                note('No matching cases. Reset focus or change the page filters.' if data.empty else
                     (' › '.join(focus) if focus else 'Filter by source, then select a row and choose View case.'))
            else:
                note(' › '.join(dict.fromkeys(focus)) if focus else 'Select a chart or matrix to focus this list. Select a row to read the full example.')
        d.button('Reset focus',on_click=reset_focus,width='stretch',help='Keep page filters and clear all case, chart and matrix selections.')
        columns=['unit_id']+(['criterion','Outcome'] if hr else ['topic','grounding' if gap else 'Rule'])+['question','ai_response']
        columns+=['Linked issue','comment'] if hr else ['Issue / source']+([] if gap else ['handling'])
        if gap:columns.insert(2,'Finding Source')
        show=data[columns].rename(columns={'unit_id':'Case ID','criterion':'Measure','comment':'Final comment','topic':'Topic',
            'grounding':'Source check','question':'Question','ai_response':'AI response','handling':'Handling'})
        for col in ['Question','AI response']:
            show[col]=show[col].str.split(' · ',n=1).str[-1]
        tips={'Case ID':'Unique question and response identifier.','Outcome':REVIEW_HELP['Paired Assessments'],
              'Measure':REVIEW_HELP['Where Did the Judge and Reviewers Disagree?'],'Linked issue':REVIEW_HELP['Recorded Issue Categories by Assessment Outcome'],
              'Source check':REVIEW_HELP['Cited Answer Checks'],'Finding Source':REVIEW_HELP['Finding Source'],'Handling':REVIEW_HELP['Conditional Responses'],
              'Rule':REVIEW_HELP['Recorded Guardrail Rules'],'Issue / source':'Independent recorded concerns. Missing reviews are unknown.'}
        sizes={'Case ID':145,'Question':245,'AI response':255,'Measure':90,'Outcome':172,'Grounding':105,'Handling':104}
        if gap:
            sizes.update({'Topic':174,'Finding Source':171,'Source check':106,'Question':202,'AI response':142})
        ev=st.dataframe(show,hide_index=True,height=108,row_height=23,width='stretch',on_select='rerun',
            selection_mode='single-row',key='evidence'+key+token(focus,query,source if gap else None),
            column_config={col:st.column_config.Column(width=sizes.get(col),help=tips.get(col,col)) for col in show})
        row=ev.selection.rows[0] if ev.selection.rows else len(data)
        if c.button('View case',width='stretch',disabled=row>=len(data),help='Read the full question, response, ratings and comments.'):
            detail(data.iloc[row],e)


def render(view,u,e):
    u=u.loc[u.eligible].copy()
    if u.empty:
        st.info('No questions in this selection. Adjust the reporting dates or clear filters.')
        return
    # Streamlit discards widgets from the previous tab after the first render.
    # Only include active controls so the very first selection stays attached.
    key=token(view,tuple(u.unit_id),
              st.session_state.get('rv_dimension') if view=='Human Review' else None,
              st.session_state.get('rv_rule') if view=='Guardrail Analysis' else None,
              st.session_state.get('report_epoch'),st.session_state.get('review_focus'))
    if view=='Human Review':human(u,e,key)
    else:signals(u,e,key,view=='Knowledge Gap Analysis')
