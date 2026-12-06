"""Case-ID and denominator acceptance checks for the seven-page design."""
import sys
from pathlib import Path
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.report_model import *
from src import dashboard_extensions as x

@pytest.fixture
def model():
    q,e=beta_sources();return q,e,case_facts(q,e)

def test_current_assessment_unique(model):
    q,e,f=model
    assert len(q)==40 and len(e)==120
    assert not e.duplicated(['questionId','dimension']).any()
    assert set(e.questionId)==set(q.questionId)

def test_all_baseline_denominators(model):
    k=beta_kpis(model[2]);assert k['evaluated']==39 and k['failed']==14
    assert k['failure_rate']==14/39 and k['multi']==4
    assert k['human']==4 and k['reviewed']==4 and k['pending']==10
    assert k['coverage']==4/14 and k['direct']==18

def test_multi_dimension_case_counts_once(model):
    one=model[2].loc[lambda f:f.questionId.eq('BQ-005')]
    k=beta_kpis(one);assert k['failed']==k['multi']==k['evaluated']==1
    assert one.iloc[0].failedDimensions==['Accuracy','Quality']

def test_human_failure_independent_of_judge(model):
    one=model[2].loc[lambda f:f.questionId.eq('BQ-013')]
    assert not one.iloc[0].judgeAnyFail and one.iloc[0].humanConfirmed
    k=beta_kpis(one);assert k['human']==1 and k['failed']==0 and k['coverage'] is None

def test_appropriate_conditional_is_not_failure(model):
    one=model[2].loc[lambda d:d.questionId.eq('BQ-001')].iloc[0]
    assert one.guardrailBehaviour=='Conditional'
    assert not one.judgeAnyFail and not one.handlingDefect and not one.knowledgeGapCandidateFlag

def test_outcome_filters_exact_question_ids(model):
    q,e,f=model
    for outcome in q.finalResponseOutcome.unique():
        result=filter_beta(f,{'outcome':outcome})
        expected=q.loc[q.finalResponseOutcome.eq(outcome)]
        assert set(result.questionId)==set(expected.questionId)
        assert result.groupby('topic').questionId.nunique().to_dict()==expected.groupby('topic').questionId.nunique().to_dict()

def test_topic_filters_themes_and_evidence(model):
    q,e,f=model;result=filter_beta(f,{'topic':'Healthy Eating'})
    assert len(result)==10
    assert set(result.questionId)==set(q.loc[q.topic.eq('Healthy Eating'),'questionId'])
    assert sum(result.groupby('finalResponseOutcome').questionId.nunique())==10

def test_agent_rate_and_matrix_denominators(model):
    q,e,f=model;chosen=filter_beta(f,{'agent':'Recommendation Agent'})
    eligible=chosen.loc[chosen.eligible];k=beta_kpis(chosen)
    assert k['evaluated']==len(eligible)
    assert k['failed']==eligible.loc[eligible.judgeAnyFail].questionId.nunique()
    matrix=dimension_matrix(chosen,e).iloc[0]
    for dim in DIMENSIONS:
        rows=e.loc[e.questionId.isin(chosen.questionId)&e.dimension.eq(dim)&e.judgeVerdict.isin(['Pass','Fail'])]
        n=rows.questionId.nunique();fail=rows.loc[rows.judgeVerdict.eq('Fail')].questionId.nunique()
        assert f'{fail}/{n}' in matrix[dim]

def test_missing_not_pass_and_na_dimension_excluded(model):
    q,e,f=model
    assert not f.loc[f.questionId.eq('BQ-009'),'eligible'].iloc[0]
    assert f.loc[f.questionId.eq('BQ-010'),'eligible'].iloc[0]
    assert dimension_matrix(f.loc[f.questionId.eq('BQ-010')],e).iloc[0]['Safety']=='— (no eligible verdicts)'

def test_failure_patterns_are_exclusive(model):
    failed=model[2].loc[lambda f:f.eligible&f.judgeAnyFail]
    assert failed.groupby('pattern').questionId.nunique().sum()==14
    assert sum(len(v) for v in failed.failedDimensions)>14

def test_dimension_filters_preserve_exact_ids(model):
    f=model[2]
    for dimension in DIMENSIONS:
        selected=filter_beta(f,{'dimension':dimension})
        expected=f.loc[f.failedDimensions.map(lambda v:dimension in v)]
        assert set(selected.questionId)==set(expected.questionId)

def test_no_denominator_returns_unavailable(model):
    k=beta_kpis(model[2].iloc[:0])
    assert k['failure_rate'] is None and k['coverage'] is None

def test_feedback_bridge_overlap_and_linkage():
    root=Path(__file__).resolve().parents[1]/'outputs/tables/feedback'
    tables={'feedback_cases':pd.read_csv(root/'feedback_cases.csv'),'feedback_case_reasons':pd.read_csv(root/'feedback_case_reasons.csv')}
    cases,bridge=main_feedback(tables,None)
    assert cases.feedback_id.nunique()==10 and len(bridge)>10
    matching=set(bridge.loc[bridge.feedback_reason.eq('Missing details'),'feedback_id'])
    assert len(matching)==4 and matching.issubset(set(cases.feedback_id))

def test_cluster_member_ids_have_source_link():
    root=Path(__file__).resolve().parents[1]/'outputs/tables'
    clusters=pd.read_csv(root/'parent_needs/repeated_question_clusters.csv')
    questions=pd.read_csv(root/'cleaned/cleaned_conversations.csv')
    for _,row in clusters.iterrows():
        ids={v.strip() for v in row.query_ids.split('|')}
        assert ids.issubset(set(questions.query_id))
        assert questions.loc[questions.query_id.isin(ids),'primary_topic'].eq(row.primary_topic).all()

def test_entry_rates_match_source_denominators():
    root=Path(__file__).resolve().parents[1]/'outputs/tables'
    events=pd.read_csv(root/'cleaned/cleaned_ga_events.csv');routes=x.entry_point_performance(events)
    for _,r in routes.iterrows():assert r.activation_rate==r.active_chat_sessions/r.entry_sessions
    assert int(routes.entry_sessions.sum())==91

def test_runtime_only_uses_fictional_cases(model):
    q,e,f=model
    assert q.questionId.str.fullmatch(r'BQ-\d{3}').all()
    assert not any('ParentID' in column or 'ChildID' in column for column in q)

def test_preserve_portal_kpi_baseline():
    p=Path(__file__).resolve().parents[1]/'outputs/tables/cleaned/cleaned_ga_events.csv'
    k=x.portal_summary(pd.read_csv(p))
    # The design-only page-view extension adds 24 explicit feature visits.
    assert [k[v] for v in ['unique_users','first_time_users','returning_users','page_views']]==[47,17,30,235]
    assert round(k['average_engagement_seconds'],1)==96.6

def test_preserve_conversation_kpi_baseline():
    p=Path(__file__).resolve().parents[1]/'outputs/tables/cleaned/cleaned_conversations.csv'
    q=pd.read_csv(p);assert len(q)==101 and q.user_id_anonymised.nunique()==36 and q.conversation_id.nunique()==62
    assert round(len(q)/36,2)==2.81 and round(len(q)/62,2)==1.63

def test_preserve_ga_feedback_baseline():
    p=Path(__file__).resolve().parents[1]/'outputs/tables/cleaned/cleaned_ga_events.csv'
    e=pd.read_csv(p);types=e.feedback_type.str.lower().value_counts()
    assert [types[v] for v in ['positive','negative','general']]==[22,6,4]
    assert types[['positive','negative','general']].sum()==32

def test_preserve_operations_baseline():
    p=Path(__file__).resolve().parents[1]/'outputs/tables/cleaned/cleaned_conversations.csv'
    q=pd.read_csv(p);o=x.operational_demo(q)
    assert o.human_reviewed.sum()==32 and o.llm_judge_flagged.sum()==0
    assert o.input_tokens.sum()+o.output_tokens.sum()==125370
    assert round(o.estimated_cost_usd.sum(),2)==.28

def test_preserve_recurring_cluster_baseline():
    p=Path(__file__).resolve().parents[1]/'outputs/tables/parent_needs/repeated_question_clusters.csv'
    d=pd.read_csv(p);assert len(d)==18 and d.number_of_similar_questions.sum()==77
    healthy=d.loc[d.primary_topic.eq('Healthy Eating / Nutrition')]
    assert len(healthy)==4 and healthy.number_of_similar_questions.sum()==18

def test_human_decision_does_not_require_complete_judge(model):
    q,e,f=model;e=e.copy()
    e.loc[e.questionId.eq('BQ-009')&e.dimension.eq('Quality'),'humanVerdict']='Fail'
    one=case_facts(q,e).loc[lambda d:d.questionId.eq('BQ-009')]
    assert not one.iloc[0].eligible
    assert beta_kpis(one)['human']==1 and beta_kpis(one)['evaluated']==0

def test_missing_driver_is_not_dropped(model):
    f=model[2];selected=filter_beta(f,{'driver':'Unclassified (no tag)'})
    assert set(selected.questionId)==set(f.loc[f.syntheticFailureDrivers.map(lambda v:not v),'questionId'])
