"""Portal feature usage design retaining source limitations and native patterns."""
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from src.presentation_help import control,title as info_title
from src import portal_model as p

def render(ui,tables,dates,grain):
 events,_,_=ui.filtered(tables,dates);w=p.prepare(events)
 if st.session_state.get('m_hour') is not None:
  local=pd.to_datetime(w.event_timestamp,utc=True).dt.tz_convert('Asia/Singapore')
  w=w.loc[local.dt.hour.eq(int(st.session_state.m_hour))&local.dt.day_name().eq(st.session_state.m_day)]
 pillar=st.session_state.get('m_pillar','All')
 if pillar!='All':w=w.loc[w.content_pillar.eq(pillar)]
 group=st.session_state.get('portal_feature_saved',{}).get('group','Business function');selected=st.session_state.get('m_feature','All')
 if selected!='All':w=w.loc[w[group].eq(selected)]
 s=p.stats(w)
 ui.metrics([('Unique Portal Users',s['users'],'Distinct mock reporting IDs within the full selected period. Active Users uses a separate provisional qualification flag.'),('Users with a First Login Recorded',s['first'] if s['first'] is not None else 'N/A','Source first-login flag, not a verified GA new-user definition.'),('Returning users',s['returning'] if s['returning'] is not None else 'N/A','Distinct users with a later synthetic session; not total users minus first logins.'),('Page views',s['page_views'],'Recorded page_view events in the selected scope.'),('Engagement / session',f'{s["engagement_per_session"]:.1f}s' if s['engagement_per_session'] is not None else 'N/A','Recorded seconds per session; distinct from Engagement Rate.'),('Engagement Rate',ui.fraction(s['engaged_sessions'],s['sessions']) if s['engaged_sessions'] is not None else 'N/A','Synthetic engaged sessions / selected sessions. Actual GA4 source fields pending.')],references={5:('ga4_engagement_rate',s['engagement_rate'])})
 a,b=st.columns([5,7])
 with a:
  with st.container(border=True,key='visual_portal_trend'):
   options=list(p.TREND_METRICS)
   if st.session_state.get('portal_trend_metric') not in options:st.session_state.portal_trend_metric=options[0]
   source=tables['cleaned_ga_events']
   has_projection=bool(len(source) and 'data_notice' in source and source.data_notice.fillna('').str.contains('SYNTHETIC',case=False).all())
   st.session_state.setdefault('portal_show_expected_reach',has_projection)
   metric_col,reach_col=st.columns([3,2],vertical_alignment='bottom')
   with metric_col:metric=st.selectbox('Trend metric',options,key='portal_trend_metric',help=control('Trend metric'))
   with reach_col:st.toggle('Expected reach',key='portal_show_expected_reach',disabled=metric!='Unique Portal Users' or not has_projection,help='Illustrative projection only; school rollout and eligible parent population require business confirmation.')
   unit='seconds/user' if metric=='Average Engagement Time per Active User' else 'users' if metric in ('Unique Portal Users','Active Users') else 'clicks' if metric=='CTA Clicks' else 'views'
   trend=p.trend(w,metric,grain,dates);figure=p.line(trend,grain,colour='#2872A5')
   if metric=='Unique Portal Users':
    if has_projection and st.session_state.get('portal_show_expected_reach',False):
     # Fixed synthetic planning example, independent of observed user counts.
     interval={'Day':1,'Week':7,'Month':30}[grain]
     start=pd.to_datetime(tables['cleaned_ga_events'].event_timestamp,utc=True).min().tz_localize(None).normalize()
     expected=[round(3+1.5*max(0,(pd.Timestamp(day)-start).days)/interval) for day in trend.period]
     figure.add_scatter(x=trend.period,y=expected,name='Illustrative Expected Reach — Pending Business Confirmation',mode='lines',line=dict(color='#D97706',dash='dash',width=2))
     figure.data[0].name='Actual Unique Portal Users';figure.data[0].showlegend=True
     if len({day.year for day in trend.period})==1:
      figure.update_xaxes(ticktext=[pd.Timestamp(day).strftime('%b' if grain=='Month' else '%d %b') for day in figure.layout.xaxis.tickvals])
   ui.chart(f'{grain} usage · {metric} ({unit})',figure,height=138,key='portaltrend',container=False,plot_margin=dict(l=8,r=35,t=20 if metric=='Unique Portal Users' and has_projection and st.session_state.get('portal_show_expected_reach',False) else 8,b=35))
 with b:
  heat=ui.x.portal_activity_heatmap(w);heat.columns=heat.columns.astype(str)
  ui.matrix('Page views by weekday / hour (SGT)',heat,height=207,cell_targets=('m_day','m_hour'),compact=True)
 a,b,c=st.columns([2.5,6,3.5])
 with a:
  figure=go.Figure()
  for label,value in [('First login recorded',s['first']),('Returning users',s['returning'])]:
   if value is not None:figure.add_bar(x=[value],y=[label],orientation='h',marker_color=ui.COLOURS[0],text=[value],textposition='outside',cliponaxis=False,showlegend=False)
   else:figure.add_annotation(x=0,y=label,xref='x',yref='y',text='N/A — not recorded',showarrow=False,xanchor='left',font_size=11)
  figure.update_yaxes(categoryorder='array',categoryarray=['Returning users','First login recorded'])
  figure.update_xaxes(range=[0,max(s['first'] or 0,s['returning'] or 0,1)*1.4])
  ui.chart('First and Returning Users',figure,height=224,key='audience',help_id='PR-V04')
 with b:
  with st.container(border=True,key='visual_portal_feature'):
   if st.session_state.get('feature_metric') in p.METRIC_ALIASES:st.session_state.feature_metric=p.METRIC_ALIASES[st.session_state.feature_metric]
   metric=st.selectbox('Measure',list(p.METRICS),key='feature_metric',help=control('Feature metric'))
   top=p.feature_table(w,metric,group,st.session_state.get('portal_feature_saved',{}).get('pages','All pages')).head(8)
   figure=ui.bars(top,'Feature','Value')
   precision=0 if metric in ('Page Views','Active Users') else 2 if metric=='Average Views per Active User' else 1
   suffix=' s' if metric=='Average Engagement Time per Active User' else ''
   figure.update_traces(texttemplate=f'%{{x:,.{precision}f}}{suffix}',hovertemplate=f'%{{y}}<br>{metric}: %{{x:,.{precision}f}}{suffix}<extra></extra>')
   figure.update_xaxes(tickformat=',d' if precision==0 else f',.{precision}f')
   ui.chart('Portal Feature Usage · '+metric,figure,height=155,key='features',target='m_feature',help_id={'Page Views':'PR-F01','Active Users':'PR-F02','Average Views per Active User':'PR-F03','Average Engagement Time per Active User':'PR-F04'}[metric],container=False,x_unit=p.METRICS[metric][0],plot_margin=dict(l=8,r=35,t=8,b=32))
 with c:
  resources=w.loc[w.event_name.eq('resource_card_click')]
  ui.chart('Resource clicks by content pillar',ui.bars(ui.counts(resources,'content_pillar'),'content_pillar','Count'),height=224,key='pillars',target='m_pillar')
 st.caption('Mock active-user flags and page mapping need GA confirmation. Views, clicks and duration are separate measures; no portal target is approved.')
 st.session_state.portal_evidence=w;st.session_state.portal_feature_context=(w,metric)


def feature_details(ui,payload):
 w,metric=payload
 a,b=st.columns([6,1]);a.subheader('Portal Feature Usage Details');b.button('Back to report',on_click=ui.close_detail,width='stretch')
 st.caption('Synthetic data only. Business-function mapping is provisional. Distinct users are recalculated across the underlying events, never summed across pages; duration averages use summed duration / the matching active-user count.')
 a,b=st.columns(2)
 def reset_feature():
  st.session_state.m_feature='All'
  st.session_state.portal_feature_saved={'group':st.session_state.get('feature_group','Business function'),'pages':st.session_state.get('feature_pages','All pages')}
 with a:group=st.selectbox('Feature grouping',['Business function','Original page name'],index=['Business function','Original page name'].index(st.session_state.get('portal_feature_saved',{}).get('group','Business function')),key='feature_group',on_change=reset_feature,help=control('Grouping'))
 with b:pages=st.selectbox('Page inclusion',['All pages','Business pages only','System/access only'],index=['All pages','Business pages only','System/access only'].index(st.session_state.get('portal_feature_saved',{}).get('pages','All pages')),key='feature_pages',on_change=reset_feature,help=control('Page inclusion'))
 st.session_state.portal_feature_saved={'group':group,'pages':pages}
 st.caption('System/access includes Login Loading, Session Timeout, Logged Out and authorisation errors. No page is silently excluded. Original page names remain visible.')
 info_title('Original Page Details',key='PR-D01')
 st.dataframe(p.feature_table(w,metric,'Original page name',pages),hide_index=True,height=400,width='stretch')
 st.caption('SIT and Production report alignment, active-user definition and engagement-time capture still require validation. Page views do not establish questionnaire completion or another completed action.')
 a,b=st.columns(2)
 a.button('Recorded Portal Actions',width='stretch',on_click=ui.open_detail,args=('portal_actions',w))
 b.button('Original event records',width='stretch',on_click=ui.open_detail,args=('events',w))


def action_details(ui,payload):
 a,b=st.columns([6,1]);a.subheader('Recorded Portal Actions');b.button('Back to report',on_click=ui.close_detail,width='stretch')
 work=p.actions(payload)
 st.caption('Supporting click/action frequency, not engagement duration or completed tasks. Legacy synthetic event aliases are normalised to the specified CTA label design; no production mapping is asserted.')
 ui.chart('Recorded Portal Actions · frequency',ui.bars(ui.counts(work,'Action'),'Action','Count'),height=270,key='actions',target='m_action')
 chosen=st.session_state.get('m_action','All');scope=work if chosen=='All' else work.loc[work.Action.eq(chosen)]
 info_title('Recorded Action Details',key='PR-V06')
 st.dataframe(scope[['event_timestamp','Original event name','event_name','cta_label','Original page name','Action']],height=230,width='stretch',hide_index=True)
