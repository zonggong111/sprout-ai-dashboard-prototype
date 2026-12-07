"""7 December business-unit and source-population contracts for synthetic examples."""
from pathlib import Path

import pandas as pd

from src import dashboard_extensions as x
from src import portal_model as p
from src.master_journey import funnel_target_assessment
from src import review_model as r
from src import answerability_model as a


DATA = Path(__file__).resolve().parents[1] / 'outputs/tables/cleaned/cleaned_ga_events.csv'


def events():
    return p.prepare(pd.read_csv(DATA))


def test_recorded_questions_include_both_input_methods_without_double_counting():
    work = events()
    questions = p.question_events(work)
    methods = questions['Input type'].value_counts()
    assert methods.to_dict() == {'Quick Reply': 65, 'Free Text': 51}
    assert len(questions) == x.question_input_types(work).message_count.sum() == 116
    duplicate = pd.concat([work, work.loc[questions.index[:1]]], ignore_index=True)
    assert len(p.question_events(duplicate)) == 116
    prompt_only = work.loc[questions.index[:1]].copy()
    prompt_only['event_name'] = 'page_view'
    assert p.question_events(prompt_only).empty
    funnel, sessions = p.ordered_journey(work)
    assert funnel.Users.tolist() == [47, 44, 38]
    assert int(sessions['Send after entry'].sum()) == 66


def test_funnel_target_assessment_uses_open_to_question_denominator():
    achieved = funnel_target_assessment(44, 38)
    assert round(achieved['rate'] * 100, 1) == 86.4
    assert round(achieved['difference'], 1) == 6.4
    assert achieved['status'] == 'Target Achieved' and achieved['color'] == '#147D64'
    below = funnel_target_assessment(44, 30)
    assert below['status'] == 'Below Target' and below['difference'] < 0 and below['color'] == '#B42328'
    unavailable = funnel_target_assessment(0, 0)
    assert unavailable['status'] == 'Data Unavailable' and unavailable['rate'] is None and unavailable['color'] == '#667085'


def test_feature_view_and_user_cohorts_are_aligned():
    work = events()
    views = p.feature_table(work, 'Page Views').set_index('Feature').Value
    users = p.feature_table(work, 'Active Users').set_index('Feature').Value
    rates = p.feature_table(work, 'Average Views per Active User').set_index('Feature').Value
    for feature in views.dropna().index:
        assert 0 < users[feature] <= views[feature]
        assert rates[feature] == views[feature] / users[feature]
    assert pd.isna(users['Other / mapping pending'])


def test_rating_and_evaluation_denominators_are_separate():
    work = events()
    ratings = work.loc[work.event_name.eq('feedback_submit')].feedback_type.value_counts()
    assert ratings[['positive', 'negative', 'general']].tolist() == [22, 6, 4]
    assert 22 / (22 + 6) == 0.7857142857142857
    assert 6 / (22 + 6) == 0.21428571428571427
    units, evaluations = r.data()
    cohort = units.loc[units.criteria_version.eq(r.DEFAULT_VERSION)]
    bounds = a.default_bounds(cohort)
    cohort, current = a.select_data(units, evaluations, bounds, r.DEFAULT_VERSION)
    valid = current.loc[current.source.eq('LLM Judge') & current.result.isin(['Pass', 'Fail'])]
    coverage = r.coverage(cohort, valid)
    assert (coverage['eligible'], coverage['any_evaluated'], coverage['complete']) == (72, 67, 64)
    assert (len(valid), int(valid.result.eq('Pass').sum()), int(valid.result.eq('Fail').sum())) == (109, 87, 22)
