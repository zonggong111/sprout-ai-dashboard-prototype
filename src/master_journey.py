"""Ordered, source-compatible journey design; user-message events are a delivery proxy."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from src import portal_model as p

FUNNEL_DESIGN_TARGET=.8

def funnel_target_assessment(opened,questions,target=FUNNEL_DESIGN_TARGET):
 if opened is None or questions is None or opened<=0:
  return {'rate':None,'status':'Data Unavailable','difference':None,'color':'#667085'}
 rate=questions/opened;difference=(rate-target)*100
 return {'rate':rate,'status':'Target Achieved' if rate>=target else 'Below Target',
         'difference':difference,'color':'#147D64' if rate>=target else '#B42328'}

def render(ui,tables,dates,grain,legacy):
 events,q,daily=ui.filtered(tables,dates);events=p.prepare(events);funnel,sessions=p.ordered_journey(events)
 if sessions is None:st.info('Journey requires dated user/session-linked entry and question events.');return
 route=st.session_state.get('m_route','All');scope=sessions if route=='All' else sessions.loc[sessions['Entry route'].eq(route)]
 if route=='All':route_events=events
 else:
  keys=scope[['User','Session']].rename(columns={'User':'user_id_anonymised','Session':'session_id'})
  route_events=events.merge(keys,on=['user_id_anonymised','session_id'],how='inner',validate='many_to_one')
 messages=p.question_events(route_events);entries=len(scope);sent=int(scope['Send after entry'].sum())
 active_users=set(events.loc[events.active_user_design.fillna(False),'user_id_anonymised'].dropna())
 active_openers=len(active_users.intersection(set(scope.User)))
 active_askers=len(active_users.intersection(set(scope.loc[scope['Send after entry'],'User'])))
 opening=f'{active_openers}/{len(active_users)} ({active_openers/len(active_users):.1%})' if active_users else 'N/A'
 initiation=f'{active_askers}/{len(active_users)} ({active_askers/len(active_users):.1%})' if active_users else 'N/A'
 conv=q.conversation_id.nunique() if 'conversation_id' in q else q.session_id.nunique()
 ui.metrics([('Chat Opening Sessions',entries,'Sessions with a recorded AI opening; this is not a conversation initiation rate.'),('Sessions with a Question',sent,'Opening sessions with a later Quick Reply or Free Text question event; one session counts once.'),('Session Open-to-Question Rate',ui.fraction(sent,entries),'Sessions with a later question event / chat opening sessions. The proposed 80% target does not apply to this rate.'),('Total Questions Asked',len(messages),'Deduplicated recorded Quick Reply and Free Text user-message events. Separate from backend topic-analysis rows.'),('Questions per Conversation',ui.number(len(q)/conv,2) if conv else 'N/A','Dated backend question rows / distinct backend conversation IDs in the same period. AI reopenings do not define backend conversations.'),('Chat Initiation Rate · proposed',ui.fraction(active_askers,len(active_users)),'Distinct proposed Active PP Users who asked a valid question after opening AI / all distinct proposed Active PP Users in the period. User linkage and active qualification await validation.')])
 a,b,c=st.columns([3.5,4.25,4.25])
 with a:
  fig=go.Figure(go.Funnel(y=funnel.Stage,x=funnel.Users,textinfo='value+percent initial',marker_color=ui.COLOURS))
  fig.update_yaxes(tickmode='array',tickvals=funnel.Stage,ticktext=['Portal Visitors','Users Who Opened<br>iSprout AI','Users Who Asked at<br>Least One Question'])
  opened=int(funnel.Users.iloc[1]);sent_users=int(funnel.Users.iloc[2]);assessment=funnel_target_assessment(opened,sent_users)
  rate='N/A' if assessment['rate'] is None else f"{assessment['rate']:.1%}"
  difference='N/A' if assessment['difference'] is None else f"{assessment['difference']:+.1f} pp"
  status=('✓ Target achieved' if assessment['status']=='Target Achieved' else
          'Below target' if assessment['status']=='Below Target' else 'Data unavailable')
  users=f'{sent_users} of {opened} users' if assessment['rate'] is not None else 'User count unavailable'
  fig.add_shape(type='line',xref='paper',yref='paper',x0=.98,x1=1.055,y0=.335,y1=.335,line=dict(color='#98A2B3',width=1.2))
  details=[('Users who ask<br>a question after<br>opening AI',.57,10,'#344054'),
           (f'<b>{rate}</b>',.405,16,'#253746'),
           (f'<b>Target: {FUNNEL_DESIGN_TARGET:.0%}</b>',.31,12,'#D97706'),
           (f'{status}<br>({difference})',.18,10,assessment['color']),
           (users,.055,9,'#667085')]
  for label,y,size,color in details:
   fig.add_annotation(x=1.075,y=y,xref='paper',yref='paper',xanchor='left',yanchor='middle',
                      text=label,showarrow=False,align='left',font=dict(size=size,color=color))
  ui.chart('User Journey to iSprout AI',fig,height=220,key='funnel',plot_margin=dict(l=8,r=112,t=8,b=12))
 with b:
  routes=sessions.groupby('Entry route').agg(Entries=('Session','size'),Sends=('Send after entry','sum')).reset_index()
  fig=go.Figure()
  for field,label,color in [('Entries','Chat Opening Sessions',ui.COLOURS[1]),('Sends','Sessions with at Least One Question',ui.COLOURS[0])]:fig.add_bar(y=routes['Entry route'].map(legacy._human_label),x=routes[field],orientation='h',name=label,customdata=routes[['Entry route']],marker_color=color)
  fig.update_layout(barmode='group');ui.chart('Chat Engagement by Entry Point',fig,height=220,key='routes',target='m_route',axis='customdata')
 with c:
  freq={'Day':'D','Week':'W-SUN','Month':'M'}[grain];work=route_events.copy();work['period']=pd.to_datetime(work.event_timestamp,utc=True).dt.tz_localize(None).dt.to_period(freq).dt.start_time
  question_ids=set(messages.index)
  rows=[]
  for date,g in work.groupby('period'):
   entries=g.loc[g.chat_entry_event_flag.astype(str).str.lower().eq('true'),['user_id_anonymised','session_id']].drop_duplicates().shape[0]
   asked=int(g.index.isin(question_ids).sum()) if route=='All' else len(p.question_events(g))
   rows.append({'period':date,'Chat Opening Sessions':entries,'Questions Asked':asked})
  periods=pd.period_range(dates[0],dates[1],freq=freq).start_time
  data=pd.DataFrame(rows,columns=['period','Chat Opening Sessions','Questions Asked']).set_index('period').reindex(periods).rename_axis('period').reset_index()
  fig=go.Figure()
  for name,color in [('Chat Opening Sessions',ui.COLOURS[0]),('Questions Asked','#E58A18')]:
   fig.add_scatter(x=data.period,y=data[name],mode='lines+markers',name=name,line=dict(color=color,width=2),connectgaps=False,hovertemplate='%{x|%d %b %Y}<br>'+name+': %{y:.0f}<extra></extra>')
  ui.chart('iSprout AI Activity Over Time',fig,height=220,key='activity',help_id='UJ-V03',y_unit='Count')
 a,b=st.columns([5,7])
 with a:
  inputs=ui.x.question_input_types(route_events)
  ui.chart('How Users Engage',px.bar(inputs,x='input_type',y='message_count',text='message_count',color_discrete_sequence=ui.COLOURS,labels={'message_count':'Question events','input_type':'Input method'}),height=165,key='input',help_id='UJ-V04')
 with b:
  intensity=ui.x.conversation_intensity(q)
  ui.chart('Conversation Depth',px.bar(intensity,x='intensity',y='conversations',text='conversations',color_discrete_sequence=ui.COLOURS),height=165,key='intensity',help_id='UJ-V05')
 st.caption(f'Chat opening: {opening} active users opened AI / active users. Chat initiation: {initiation} active users asked / active users. Both use a proposed active-user rule; the 80% design target applies only to the user open-to-question transition in the funnel.')
 st.session_state.journey_summary=pd.DataFrame([{'Measure':'Ordered entry-to-question sessions','Value':ui.fraction(sent,entries),'Population':route},{'Measure':'Recorded question events','Value':len(messages),'Population':route},{'Measure':'Backend questions','Value':len(q),'Population':'Separate backend logs'}])
