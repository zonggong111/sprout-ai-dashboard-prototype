"""Ordered, source-compatible journey design; user-message events are a delivery proxy."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from src import portal_model as p

def render(ui,tables,dates,grain,legacy):
 events,q,daily=ui.filtered(tables,dates);events=p.prepare(events);funnel,sessions=p.ordered_journey(events)
 if sessions is None:st.info('Journey requires dated user/session-linked entry and question events.');return
 route=st.session_state.get('m_route','All');scope=sessions if route=='All' else sessions.loc[sessions['Entry route'].eq(route)]
 if route=='All':route_events=events
 else:
  keys=scope[['User','Session']].rename(columns={'User':'user_id_anonymised','Session':'session_id'})
  route_events=events.merge(keys,on=['user_id_anonymised','session_id'],how='inner',validate='many_to_one')
 messages=p.question_events(route_events);entries=len(scope);sent=int(scope['Send after entry'].sum())
 conv=q.conversation_id.nunique() if 'conversation_id' in q else q.session_id.nunique()
 ui.metrics([('Sessions That Opened iSprout AI',entries,'Distinct user+session keys with a recorded chat-entry flag. One user may generate several sessions.'),('Sessions With at Least One Question',sent,'Entry sessions with a later qualifying Quick Reply or Free Text user-message event. Submission delivery is unverified.'),('Entry-to-Question Rate',ui.fraction(sent,entries),'Entry sessions with a later question event / eligible entry sessions; this is a session rate, not user conversion.'),('Total Questions Asked',len(messages),'Distinct recorded Quick Reply and Free Text user-message events, including unknown input types when present. This is a submission-event proxy pending message-ID and delivery validation.'),('Average Questions per Conversation',ui.number(len(q)/conv,2) if conv else 'N/A','Separate backend-log question rows / distinct conversation IDs. GA route selection does not filter unrelated backend logs.')])
 a,b,c=st.columns([3,4.5,4.5])
 with a:
  fig=go.Figure(go.Funnel(y=funnel.Stage,x=funnel.Users,textinfo='value+percent initial',marker_color=ui.COLOURS))
  fig.update_yaxes(tickmode='array',tickvals=funnel.Stage,ticktext=['Portal Visitors','Users Who Opened<br>iSprout AI','Users Who Sent at<br>Least One Message'])
  opened=int(funnel.Users.iloc[1]);sent_users=int(funnel.Users.iloc[2]);rate=sent_users/opened if opened else None
  annotation=f'Open-to-Question Conversion: {rate:.1%} ({sent_users}/{opened})<br><span style="color:#B45309">Proposed target: 80% — approval pending</span>' if rate is not None else 'Open-to-Question Conversion: N/A<br><span style="color:#B45309">Proposed target: 80% — approval pending</span>'
  fig.add_annotation(x=.285,y=-.2,xref='paper',yref='paper',xanchor='center',yanchor='top',text=annotation,showarrow=False,align='center',font=dict(size=11,color='#253746'))
  ui.chart('User Journey to iSprout AI',fig,height=220,key='funnel',plot_margin=dict(l=8,r=12,t=8,b=67))
 with b:
  routes=sessions.groupby('Entry route').agg(Entries=('Session','size'),Sends=('Send after entry','sum')).reset_index()
  fig=go.Figure()
  for field,label,color in [('Entries','Sessions That Opened AI',ui.COLOURS[1]),('Sends','Sessions With at Least One Question',ui.COLOURS[0])]:fig.add_bar(y=routes['Entry route'].map(legacy._human_label),x=routes[field],orientation='h',name=label,customdata=routes[['Entry route']],marker_color=color)
  fig.update_layout(barmode='group');ui.chart('Chat Engagement by Entry Point',fig,height=220,key='routes',target='m_route',axis='customdata')
 with c:
  freq={'Day':'D','Week':'W-SUN','Month':'M'}[grain];work=route_events.copy();work['period']=pd.to_datetime(work.event_timestamp,utc=True).dt.tz_localize(None).dt.to_period(freq).dt.start_time
  question_ids=set(messages.index)
  rows=[]
  for date,g in work.groupby('period'):
   entries=g.loc[g.chat_entry_event_flag.astype(str).str.lower().eq('true'),['user_id_anonymised','session_id']].drop_duplicates().shape[0]
   asked=int(g.index.isin(question_ids).sum()) if route=='All' else len(p.question_events(g))
   rows.append({'period':date,'Chat Entry Sessions':entries,'Questions Asked':asked})
  periods=pd.period_range(dates[0],dates[1],freq=freq).start_time
  data=pd.DataFrame(rows,columns=['period','Chat Entry Sessions','Questions Asked']).set_index('period').reindex(periods).rename_axis('period').reset_index()
  fig=go.Figure()
  for name,color in [('Chat Entry Sessions',ui.COLOURS[0]),('Questions Asked','#E58A18')]:
   fig.add_scatter(x=data.period,y=data[name],mode='lines+markers',name=name,line=dict(color=color,width=2),connectgaps=False,hovertemplate='%{x|%d %b %Y}<br>'+name+': %{y:.0f}<extra></extra>')
  ui.chart('iSprout AI Activity Over Time',fig,height=220,key='activity',help_id='UJ-V03',y_unit='Count')
 a,b=st.columns([4,8])
 with a:
  inputs=ui.x.question_input_types(route_events)
  ui.chart('How Users Engage',px.bar(inputs,x='input_type',y='message_count',text='message_count',color_discrete_sequence=ui.COLOURS,labels={'message_count':'Question events','input_type':'Input method'}),height=165,key='input')
 with b:
  intensity=ui.x.conversation_intensity(q)
  ui.chart('Conversation Depth',px.bar(intensity,x='intensity',y='conversations',text='conversations',color_discrete_sequence=ui.COLOURS),height=165,key='intensity')
 st.caption('Funnel percentages are cumulative from Portal Visitors; the orange 80% target applies only to Open-to-Question Conversion (38/44 in the full example). Question counts use recorded user-message events, not confirmed delivery; a session may contain several questions. Backend conversations are a separate population.')
 st.session_state.journey_summary=pd.DataFrame([{'Measure':'Ordered entry-to-question sessions','Value':ui.fraction(sent,entries),'Population':route},{'Measure':'Recorded question events','Value':len(messages),'Population':route},{'Measure':'Backend questions','Value':len(q),'Population':'Separate backend logs'}])
