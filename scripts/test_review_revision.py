import pandas as pd
from src import review_model as r
from src import answerability_model as m
from src import ga_assessment as ga

def test_outcomes_partition_all_unique_questions_and_keep_raw_fields():
 u,e=r.data();assert not u.unit_id.duplicated().any()
 for data in [u,u.iloc[:0],u.loc[u.criteria_version.eq('judge-v2')]]:
  table=r.outcome_counts(data);assert table.Questions.sum()==len(data)
  assert set(data['Reporting outcome']).issubset(r.OUTCOMES)
 assert u.loc[u.raw_outcome.isin(['Fallback','Fallback response']),'Reporting outcome'].eq(r.OUTCOMES[1]).all()
 assert u.loc[u.raw_outcome.eq('Answer with conditions'),'Reporting outcome'].eq(r.OUTCOMES[0]).all()
 assert u.loc[u['Handling defect'].eq('Yes'),'Reporting outcome'].ne(r.OUTCOMES[2]).all()
 assert r.outcome_counts(u.loc[u.criteria_version.eq('judge-v2')]).loc[r.OUTCOMES[1],'Questions']==1
 assert u.loc[u['Original topic'].eq('Health Navigation'),'topic'].eq('Health Navigation').all()
 assert {'question','ai_response','Original topic','Safety rule triggered','Fallback signal','Handling defect'}.issubset(u.columns)

def test_pass_trends_recalculate_weighted_counts_and_show_targets():
 u,e=r.data();c,a=m.select_data(u,e,m.default_bounds(u),'mock-v1');a=a.loc[a.source.eq('LLM Judge')]
 for grain in ['Day','Week','Month']:
  fig=r.trend(a,grain,m.default_bounds(u));assert len(fig.data)==3
  assert {float(shape.y0) for shape in fig.layout.shapes}=={.8,1.}
  for trace in fig.data:
   for rate,counts in zip(trace.y,trace.customdata):
    if pd.notna(rate):assert rate==counts[0]/counts[2]
   assert trace.connectgaps is False
 na=a.copy();na.loc[na.criterion.eq('Safety'),'result']='N/A'
 chart=r.trend(na,'Week',m.default_bounds(u))
 assert pd.isna(next(t.y for t in chart.data if t.name=='Safety')).all()
 changed=r.trend(a,'Week',m.default_bounds(u),{'Accuracy':.7,'Quality':.85,'Safety':1.})
 assert {float(s.y0) for s in changed.layout.shapes}=={.7,.85,1.}

def test_latest_assessments_and_no_cross_source_counting():
 u,e=r.data();c,a=m.select_data(u,e,m.default_bounds(u),'mock-v1');j=a.loc[a.source.eq('LLM Judge')]
 result=r.performance(j);assert result.Evaluated.sum()==j.result.isin(['Pass','Fail']).sum()
 assert (result.Passed+result.Failed).equals(result.Evaluated)
 assert 'Topics' in r.definition_rows().Metric.tolist()
 assert set(ga.table().Status).issubset({'Directly supported','Requires additional calculation','Requires additional data or tracking','Pending validation'})
 assert 'duration' in ga.help_text('Engagement / session')
 assert 'not duration' in ga.help_text('actions')

def test_safety_includes_answered_triggers_and_gap_candidates_are_explicit():
 u,_=r.data();beta=u.loc[u.criteria_version.eq('judge-v2')]
 safety=r.signal_scope(beta,'Safety rules')
 assert safety['Safety rule triggered'].eq('Yes').all()
 assert safety['Reporting outcome'].eq('Answered').any()
 candidates=r.signal_scope(beta,'Potential information gaps')
 assert candidates['Potential gap candidate'].all()
 unknown=u.loc[u.criteria_version.eq('mock-v1')]
 assert unknown['Potential gap candidate'].isna().all()
 assert r.signal_scope(unknown,'Potential information gaps').empty
 assert r.signal_counts(unknown,'Potential information gaps').Cases.isna().all()
 assert 'Unable to answer' in r.OUTCOMES
 # A primary fallback count is not the overlapping fallback-signal count.
 assert len(beta.loc[beta['Fallback signal'].eq('Yes')])>=r.outcome_counts(beta).loc['Fallback response','Questions']

def test_period_comparison_and_failure_rates_use_valid_denominators():
 u,e=r.data();_,a=m.select_data(u,e,m.default_bounds(u),'mock-v1');valid=a.loc[a.source.eq('LLM Judge')&a.result.isin(['Pass','Fail'])];failed=valid.loc[valid.result.eq('Fail')]
 target=r.period_targets(valid,{'Accuracy':.75,'Quality':.8,'Safety':1.})
 for row in target.itertuples(index=False):
  eligible=valid.loc[valid.criterion.eq(row[0])];assert row[1]==f'{eligible.result.eq("Pass").sum()}/{len(eligible)}'
 dims=r.failure_dimensions(valid,failed)
 assert dims['Failed checks'].sum()==len(failed) and dims['Valid checks'].sum()==len(valid)
 empty=r.period_targets(valid.iloc[:0]);assert empty['Pass rate'].eq('N/A').all() and empty['Difference (pp)'].eq('N/A').all()
 assert len(failed)>failed.unit_id.nunique()


def test_single_month_axis_has_a_month_label_not_subsecond_ticks():
 u,e=r.data();beta=u.loc[u.criteria_version.eq('judge-v2')];bounds=m.default_bounds(beta);_,a=m.select_data(u,e,bounds,'judge-v2');a=a.loc[a.source.eq('LLM Judge')]
 chart=r.trend(a,'Month',bounds)
 assert list(chart.layout.xaxis.ticktext)==['Oct 2026']
 assert pd.Timestamp(chart.layout.xaxis.range[1])-pd.Timestamp(chart.layout.xaxis.range[0])>=pd.Timedelta(days=1)
 assert len(chart.data[0].x)==1
