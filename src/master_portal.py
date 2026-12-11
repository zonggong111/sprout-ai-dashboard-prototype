"""Portal feature usage design retaining source limitations and native patterns."""
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from src.presentation_help import control,title as info_title
from src import portal_model as p

def render(ui,tables,dates,grain):
 events,_,_=ui.filtered(tables,dates);w=p.prepare(events);period_w=w.copy()
 if st.session_state.get('m_hour') is not None:
  local=pd.to_datetime(w.event_timestamp,utc=True).dt.tz_convert('Asia/Singapore')
  w=w.loc[local.dt.hour.eq(int(st.session_state.m_hour))&local.dt.day_name().eq(st.session_state.m_day)]
 pillar=st.session_state.get('m_pillar','All')
 if pillar!='All':w=w.loc[w.content_pillar.eq(pillar)]
 group=st.session_state.get('portal_feature_saved',{}).get('group','Business function');selected=st.session_state.get('m_feature','All')
 if selected!='All':w=w.loc[w[group].eq(selected)]
 s=p.stats(w)
 ui.metrics([('Unique PP Visitors',s['users'],'Distinct mock user IDs with a portal visit in the selected period.'),('Active PP Users · proposed',s['active_users'] if s['active_users'] is not None else 'N/A','Distinct users meeting a provisional business activity flag. Qualifying activities await confirmation; this is not GA4 Active Users.'),('First Login Recorded',s['first'] if s['first'] is not None else 'N/A','Distinct users with a first-login flag in the period. A user can also have a later returning session.'),('Returning Users',s['returning'] if s['returning'] is not None else 'N/A','Distinct users with a later synthetic session. This can overlap with First Login Recorded; the returning definition awaits confirmation.'),('Page Views',s['page_views'],'Recorded page_view events in the selected scope.'),('Engagement Rate',ui.fraction(s['engaged_sessions'],s['sessions']) if s['engaged_sessions'] is not None else 'N/A','Synthetic engaged sessions / selected sessions. External 51% GA4 reference is provisional and not a portal target.')],references={5:('ga4_engagement_rate',s['engagement_rate'])})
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
    active_trend=p.trend(w,'Active Users',grain,dates)
    figure.data[0].name='Unique PP Visitors';figure.data[0].showlegend=True
    figure.add_scatter(x=active_trend.period,y=active_trend.Value,name='Active PP Users · proposed',mode='lines+markers',line=dict(color='#167c80',width=2),connectgaps=False)
    if has_projection and st.session_state.get('portal_show_expected_reach',False):
     # Fixed synthetic planning example, independent of observed user counts.
     interval={'Day':1,'Week':7,'Month':30}[grain]
     start=pd.to_datetime(tables['cleaned_ga_events'].event_timestamp,utc=True).min().tz_localize(None).normalize()
     expected=[round(3+1.5*max(0,(pd.Timestamp(day)-start).days)/interval) for day in trend.period]
     figure.add_scatter(x=trend.period,y=expected,name='Expected Reach · illustrative',mode='lines',line=dict(color='#D97706',dash='dash',width=2),hovertemplate='Illustrative projection: %{y}<br>Not an approved target<extra></extra>')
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
   type_col,mandatory_col,options_col=st.columns([2.3,2.2,1.2],vertical_alignment='bottom')
   with type_col:user_type=st.selectbox('User type',['All Users','First-time Users','Returning Users'] if 'is_returning_session' in w and w.is_returning_session.notna().all() else ['All Users'],key='portal_feature_user_type',label_visibility='collapsed',help='Filter the feature chart by all, first-time or returning users. Returning classification is proposed.')
   with mandatory_col:exclude_mandatory=st.checkbox('Exclude mandatory',value=True,key='portal_exclude_mandatory',help='Consent submission and other mandatory events are proposed exclusions; none is currently recorded in the mock source.')
   with options_col:
    with st.popover('Measures'):
     feature_measure=st.selectbox('Feature activity',['Unique users','Event counts','Original measures'],key='portal_feature_activity')
     metric=st.selectbox('Original measure',list(p.METRICS),key='feature_metric',help=control('Feature metric'),disabled=feature_measure!='Original measures')
   top=(p.feature_table(w,metric,group,st.session_state.get('portal_feature_saved',{}).get('pages','All pages')) if feature_measure=='Original measures' else p.feature_engagement(w,user_type,exclude_mandatory,feature_measure,group,st.session_state.get('portal_feature_saved',{}).get('pages','All pages'))).head(8)
   figure=ui.bars(top,'Feature','Value')
   precision=0 if feature_measure!='Original measures' or metric in ('Page Views','Active Users') else 2 if metric=='Average Views per Active User' else 1
   suffix=' s' if feature_measure=='Original measures' and metric=='Average Engagement Time per Active User' else ''
   label=metric if feature_measure=='Original measures' else feature_measure
   figure.update_traces(texttemplate=f'%{{x:,.{precision}f}}{suffix}',hovertemplate=f'%{{y}}<br>{label}: %{{x:,.{precision}f}}{suffix}<extra></extra>')
   if 'Activity class' in top:
    figure.update_traces(customdata=top.sort_values('Value')[['Activity class']],hovertemplate=f'%{{y}}<br>{label}: %{{x:,.{precision}f}}<br>%{{customdata[0]}}<extra></extra>')
   figure.update_xaxes(tickformat=',d' if precision==0 else f',.{precision}f')
   ui.chart('Portal Feature Usage · '+label,figure,height=145,key='features',target='m_feature',help_id='PR-F01' if feature_measure!='Original measures' else {'Page Views':'PR-F01','Active Users':'PR-F02','Average Views per Active User':'PR-F03','Average Engagement Time per Active User':'PR-F04'}[metric],container=False,x_unit=p.METRICS[metric][0] if feature_measure=='Original measures' else 'users' if feature_measure=='Unique users' else 'events',plot_margin=dict(l=125,r=35,t=4,b=18))
   native_n,native_d=p.returning_native_engagement(period_w)
   st.html(f'<div class="native-engagement"><b>Returning native feature engagement · proposed</b><span>{native_n/native_d:.1%} ({native_n}/{native_d})</span></div>' if native_d else '<div class="native-engagement"><b>Returning native feature engagement · proposed</b><span>N/A</span></div>')
 with c:
  resources=w.loc[w.event_name.eq('resource_card_click')]
  ui.chart('Resource clicks by content pillar',ui.bars(ui.counts(resources,'content_pillar'),'content_pillar','Count'),height=224,key='pillars',target='m_pillar')
 st.session_state.portal_evidence=w;st.session_state.portal_feature_context=(w,metric)


def feature_details(ui,payload):
 w,metric=payload
 a,b=st.columns([6,1]);a.subheader('Portal Feature Usage Details');b.button('Back to report',on_click=ui.close_detail,width='stretch')
 st.caption('Synthetic data only. Business-function mapping is provisional. Distinct users are recalculated across the underlying events, never summed across pages; duration averages use summed duration / the matching active-user count.')
 snapshot=w.loc[w['Business function'].eq('Wellbeing snapshot')&w.event_name.eq('page_view')]
 snapshot_users=snapshot.user_id_anonymised.dropna().nunique()
 st.caption(f'Wellbeing Snapshot: {snapshot_users} unique parents with a recorded view. Engagement rate: N/A until the eligible parent population for the same period is confirmed. A view is an interaction proxy, not completed pre-screening.')
 a,b=st.columns(2)
 def reset_feature():
  st.session_state.m_feature='All'
  st.session_state.portal_feature_saved={'group':st.session_state.get('feature_group','Business function'),'pages':st.session_state.get('feature_pages','All pages')}
 with a:group=st.selectbox('Feature grouping',['Business function','Original page name'],index=['Business function','Original page name'].index(st.session_state.get('portal_feature_saved',{}).get('group','Business function')),key='feature_group',on_change=reset_feature,help=control('Grouping'))
 with b:pages=st.selectbox('Page inclusion',['All pages','Business pages only','System/access only'],index=['All pages','Business pages only','System/access only'].index(st.session_state.get('portal_feature_saved',{}).get('pages','All pages')),key='feature_pages',on_change=reset_feature,help=control('Page inclusion'))
 st.session_state.portal_feature_saved={'group':group,'pages':pages}
 st.caption('System/access includes Login Loading, Session Timeout, Logged Out and authorisation errors. No page is silently excluded. Original page names remain visible.')
 info_title('Original Page Details',key='PR-D01')
 activity=st.session_state.get('portal_feature_activity','Unique users')
 user_type=st.session_state.get('portal_feature_user_type','All Users')
 exclude=st.session_state.get('portal_exclude_mandatory',True)
 detail=p.feature_table(w,metric,'Original page name',pages) if activity=='Original measures' else p.feature_engagement(w,user_type,exclude,activity,'Original page name',pages)
 st.dataframe(detail,hide_index=True,height=400,width='stretch')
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
