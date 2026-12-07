"""Regression tests for the current Beta 2 framework, never historical results."""
import pandas as pd
import pytest
from src import review_model as r, answerability_model as m, portal_model as p
from src.master_catalog import metric_table,ga_table

def population():
 u,e=r.data();base=u.loc[u.criteria_version.eq(r.DEFAULT_VERSION)];bounds=m.default_bounds(base);u,e=m.select_data(u,e,bounds,r.DEFAULT_VERSION);return u,e.loc[e.source.eq('LLM Judge')],bounds

def test_framework_and_coverage():
 u,e,b=population();assert len(u)==72
 assert set(u.agent)=={'Information','Recommendation','Guardrail'}
 assert all(c in r.criteria_for(a) for a,c in zip(e.agent,e.criterion))
 assert not u.unit_id.duplicated().any()
 stats=r.coverage(u,e);assert stats['complete']<=stats['any_evaluated']<=stats['eligible']==72
 assert stats['passed']+stats['failed']==stats['criterion_checks']
 assert stats['failed_records']<=stats['failed']
 assert u.conversation_id.nunique()<len(u)

def test_outcomes_and_independent_signals():
 u,e,b=population();assert r.outcome_counts(u).Questions.sum()==len(u)
 assert (r.outcome_counts(u).Questions>0).all()
 assert u.loc[u['Safety rule triggered'].eq('Yes'),'Reporting outcome'].eq('Answered').any()
 assert u.loc[u['Fallback signal'].eq('Yes'),'Reporting outcome'].nunique()>1
 assert u['Confirmed knowledge gap'].isna().all()
 gap=r.signal_scope(u,r.GAP_VIEW);assert gap['Potential gap candidate'].all()
 unknown=u.copy();unknown['Potential gap candidate']=pd.NA
 assert r.signal_scope(unknown,r.GAP_VIEW).empty
 assert r.signal_counts(unknown,r.GAP_VIEW).Cases.isna().all()
 assert 'Unclassified — Pending Review' in r.OUTCOMES
 assert u.loc[u.raw_outcome.eq('Partly answered'),'Reporting outcome'].eq('Unclassified — Pending Review').all()

def test_weighted_calendar_trends_and_applicability():
 u,e,b=population()
 for agent in ['All',*sorted(u.agent.unique())]:
  a=e if agent=='All' else e.loc[e.agent.eq(agent)]
  for grain in ['Day','Week','Month']:
   fig=r.trend(a,grain,b,criteria=r.criteria_for(agent))
   assert set(t.name for t in fig.data)==set(r.criteria_for(agent))
   for t in fig.data:
    assert t.connectgaps is False
    for rate,counts in zip(t.y,t.customdata):
     if pd.notna(rate):assert rate==counts[0]/counts[2]
   assert all(s.line.color=='#B42328' for s in fig.layout.shapes)
   assert list(fig.layout.yaxis.ticktext)==['0%','20%','40%','60%','80%','100%']
  table=r.period_targets(a,agent=agent)
  assert table.loc[~table.Measure.isin(r.criteria_for(agent)),'Status'].eq('Not applicable').all()
 assert list(r.trend(e,'Month',b).layout.xaxis.ticktext)==['Oct 2026']

def test_sources_comparisons_and_denominators():
 u,e,b=population();valid=e.loc[e.result.isin(['Pass','Fail'])];failed=valid.loc[valid.result.eq('Fail')]
 assert r.performance(e).Evaluated.sum()==len(valid)
 dims=r.failure_dimensions(valid,failed);assert dims['Valid checks'].sum()==len(valid)
 assert dims['Failed checks'].sum()==len(failed)
 assert r.period_targets(e.iloc[:0])['Pass rate'].eq('N/A').all()
 result=r.compare_periods(e,e)
 assert not result.empty
 other=e.copy();other['source']='Human'
 with pytest.raises(ValueError):r.compare_periods(e,other)

def events():
 return pd.DataFrame([dict(user_id_anonymised='u',session_id='s',event_timestamp=f'2026-10-01T00:0{i}:00Z',event_name=name,page_title='Home',chat_entry_event_flag=i==1,chat_message_event_flag=i==2,entry_point='bottom_nav',engagement_time=10,is_first_login=True,data_notice='SYNTHETIC') for i,name in enumerate(['page_view','page_view','chat_message_sent'])])

def test_portal_distinct_weighted_metrics_and_unknowns():
 w=p.prepare(events());s=p.stats(w)
 assert s['users']==s['sessions']==1 and s['page_views']==2 and s['returning'] is None
 assert s['engagement_per_session']==30
 for metric in p.METRICS:
  x=p.feature_table(w,metric);assert len(x)==1
 unmarked=events().drop(columns='data_notice');assert p.stats(p.prepare(unmarked))['active_users'] is None
 sub=p.prepare(events().iloc[1:]);assert set(sub.active_user_design)==set(w.active_user_design)

def test_journey_requires_order_and_same_session():
 w=p.prepare(events());f,s=p.ordered_journey(w);assert list(f.Users)==[1,1,1] and s['Send after entry'].all()
 w.loc[w.event_name.eq('chat_message_sent'),'session_id']='different'
 f,s=p.ordered_journey(w);assert list(f.Users)==[1,1,0] and not s['Send after entry'].any()
 w=w.drop(columns='chat_entry_event_flag');assert p.ordered_journey(w)==(None,None)

def test_dictionary_and_ga_cover_current_scope():
 d=metric_table();assert len(d)>=70 and not d['Visual ID'].duplicated().any()
 for col in ['Business purpose','Calculation formula','Numerator','Denominator','Data source','Required source fields','Current limitation','Validation status']:
  assert d[col].notna().all()
 ga=ga_table();assert len(ga)>=25
 assert set(ga['Mapping status']).issubset({'Pending validation','Not a GA-based metric'})
 u,_,_=population();assert u.question.str.startswith('SYNTHETIC QUESTION').all() and u.ai_response.str.startswith('SYNTHETIC RESPONSE').all()
