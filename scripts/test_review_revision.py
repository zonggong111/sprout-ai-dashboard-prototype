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
