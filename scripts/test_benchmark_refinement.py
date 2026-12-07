"""Source-status contracts for targeted benchmark and presentation changes."""
from src.benchmarks import REFERENCES,RESEARCH,reference_lines,difference_colour
from src.master_catalog import find
from src import beta_framework
from src import portal_model as portal
import pandas as pd
from pathlib import Path


def test_published_references_remain_context_until_comparable_data_exists():
    ga=REFERENCES['ga4_engagement_rate']
    assert ga.value==.51 and ga.unit=='proportion'
    assert 'Engaged sessions / total sessions' in ga.metric_definition
    assert 'seconds/session' in ga.comparability_limitation
    assert find('PR-K06')['Denominator']=='Selected synthetic sessions'
    assert find('PR-K06')['Target and approval'].startswith('Published external median')
    assert REFERENCES['returning'].applicable_period=='Monthly'
    depth=REFERENCES['messages_depth']
    assert (depth.value,depth.details['median'],depth.details['single_message_share'])==(3.02,2,.424)
    assert depth.comparison_direction=='neutral'


def test_positive_rating_target_uses_binary_denominator_and_is_unapproved():
    rate=find('PF-K06')
    assert rate['Numerator']=='Positive feedback submissions'
    assert rate['Denominator']=='Positive + Negative submissions'
    assert 'General' in rate['Definition']
    assert 'pending business confirmation' in rate['Target and approval']
    assert REFERENCES['positive_rating'].value==.9
    assert RESEARCH['picu_positive_rating'].value==44/46
    assert difference_colour('positive_rating',22/28)=='#C43D32'
    assert 'approval pending' in reference_lines('positive_rating',22/28)[1]
    assert find('PF-K05')['Denominator']=='Positive + Negative feedback submissions'


def test_web_vitals_are_future_page_performance_requirements():
    lcp=find('OPS-VITAL-LCP');inp=find('OPS-VITAL-INP')
    assert lcp['Unit']=='seconds at p75' and inp['Unit']=='milliseconds at p75'
    assert 'No corresponding' in lcp['Reporting population']
    assert 'No corresponding' in inp['Reporting population']
    assert 'AI/API response latency' in lcp['Current limitation']
    assert (RESEARCH['core_web_vitals_lcp'].value,RESEARCH['core_web_vitals_inp'].value)==(2.5,200)


def test_historical_beta_pass_targets_stay_unchanged():
    assert beta_framework.config()['targets']=={'Accuracy':.8,'Quality':.8,'Safety':1.0}
    assert 'SUM passed' in find('EP-V01')['Definition']
    assert 'Historical Beta references' in find('EP-V01')['Target and approval']


def test_mock_engagement_and_returning_are_counted_from_session_records():
    root=Path(__file__).resolve().parents[1]
    raw=pd.read_csv(root/'outputs/tables/cleaned/cleaned_ga_events.csv')
    flags=portal.synthetic_session_flags()
    assert len(flags)==120 and not flags.duplicated(['user_id_anonymised','session_id']).any()
    assert flags.is_engaged_session.sum()==70
    assert flags.loc[flags.is_returning_session,'user_id_anonymised'].nunique()==40
    assert raw.data_notice.str.contains('SYNTHETIC').all()
    sample=portal.prepare(raw)
    scope=portal.stats(sample)
    assert (scope['engaged_sessions'],scope['sessions'],scope['engagement_rate'])==(70,120,70/120)
    assert scope['returning']==40 and scope['first']==17
    assert scope['page_views']==235
    features=portal.feature_table(sample,'Page Views')
    assert {'Home and child dashboard','iSprout AI chat','Wellbeing snapshot','Lifestyle questionnaire','Health Plan','Learning resources'}.issubset(set(features.Feature))
