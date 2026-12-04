from datetime import date
import pandas as pd
import pytest
from src import answerability_model as m


def test_fixture_retains_original_synthetic_questions_and_unverified_gaps():
 from src.report_model import beta_sources
 q,original_evals=beta_sources();u,e=m.mock_data();c,a=m.select_data(u,e,(date(2026,10,1),date(2026,12,4)),'judge-v2')
 assert len(c)==40
 assert c.set_index('unit_id').question.to_dict()==q.set_index('questionId').parentQuestion.to_dict()
 assert c.set_index('unit_id').ai_response.to_dict()==q.set_index('questionId').aiResponse.to_dict()
 assert m.topic_gaps(c)['Gap rate'].isna().all() and m.topic_gaps(c).Gaps.isna().all()
 assert len(m.evidence(c,a))==40
 for original in original_evals.itertuples():
  found=a.loc[a.unit_id.eq(original.questionId)&a.criterion.eq(original.dimension)&a.source.eq('Human')]
  assert found.raw_result.iloc[0]==original.humanVerdict


def test_weighted_not_mean_of_daily_percentages():
 e=pd.DataFrame([dict(period='A',criterion='Accuracy',result='Fail')]+[dict(period='B',criterion='Accuracy',result='Pass')]*9)
 row=m.rates(e,['criterion']).iloc[0]
 assert row.failures==1 and row.valid==10 and row.rate==.1
 assert m.rates(e.assign(result='N/A'),['criterion']).empty


def test_latest_revision_asof_and_conflicting_rows():
 u,e=m.mock_data();old=e.loc[e.source.eq('LLM Judge')].iloc[[0]].copy();new=old.copy();new['evaluation_date']=new.evaluation_date+pd.Timedelta(days=2);new['revision']=2;new['evaluation_id']='MOCK-REVISED';new['result']='Fail'
 both=pd.concat([old,old,new],ignore_index=True);version=old.version.iloc[0]
 assert len(m.current(both,old.evaluation_date.iloc[0].date(),version))==1
 assert m.current(both,new.evaluation_date.iloc[0].date(),version).iloc[0].evaluation_id=='MOCK-REVISED'
 conflict=old.copy();conflict['result']='Fail' if old.result.iloc[0]!='Fail' else 'Pass';conflict['evaluation_id']='MOCK-CONFLICT'
 with pytest.raises(ValueError):m.current(pd.concat([old,conflict]),date(2026,12,4),version)


def test_three_month_default_and_append_without_new_chart():
 u,e=m.mock_data();start,end=m.default_bounds(u);assert (start,end)==(date(2026,9,5),date(2026,12,4))
 row=u.loc[u.unit_id.str.startswith('MOCK-')].iloc[[0]].copy();row['unit_id']='MOCK-NEW-DAY';row['service_date']=pd.Timestamp('2026-12-05');row['conversation_id']='MOCK-C-NEW'
 appended=pd.concat([u,row],ignore_index=True);assert m.default_bounds(appended)[1]==date(2026,12,5)
 c,a=m.select_data(appended,e,(date(2026,12,5),date(2026,12,5)),'mock-v1')
 assert len(c)==1 and a.empty
 fig=m.figure(a,'Daily',(date(2026,12,5),date(2026,12,5)))
 assert 'N/A' in fig.layout.annotations[0].text


def test_matched_source_version_only_and_overlap_not_causal():
 u,e=m.mock_data();c,a=m.select_data(u,e,m.default_bounds(u),'mock-v1');j=a.loc[a.source.eq('LLM Judge')];h=a.loc[a.source.eq('Human')]
 with pytest.raises(ValueError):m.comparison(j,h,('Before','After'))
 b=j.copy();b['version']='new-rubric'
 with pytest.raises(ValueError):m.comparison(j,b,('Before','After'))
 compare=m.comparison(j,j,('Before','After'))
 assert set(compare['Change (pp)'])=={'+0.0'}


def test_review_uses_matching_criteria_only_not_all_questions():
 u,e=m.mock_data();c,a=m.select_data(u,e,m.default_bounds(u),'mock-v1');stats,pairs=m.review(a,int(c.eligible.sum()));stats={name:(n,d) for name,n,d in stats}
 assert stats['Agreement · paired criteria'][1]==len(pairs)
 assert stats['Discrepancies · paired criteria'][0]==int((~pairs.agree).sum())
 assert stats['Human-reviewed flags'][0]+stats['Pending human review'][0]==stats['Judge flagged'][0]
 assert stats['Judge coverage'][0]<=len(c)
 assert pairs[['unit_id','agent','criterion','version']].duplicated().sum()==0


def test_causes_are_not_confirmed_by_agreement_and_topic_denominator():
 u,e=m.mock_data();c,a=m.select_data(u,e,m.default_bounds(u),'mock-v1');human=m.reasons(a,'Human')
 assert set(human.reason)=={'Unclassified / not supplied'}
 gaps=m.topic_gaps(c)
 for row in gaps.itertuples():
  scoped=c.loc[c.topic.eq(row.topic)]
  eligible=scoped.eligible&scoped.gap_eligible
  assert row.Questions==len(scoped) and row.Eligible==eligible.sum()
  assert row.Gaps==(scoped.outcome.eq(m.OUTCOMES[1])&eligible).sum()
  assert row._asdict()['Gaps']/row.Eligible==pytest.approx(row[-1])
 assert m.OUTCOMES[2] not in m.reasons(a,'LLM Judge').reason.tolist()


def test_normalized_replayed_rows_are_idempotent_and_unknown_outcome_is_not_a_gap():
 u,e=m.mock_data();replayed=u.copy();replayed['service_date']=replayed.service_date.dt.strftime('%Y-%m-%d')
 copy=e.copy();copy['evaluation_date']=copy.evaluation_date.dt.strftime('%Y-%m-%d')
 a,b=m.validate(pd.concat([u,replayed]),pd.concat([e,copy]))
 assert len(a)==len(u) and len(b)==len(e)
 future=e.iloc[[0]].copy();future['evaluation_date']=pd.Timestamp('2026-12-05');future['revision']=2;future['evaluation_id']='MOCK-FUTURE-REVIEW'
 assert m.default_bounds(u,pd.concat([e,future]))[1]==date(2026,12,5)
 row=u.iloc[[0]].copy();row['unit_id']='MOCK-UNKNOWN';row['outcome']='Unexpected code';row['gap_eligible']=True
 extra,_=m.validate(row,e.iloc[0:0]);assert extra.outcome.iloc[0]==m.OUTCOMES[-1] and not extra.gap_eligible.iloc[0]


def test_empty_cohort_evidence_does_not_coerce_empty_datetime_map():
 u,e=m.mock_data();c,a=m.select_data(u,e,(date(2026,9,5),date(2026,12,4)),'mock-v1','Beta Round 1')
 assert c.empty and a.empty
 table=m.evidence(c,a);assert table.empty and 'AI Response' in table and 'Evaluation dates' in table
