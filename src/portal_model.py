"""Traceable synthetic GA requirements models, never a production GA adapter."""
import hashlib
from functools import lru_cache
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go

METRICS={'Page Views':('views','page_views'),'Active Users':('users','active_users'),'Average Views per Active User':('views/user','views_per_active_user'),'Average Engagement Time per Active User':('seconds/user','engagement_per_active_user')}
METRIC_ALIASES={'Page views':'Page Views','Active users':'Active Users','Views / active user':'Average Views per Active User','Avg engagement / active user':'Average Engagement Time per Active User'}
TREND_METRICS={'Unique PP Visitors':'users','Active PP Users':'active_users','First-time PP Users':'first','Returning PP Users':'returning','Page Views':'page_views','Engagement Rate':'engagement_rate','Engagement per Session':'engagement_per_session','Engagement Time / Active User':'engagement_per_active_user','CTA Clicks':'cta_clicks'}
TREND_ALIASES={'Unique Portal Users':'Unique PP Visitors','Active Users':'Active PP Users','Average Engagement Time per Active User':'Engagement Time / Active User'}
TREND_UNITS={'Engagement Rate':'%','Engagement per Session':'seconds/session','Engagement Time / Active User':'seconds/user','CTA Clicks':'clicks','Page Views':'views'}
REFERENCE_LABELS={'Unique PP Visitors':'Expected Unique Visitors','Active PP Users':'Expected Active Users','First-time PP Users':'Expected First-time Users','Returning PP Users':'Expected Returning Users','Page Views':'Expected Page Views','Engagement Rate':'Reference Engagement Rate','Engagement per Session':'Reference Engagement Duration','Engagement Time / Active User':'Reference Time / Active User','CTA Clicks':'Expected CTA Clicks'}
COUNT_REFERENCES={'Unique PP Visitors':{'Day':(2,.03),'Week':(6,.35),'Month':(18,1.4)},'Active PP Users':{'Day':(1.5,.025),'Week':(5,.3),'Month':(15,1.1)},'First-time PP Users':{'Day':(.6,.005),'Week':(2,.05),'Month':(6,.2)},'Returning PP Users':{'Day':(1.2,.02),'Week':(4,.25),'Month':(12,.8)},'Page Views':{'Day':(5,.08),'Week':(18,1),'Month':(65,4)},'CTA Clicks':{'Day':(2,.03),'Week':(7,.4),'Month':(25,1.5)}}
MANDATORY_EVENTS={'consent_submit','consent_submission','accept_terms','onboarding_consent'}
NATIVE_FEATURES={'Lifestyle questionnaire','Wellbeing snapshot','Health Plan','Learning resources','Feedback','Account and child access'}
PASSIVE_FEATURES={'Home and child dashboard','iSprout AI chat','System and access'}
ACTION_LABELS={'child_card_select':'Select child profile','resource_card_click':'Click a resource card','complete_lq':'Click questionnaire button','view_health_plan':'Click Health Plan button','view_personalised_recommendations':'Click recommendations button'}

def prepare(events):
 w=events.copy();w['Original event name']=w.event_name;w['Original page name']=w.page_title.fillna('Page not recorded')
 if 'data_notice' in w and len(w) and w.data_notice.fillna('').str.contains('SYNTHETIC',case=False).all():
  flags=synthetic_session_flags()
  w=w.merge(flags[['user_id_anonymised','session_id','is_engaged_session','is_returning_session']],on=['user_id_anonymised','session_id'],how='left',validate='many_to_one')
 for legacy in ['complete_lq','view_health_plan','view_personalised_recommendations']:
  mask=w.event_name.eq(legacy);w.loc[mask,'cta_label']=legacy;w.loc[mask,'event_name']='cta_click'
 # Proposed synthetic activity proxy; never infer it for unlabelled real input.
 if 'data_notice' in w and w.data_notice.fillna('').str.contains('SYNTHETIC',case=False).all():
  qualifying={'chat_message_sent','resource_card_click','child_card_select','cta_click'}
  users=set(w.loc[w.event_name.isin(qualifying),'user_id_anonymised'].dropna())
  w['active_user_design']=w.user_id_anonymised.isin(users).astype('boolean')
 else:w['active_user_design']=pd.Series(pd.NA,index=w.index,dtype='boolean')
 w['Business function']=w['Original page name'].map(function_for)
 w['System page']=w['Business function'].eq('System and access')
 return w

@lru_cache(maxsize=1)
def synthetic_session_flags():
 path=Path(__file__).resolve().parents[1]/'outputs/tables/cleaned/synthetic_ga4_sessions.csv'
 return pd.read_csv(path)

def function_for(title):
 s=str(title).lower().replace('–',' ').replace('-',' ')
 if any(t in s for t in ['login loading','session timeout','logged out','logout','authorisation error']):return 'System and access'
 if 'questionnaire' in s:return 'Lifestyle questionnaire'
 if 'snapshot' in s:return 'Wellbeing snapshot'
 if 'health plan' in s:return 'Health Plan'
 if 'resource' in s or 'article' in s:return 'Learning resources'
 if 'chat' in s or 'sprout' in s:return 'iSprout AI chat'
 if 'feedback' in s:return 'Feedback'
 if 'home' in s or 'dashboard' in s:return 'Home and child dashboard'
 if 'child' in s or 'account' in s:return 'Account and child access'
 return 'Other / mapping pending'

def stats(w):
 users=w.loc[w.event_name.eq('page_view'),'user_id_anonymised'].dropna().nunique();sessions=w[['user_id_anonymised','session_id']].dropna().drop_duplicates().shape[0]
 duration=pd.to_numeric(w.get('engagement_time',pd.Series(float('nan'),index=w.index)),errors='coerce').sum(min_count=1)
 flags=w.get('active_user_design',pd.Series(pd.NA,index=w.index,dtype='boolean'))
 active=w.loc[flags.fillna(False),'user_id_anonymised'].dropna().nunique() if flags.notna().any() else None
 views=int(w.event_name.eq('page_view').sum())
 first=w.loc[w.is_first_login.astype(str).str.lower().eq('true'),'user_id_anonymised'].nunique() if 'is_first_login' in w else None
 returning_field='is_returning_user' if 'is_returning_user' in w else 'is_returning_session' if 'is_returning_session' in w else None
 returning=w.loc[w[returning_field].astype(str).str.lower().eq('true'),'user_id_anonymised'].nunique() if returning_field and w[returning_field].notna().all() else None
 engaged=w.loc[w.is_engaged_session.astype(str).str.lower().eq('true'),['user_id_anonymised','session_id']].drop_duplicates().shape[0] if 'is_engaged_session' in w and w.is_engaged_session.notna().all() else None
 return dict(users=users,sessions=sessions,engaged_sessions=engaged,engagement_rate=engaged/sessions if sessions and engaged is not None else None,page_views=views,active_users=active,views_per_active_user=views/active if active else None,engagement_per_active_user=duration/active if active and pd.notna(duration) else None,engagement_per_session=duration/sessions if sessions and pd.notna(duration) else None,total_engagement=duration,first=first,returning=returning,cta_clicks=int(w.event_name.eq('cta_click').sum()))

def feature_table(w,metric,group='Business function',pages='All pages'):
 if pages=='Business pages only':w=w.loc[~w['System page']]
 elif pages=='System/access only':w=w.loc[w['System page']]
 metric=METRIC_ALIASES.get(metric,metric);key=METRICS[metric][1];rows=[]
 for name,g in w.groupby(group,dropna=False):
  s=stats(g);views=g.loc[g.event_name.eq('page_view')];viewers=set(views.user_id_anonymised.dropna())
  aligned=g.loc[g.user_id_anonymised.isin(viewers)]
  active=stats(aligned)['active_users'] if len(views) else None
  duration=pd.to_numeric(aligned.get('engagement_time',pd.Series(dtype=float)),errors='coerce').sum(min_count=1)
  aligned_values={'active_users':active,'views_per_active_user':s['page_views']/active if active else None,
                  'engagement_per_active_user':duration/active if active and pd.notna(duration) else None}
  value=aligned_values.get(key,s[key]);status='Recorded example activity'
  complete='page_view_coverage_complete' in g and g.page_view_coverage_complete.fillna(False).eq(True).all()
  if key in ['page_views','active_users','views_per_active_user','engagement_per_active_user'] and not s['page_views'] and not complete:value=None;status='Page-view coverage unavailable'
  if pd.isna(value):status='Required measure unavailable' if status=='Recorded example activity' else status
  if name=='Other / mapping pending':status+='; feature mapping pending'
  rows.append({'Feature':name,'Value':value,'Availability':status,'Original pages':', '.join(sorted(g['Original page name'].unique())),'Page type':'System/access' if g['System page'].all() else 'Business / mapping pending'})
 return pd.DataFrame(rows,columns=['Feature','Value','Availability','Original pages','Page type']).sort_values('Value',ascending=False,na_position='last')

def feature_engagement(w,user_type='All Users',exclude_mandatory=True,measure='Unique users',group='Business function',pages='All pages'):
 """Proposed synthetic feature-view/action proxy, distinct within each feature."""
 scoped=w.copy()
 if user_type!='All Users':
  returning=scoped.get('is_returning_session',pd.Series(False,index=scoped.index)).astype(str).str.lower().eq('true')
  scoped=scoped.loc[returning if user_type=='Returning Users' else ~returning]
 if exclude_mandatory:scoped=scoped.loc[~scoped.event_name.isin(MANDATORY_EVENTS)]
 if pages=='Business pages only':scoped=scoped.loc[~scoped['System page']]
 elif pages=='System/access only':scoped=scoped.loc[scoped['System page']]
 activity=scoped.loc[scoped.event_name.eq('page_view')|scoped.event_name.isin(ACTION_LABELS)|scoped.event_name.eq('cta_click')|scoped.event_name.isin(MANDATORY_EVENTS)]
 rows=[]
 for name,g in activity.groupby(group,dropna=False):
  kind='Mandatory transaction' if g.event_name.isin(MANDATORY_EVENTS).all() else 'Native feature · proposed' if g['Business function'].isin(NATIVE_FEATURES).all() and not g.event_name.isin(MANDATORY_EVENTS).any() else 'Passive / access' if g['Business function'].isin(PASSIVE_FEATURES).all() and not g.event_name.isin(MANDATORY_EVENTS).any() else 'Unclassified / mixed · review'
  rows.append({'Feature':name,'Value':g.user_id_anonymised.dropna().nunique() if measure=='Unique users' else len(g),'Unique users':g.user_id_anonymised.dropna().nunique(),'Events':len(g),'Activity class':kind})
 return pd.DataFrame(rows,columns=['Feature','Value','Unique users','Events','Activity class']).sort_values('Value',ascending=False)

def returning_native_engagement(w,qualifying_features=None):
 returning=w.get('is_returning_session',pd.Series(False,index=w.index)).astype(str).str.lower().eq('true')
 cohort=w.loc[returning];denominator=cohort.user_id_anonymised.dropna().nunique()
 features=NATIVE_FEATURES if qualifying_features is None else set(qualifying_features)
 qualifying=cohort.loc[cohort['Business function'].isin(features)&~cohort.event_name.isin(MANDATORY_EVENTS)&(cohort.event_name.eq('page_view')|cohort.event_name.isin(ACTION_LABELS)|cohort.event_name.eq('cta_click'))]
 numerator=qualifying.user_id_anonymised.dropna().nunique()
 return numerator,denominator

def trend(w,metric,grain,bounds):
 freq={'Day':'D','Week':'W-SUN','Month':'M'}[grain];work=w.copy();work['period']=pd.to_datetime(work.event_timestamp,utc=True).dt.tz_localize(None).dt.to_period(freq).dt.start_time
 rows=[]
 for date,g in work.groupby('period'):
  s=stats(g);key=TREND_METRICS[metric] if metric in TREND_METRICS else METRICS[METRIC_ALIASES.get(metric,metric)][1];rows.append({'period':date,'Value':s[key]})
 periods=pd.period_range(bounds[0],bounds[1],freq=freq).start_time
 data=pd.DataFrame(rows,columns=['period','Value']).set_index('period').reindex(periods).rename_axis('period').reset_index()
 return data

def reference_series(periods,metric,grain,origin=None):
 """Independent synthetic period-level design references, never production targets."""
 if not len(periods):return []
 if metric=='Engagement Rate':return [0.51]*len(periods)
 if metric=='Engagement per Session':return [90.0]*len(periods)
 if metric=='Engagement Time / Active User':return [270.0]*len(periods)
 start,slope=COUNT_REFERENCES[metric][grain]
 freq={'Day':'D','Week':'W-SUN','Month':'M'}[grain]
 anchor=pd.Timestamp(origin) if origin is not None and pd.notna(origin) else pd.Timestamp(periods.iloc[0] if hasattr(periods,'iloc') else periods[0])
 if anchor.tzinfo is not None:anchor=anchor.tz_convert(None)
 base=anchor.to_period(freq).ordinal
 return [round(start+slope*(pd.Timestamp(period).to_period(freq).ordinal-base),1) for period in periods]

SCROLL_PAGES={'Health Resources','Learning Resources','Health Plan','Personalised Recommendations'}
SCROLL_THRESHOLDS=(25,50,75,90)

def scroll_depth_by_page(w,threshold=90):
 """One synthetic max-depth observation per eligible page_view; real data stay N/A."""
 views=w.loc[w.event_name.eq('page_view')&w['Original page name'].isin(SCROLL_PAGES)].copy()
 if views.empty:return pd.DataFrame(columns=['Page','Reached','Eligible views','Rate','Threshold','Status'])
 synthetic=bool('data_notice' in views and views.data_notice.fillna('').str.contains('SYNTHETIC',case=False).all())
 if synthetic:
  keys=views[['user_id_anonymised','session_id','event_timestamp','Original page name']].astype(str).agg('|'.join,axis=1)
  depths=[(0,25,50,75,90,100)[int(hashlib.sha256(key.encode()).hexdigest()[:8],16)%6] for key in keys]
  views['max_scroll_depth']=depths
 elif 'max_scroll_depth' in views:
  views['max_scroll_depth']=pd.to_numeric(views.max_scroll_depth,errors='coerce')
 else:views['max_scroll_depth']=float('nan')
 rows=[]
 for page,g in views.groupby('Original page name'):
  valid=g.max_scroll_depth.notna();den=int(valid.sum());num=int(g.loc[valid,'max_scroll_depth'].ge(threshold).sum())
  rows.append({'Page':page,'Reached':num,'Eligible views':den,'Rate':num/den if den else float('nan'),'Threshold':threshold,'Status':'Synthetic design example' if synthetic else 'Recorded max-depth source' if den else 'N/A — tracking unavailable'})
 return pd.DataFrame(rows).sort_values('Rate',ascending=True,na_position='first')

def line(data,grain,colour='#167c80'):
 fig=go.Figure(go.Scatter(x=data.period,y=data.Value,mode='lines+markers',line_color=colour,connectgaps=False))
 ticks=list(data.period[::max(1,(len(data)+6)//7)])
 if len(data) and data.period.iloc[-1] not in ticks:ticks.append(data.period.iloc[-1])
 half=pd.Timedelta(days={'Day':.5,'Week':3.5,'Month':15}[grain]);fig.update_xaxes(tickmode='array',tickvals=ticks,ticktext=[v.strftime('%b %Y' if grain=='Month' else '%d %b<br>%Y') for v in ticks],range=[data.period.iloc[0]-half,data.period.iloc[-1]+half] if len(data) else None)
 if data.Value.notna().sum()==0:fig.add_annotation(text='Unavailable — no compatible records / source field',x=.5,y=.5,xref='paper',yref='paper',showarrow=False)
 return fig

def actions(w):
 work=w.copy();work['Action code']=work.event_name.where(~work.event_name.eq('cta_click'),work.cta_label)
 work=work.loc[work['Action code'].isin(ACTION_LABELS)].copy();work['Action']=work['Action code'].map(ACTION_LABELS)
 return work

def question_events(w):
 """Recorded user-message events; delivery and production message IDs await validation."""
 if 'event_name' not in w:return w.iloc[:0].copy()
 mask=w.event_name.eq('chat_message_sent')
 if 'chat_message_event_flag' in w:mask &= w.chat_message_event_flag.astype(str).str.lower().eq('true')
 messages=w.loc[mask].copy()
 if messages.empty:return messages
 if 'trigger' in messages:
  messages['Input type']=messages.trigger.map({'quick_reply':'Quick Reply','free_text':'Free Text'}).fillna('Unknown')
 else:messages['Input type']='Unknown'
 if 'message_id' in messages and messages.message_id.notna().all():keys=['message_id']
 else:keys=[field for field in ['user_id_anonymised','session_id','event_timestamp','trigger'] if field in messages]
 if keys:messages=messages.drop_duplicates(subset=keys,keep='first')
 return messages

def ordered_journey(w):
 required={'user_id_anonymised','session_id','event_timestamp','chat_entry_event_flag','chat_message_event_flag'}
 if not required.issubset(w):return None,None
 work=w.dropna(subset=['user_id_anonymised','session_id']).copy();work['time']=pd.to_datetime(work.event_timestamp,utc=True,errors='coerce');work=work.loc[work.time.notna()]
 question_ids=set(question_events(work).index)
 portal_mask=work.event_name.eq('page_view')&~work.chat_entry_event_flag.astype(str).str.lower().eq('true')
 portal_users=set(work.loc[portal_mask,'user_id_anonymised']);opened=set();sent=set();sessions=[]
 for (user,session),g in work.groupby(['user_id_anonymised','session_id']):
  g=g.sort_values('time');entries=g.loc[g.chat_entry_event_flag.astype(str).str.lower().eq('true')]
  if entries.empty:continue
  first=entries.iloc[0];messages=g.loc[g.index.isin(question_ids)&g.time.gt(first.time)]
  entry={'User':user,'Session':session,'Entry route':first.entry_point,'Send after entry':not messages.empty};sessions.append(entry)
  views=g.loc[g.event_name.eq('page_view')&~g.chat_entry_event_flag.astype(str).str.lower().eq('true')&g.time.lt(first.time)]
  if not views.empty:
   opened.add(user)
   if not messages.empty:sent.add(user)
 rows=pd.DataFrame(sessions,columns=['User','Session','Entry route','Send after entry'])
 funnel=pd.DataFrame({'Stage':['Portal Visitors','Users Who Opened iSprout AI','Users Who Sent at Least One Message'],'Users':[len(portal_users),len(opened),len(sent)]})
 return funnel,rows
