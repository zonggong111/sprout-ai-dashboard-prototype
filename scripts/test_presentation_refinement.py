"""Business-help coverage and the availability distinction requested for features."""
import re
import pandas as pd
from src.master_catalog import ROWS,metric_table,help_text
from src.presentation_help import EXPLANATIONS,CONTROLS
from src import portal_model as p,review_model as r

def test_every_catalogue_entry_has_a_distinct_business_explanation():
 assert set(EXPLANATIONS)=={row['Visual ID'] for row in ROWS}
 assert len(set(EXPLANATIONS.values()))==len(EXPLANATIONS)
 forbidden=['COUNTDISTINCT','SUM(','unit_id','query_id','event_name','chat_message_sent','non-additive','As you can see','Let me explain','I would like']
 for key,value in {**EXPLANATIONS,**CONTROLS}.items():
  assert len(value.split())>=15,key
  assert value.endswith('.'),key
  assert not any(token in value for token in forbidden),(key,value)
 assert help_text('PR-F03')!=help_text('PR-F04')
 assert metric_table()['Calculation formula'].str.contains('COUNTDISTINCT',regex=False).any()
 assert '80%' in EXPLANATIONS['EP-V01'] and '100%' in EXPLANATIONS['EP-V01']

def sample():
 return pd.DataFrame([dict(user_id_anonymised='u',session_id='s',event_timestamp='2026-10-01T00:00:00Z',event_name='cta_click',page_title='Health Plan',is_active_user=True,is_first_login=True,engagement_time=10,cta_label='view_health_plan')])

def test_unavailable_feature_views_are_not_invented_zeroes():
 w=p.prepare(sample());assert p.stats(w)['page_views']==0
 for metric in ['Page views','Views / active user']:
  table=p.feature_table(w,metric)
  assert table.Value.isna().all() and table.Availability.eq('Page-view coverage unavailable').all()
 w['page_view_coverage_complete']=True
 assert p.feature_table(w,'Page views').Value.eq(0).all()
 w.loc[0,'event_name']='page_view'
 assert p.feature_table(w,'Page views').Value.eq(1).all()

def test_unknown_returning_is_not_a_complement_or_a_partition():
 w=p.prepare(sample());assert p.stats(w)['first']==1 and p.stats(w)['returning'] is None
 w['is_returning_user']=True
 assert p.stats(w)['first']==p.stats(w)['returning']==1

def test_proposed_outcome_tags_and_framework_remain_unchanged():
 u,e=r.data();assert len(u)==792 and len(e)==1682
 assert r.criteria_for('Guardrail')==['Safety']
 assert r.criteria_for('Information')==r.criteria_for('Recommendation')==['Accuracy','Quality']
 assert r.outcome_counts(u).Questions.sum()==len(u)
