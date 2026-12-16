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
