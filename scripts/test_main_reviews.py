"""Regression checks for the public, illustrative Main Dashboard."""
import pandas as pd
from src.main_reviews import pairs, PASSED, BOTH, MISSED, REVERSED, EMPTY
from src.review_model import data
from src.master_catalog import metric_table
from src.presentation_help import EXPLANATIONS,CONTROLS


def test_current_help_and_labels():
    table=metric_table()
    assert set(table['Visual ID'])==set(EXPLANATIONS)
    assert not table.astype(str).apply(lambda x:x.str.contains('beta',case=False)).any().any()
    assert all('beta' not in text.lower() for text in [*EXPLANATIONS.values(),*CONTROLS.values()])


def test_same_question_measure_final_only():
    frame=pd.DataFrame([
        ['one','Accuracy','LLM Judge','Pass',''],
        ['one','Accuracy','Human','Fail','Initial only'],
        ['one','Quality','Lead','Fail','Wrong measure'],
        ['two','Accuracy','LLM Judge','Fail','One; Two'],
        ['two','Accuracy','Lead','Fail','Two; Three'],
        ['two','Quality','LLM Judge','Pass',''],
        ['two','Quality','Lead','Fail',''],
        ['two','Safety','LLM Judge','Fail','One'],
        ['two','Safety','Lead','Missing',''],
    ],columns=['unit_id','criterion','source','result','reason']).assign(comment='')
    valid,judge,final,p=pairs(frame)
    assert len(valid)==8 and len(judge)==4 and len(final)==3
    assert p.unit_id.tolist()==['two','two']
    assert p.Outcome.tolist()==[BOTH,MISSED]
    assert p.categories.tolist()==[['One','Three','Two'],[EMPTY]]
    assert pairs(frame.iloc[:3])[-1].empty


def test_demo_has_four_outcomes_and_no_private_identifiers():
    u,e=data()
    assert u.unit_id.str.startswith('DEMO-').all()
    assert not u[['unit_id','conversation_id','question','ai_response','phase']].astype(str).apply(lambda x:x.str.contains('beta',case=False)).any().any()
    for version,units in u.groupby('criteria_version'):
        _,_,lead,p=pairs(e.loc[e.version.eq(version)])
        assert set(p.Outcome)=={PASSED,BOTH,MISSED,REVERSED}
        for field,c in [('source_issue','Accuracy'),('human_issue','Safety')]:
            assert set(units.loc[units[field].ne(''),'unit_id'])<=set(lead.loc[lead.result.eq('Fail')&lead.criterion.eq(c),'unit_id'])
        failed=set(units.loc[units.grounding.eq('Fail'),'unit_id'])
        flagged=set(units.loc[units.source_issue.ne(''),'unit_id'])
        assert failed & flagged


def test_finding_source_is_question_level_not_paired_assessment():
    from src.main_reviews import source_groups, OVERLAP, JUDGE_ONLY, HUMAN_ONLY, source_rate
    frame=pd.DataFrame({
        'grounding':['Fail','Fail','Pass','NA','Missing','Pass','Fail'],
        'source_issue':['Age suitability; Link not working','','Age suitability','Missing citation',
                        'Claim questioned','','  '],
    },index=[2,6,7,9,12,18,27])
    assert source_groups(frame).tolist()==[OVERLAP,JUDGE_ONLY,HUMAN_ONLY,HUMAN_ONLY,HUMAN_ONLY,'',JUDGE_ONLY]
    assert source_rate(0,0)=='—' and source_rate(0,5)=='0.00%'
    assert source_rate(1,3)=='33.33%'


def test_demo_source_reason_and_finding_partition():
    from src.main_reviews import source_groups, OVERLAP, JUDGE_ONLY, HUMAN_ONLY
    from src.beta_framework import SUPPORT_ISSUES
    u,_=data()
    for _,d in u.groupby('criteria_version'):
        checked=d.grounding.isin(['Pass','Fail'])
        assert d.loc[checked,'citation'].ne('').all()
        assert d.loc[d.agent.eq('Recommendation'),'grounding'].eq('NA').all()
        assert d.support_issue.ne('').equals(d.grounding.eq('Fail'))
        assert set(d.loc[d.grounding.eq('Fail'),'support_issue'])==set(SUPPORT_ISSUES)
        groups=source_groups(d)
        assert set(groups)=={'',OVERLAP,JUDGE_ONLY,HUMAN_ONLY}
        assert groups.ne('').equals(d.grounding.eq('Fail') | d.source_issue.ne(''))
        assert groups.eq(OVERLAP).equals(d.grounding.eq('Fail') & d.source_issue.ne(''))
