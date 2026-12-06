"""Ordered, source-compatible journey design; clicks are not successful delivery."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from src import portal_model as p

def render(ui,tables,dates,grain,legacy):
 events,q,daily=ui.filtered(tables,dates);events=p.prepare(events);funnel,sessions=p.ordered_journey(events)
 if sessions is None:st.info('Journey requires dated user/session-linked entry and Send events.');return
 route=st.session_state.get('m_route','All');scope=sessions if route=='All' else sessions.loc[sessions['Entry route'].eq(route)]
 entries=len(scope);sent=int(scope['Send after entry'].sum());messages=int(events.event_name.eq('chat_message_sent').sum())
 conv=q.conversation_id.nunique() if 'conversation_id' in q else q.session_id.nunique()
 ui.metrics([('Sessions That Opened iSprout AI',entries,'Distinct user+session keys with a recorded chat-entry flag. Route selection applies to this cohort.'),('Sessions That Led to a Send Event',sent,'Sessions with a Send event after entry, same user+session. Not confirmed delivery or a defined conversation-start event.'),('Entry-to-Send Rate',ui.fraction(sent,entries),'Ordered Send-after-entry sessions / eligible entry sessions, not a user conversion rate.'),('Send Button Clicks',messages,'All-route chat_message_sent events in the selected dates. Tracking specification attaches this to the Send button; successful submission remains unverified.'),('Average Questions per Conversation',ui.number(len(q)/conv,2) if conv else 'N/A','Separate backend-log question rows / distinct conversation IDs. GA route selection does not filter unrelated backend logs.')])
 a,b,c=st.columns([3,4.5,4.5])
 with a:
  fig=go.Figure(go.Funnel(y=funnel.Stage,x=funnel.Users,textinfo='value+percent initial',marker_color=ui.COLOURS))
  ui.chart('User Journey to iSprout AI',fig,height=220,key='funnel')
 with b:
  routes=sessions.groupby('Entry route').agg(Entries=('Session','size'),Sends=('Send after entry','sum')).reset_index()
  fig=go.Figure()
  for field,label,color in [('Entries','Entry sessions',ui.COLOURS[1]),('Sends','Send after entry',ui.COLOURS[0])]:fig.add_bar(y=routes['Entry route'].map(legacy._human_label),x=routes[field],orientation='h',name=label,customdata=routes[['Entry route']],marker_color=color)
  fig.update_layout(barmode='group');ui.chart('Chat Engagement by Entry Point',fig,height=220,key='routes',target='m_route',axis='customdata')
 with c:
  freq={'Day':'D','Week':'W-SUN','Month':'M'}[grain];work=events.copy();work['period']=pd.to_datetime(work.event_timestamp,utc=True).dt.tz_localize(None).dt.to_period(freq).dt.start_time
  rows=[]
  for date,g in work.groupby('period'):
   entries=g.loc[g.chat_entry_event_flag.astype(str).str.lower().eq('true'),['user_id_anonymised','session_id']].drop_duplicates().shape[0]
   sends=int(g.event_name.eq('chat_message_sent').sum())
   rows.append({'period':date,'Chat Entry Sessions':entries,'Send Button Clicks':sends})
  periods=pd.period_range(dates[0],dates[1],freq=freq).start_time
  data=pd.DataFrame(rows,columns=['period','Chat Entry Sessions','Send Button Clicks']).set_index('period').reindex(periods).rename_axis('period').reset_index()
  fig=go.Figure()
  for name,color in [('Chat Entry Sessions',ui.COLOURS[0]),('Send Button Clicks','#E58A18')]:
   fig.add_scatter(x=data.period,y=data[name],mode='lines+markers',name=name,line=dict(color=color,width=2),connectgaps=False,hovertemplate='%{x|%d %b %Y}<br>'+name+': %{y:.0f}<extra></extra>')
  ui.chart('iSprout AI Activity Over Time',fig,height=220,key='activity',help_id='UJ-V03')
 opened=int(funnel.Users.iloc[1]);clicked=int(funnel.Users.iloc[2]);rate=clicked/opened if opened else None
 if rate is not None:st.markdown(f'**AI Open-to-Send Conversion:** {clicked}/{opened} = **{rate:.1%}** · 🟠 **Proposed target: 80% — approval pending** · **{100*(rate-.8):+.1f} pp**')
 else:st.markdown('**AI Open-to-Send Conversion:** N/A · 🟠 **Proposed target: 80% — approval pending**')
 a,b=st.columns([4,8])
 with a:
  inputs=ui.x.question_input_types(events)
  ui.chart('Typed Questions and Suggested Replies',px.bar(inputs,x='input_type',y='message_count',text='message_count',color_discrete_sequence=ui.COLOURS,labels={'message_count':'Events','input_type':'Input method'}),height=165,key='input')
 with b:
  intensity=ui.x.conversation_intensity(q)
  ui.chart('Questions per Conversation',px.bar(intensity,x='intensity',y='conversations',text='conversations',color_discrete_sequence=ui.COLOURS),height=165,key='intensity')
 st.caption('Funnel: same user/session, ordered portal visit → AI entry → Send event. Conversation-start and confirmed-delivery events remain unavailable. Typed/suggested counts use explicit mock tags, not subtraction. Backend conversations and GA events remain separate. External context only: UPAL monthly repeat users 44%; Parkinson chatbot depth mean 3.02 messages, median 2, single-message 42.4%. Neither is a comparable local target.')
 st.session_state.journey_summary=pd.DataFrame([{'Measure':'Ordered entry-to-Send sessions','Value':ui.fraction(sent,entries),'Population':route},{'Measure':'Send events','Value':messages,'Population':'All GA-shaped routes'},{'Measure':'Questions','Value':len(q),'Population':'Separate backend logs'}])
