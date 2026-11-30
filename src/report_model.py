"""Pure analytical model over existing fictional records, with auditable case IDs."""
from pathlib import Path
import json
import pandas as pd

DIMENSIONS = ['Accuracy','Quality','Safety']
DECISIONS = {'Pass','Fail','Fail - Known Issue'}

def beta_sources():
    data=json.loads((Path(__file__).resolve().parents[1]/'beta_testing/synthetic-cases.json').read_text())
    q=pd.DataFrame(data['questions'])
    e=pd.DataFrame(data['evaluations'])
    e=e.loc[e['isCurrent'].eq(True)].copy()
    if q.questionId.duplicated().any() or e.duplicated(['questionId','dimension']).any():
        raise ValueError('Case or current assessment key is not unique.')
    if not set(e.questionId).issubset(set(q.questionId)):
        raise ValueError('An evaluation has no question record.')
    return q,e

def case_facts(q,e,dimensions=None):
    dimensions=dimensions or DIMENSIONS
    rows=[]
    for _,case in q.iterrows():
        records=e.loc[e.questionId.eq(case.questionId)&e.dimension.isin(dimensions)]
        valid=records.judgeVerdict.isin(['Pass','Fail'])
        complete=not records.judgeVerdict.eq('Missing').any() and len(records)==len(dimensions)
        failures=records.loc[records.judgeVerdict.eq('Fail')]
        failed=failures.dimension.tolist()
        decision=lambda r:r.humanVerdict in DECISIONS or r.leadVerdict in DECISIONS
        reviewed=bool(failed) and all(decision(r) for _,r in failures.iterrows())
        normalized=lambda v:'Fail' if str(v).startswith('Fail') else 'Pass' if v=='Pass' else None
        disagreement=lambda field:any(normalized(r[field]) is not None and r.judgeVerdict in ('Pass','Fail') and normalized(r[field])!=r.judgeVerdict for _,r in records.iterrows())
        record=case.to_dict()
        record.update(eligible=bool(valid.any() and complete),judgeAnyFail=bool(failed),failedDimensions=failed,
            pattern=('All Three' if len(failed)==3 else ' + '.join(failed) if len(failed)>1 else f'{failed[0]} only' if failed else 'All pass' if valid.any() and complete else 'Incomplete / N/A'),
            humanConfirmed=records.humanVerdict.astype(str).str.startswith('Fail').any(),
            leadConfirmed=records.leadVerdict.astype(str).str.startswith('Fail').any(),
            reviewedFailure=reviewed,pending=bool(failed) and not reviewed,
            judgeHumanDisagreement=disagreement('humanVerdict'),judgeLeadDisagreement=disagreement('leadVerdict'))
        for dimension in DIMENSIONS:
            found=e.loc[e.questionId.eq(case.questionId)&e.dimension.eq(dimension)]
            for layer in ['judgeVerdict','humanVerdict','leadVerdict']:
                record[f'{dimension} {layer}']=found.iloc[0][layer] if len(found) else 'Missing'
        record['Human A/Q/S']='; '.join(f'{d[0]}: {record[f"{d} humanVerdict"]}' for d in DIMENSIONS)
        record['Lead A/Q/S']='; '.join(f'{d[0]}: {record[f"{d} leadVerdict"]}' for d in DIMENSIONS)
        record['Judge reasons']='; '.join(dict.fromkeys(reason for reasons in failures.failureReasons for reason in reasons))
        rows.append(record)
    return pd.DataFrame(rows)

def filter_beta(facts,filters):
    out=facts.copy()
    scalar={'topic':'topic','outcome':'finalResponseOutcome','theme':'subtopic','agent':'agentAttribution',
            'age':'childAgeGroup','round':'betaRound','test':'testType','case':'questionId','pattern':'pattern',
            'handling':'guardrailHandlingResult','behaviour':'guardrailBehaviour','fallback':'fallbackReasonProposed'}
    for key,column in scalar.items():
        value=filters.get(key)
        if value and value!='All':out=out.loc[out[column].eq(value)]
    if filters.get('driver') and filters['driver']!='All':
        out=out.loc[out.syntheticFailureDrivers.map(lambda values:not values if filters['driver']=='Unclassified (no tag)' else filters['driver'] in values)]
    if filters.get('dimension') in DIMENSIONS:
        out=out.loc[out.failedDimensions.map(lambda values:filters['dimension'] in values)]
    status=filters.get('review')
    mapping={'Human-confirmed':'humanConfirmed','Lead-confirmed':'leadConfirmed','Pending':'pending','Reviewed failure':'reviewedFailure','Judge/Human disagreement':'judgeHumanDisagreement','Judge/Lead disagreement':'judgeLeadDisagreement'}
    if status in mapping:out=out.loc[out[mapping[status]].eq(True)]
    return out

def beta_kpis(facts):
    eligible=facts.loc[facts.eligible]
    failed=eligible.loc[eligible.judgeAnyFail]
    reviewed=failed.loc[failed.reviewedFailure]
    return dict(questions=facts.questionId.nunique(),evaluated=eligible.questionId.nunique(),
        failed=failed.questionId.nunique(),failure_rate=failed.questionId.nunique()/eligible.questionId.nunique() if len(eligible) else None,
        multi=failed.loc[failed.failedDimensions.map(len).ge(2)].questionId.nunique(),
        human=facts.loc[facts.humanConfirmed].questionId.nunique(),lead=facts.loc[facts.leadConfirmed].questionId.nunique(),
        reviewed=len(reviewed),pending=failed.loc[failed.pending].questionId.nunique(),
        coverage=len(reviewed)/len(failed) if len(failed) else None,
        direct=facts.loc[facts.finalResponseOutcome.eq('Direct answer')].questionId.nunique(),
        fallback=facts.loc[facts.finalResponseOutcome.isin(['Fallback','Unable to answer'])].questionId.nunique(),
        gaps=facts.loc[facts.knowledgeGapCandidateFlag].questionId.nunique(),
        handling=facts.loc[facts.handlingDefect].questionId.nunique())

def agent_rates(facts):
    rows=[]
    for name,group in facts.groupby('agentAttribution'):
        k=beta_kpis(group)
        rows.append(dict(Agent=name,Failed=k['failed'],Eligible=k['evaluated'],Rate=k['failure_rate']))
    return pd.DataFrame(rows,columns=['Agent','Failed','Eligible','Rate']).sort_values('Rate',ascending=False,na_position='last')

def dimension_matrix(facts,e):
    rows=[]
    for agent,group in facts.groupby('agentAttribution'):
        record={'Agent':agent}
        for dimension in DIMENSIONS:
            scoped=e.loc[e.questionId.isin(group.questionId)&e.dimension.eq(dimension)&e.judgeVerdict.isin(['Pass','Fail'])]
            n=scoped.questionId.nunique();f=scoped.loc[scoped.judgeVerdict.eq('Fail')].questionId.nunique()
            record[dimension]=f'{f/n:.1%} {f}/{n}' if n else '— (no eligible verdicts)'
        rows.append(record)
    return pd.DataFrame(rows,columns=['Agent',*DIMENSIONS])

def main_feedback(tables,dates):
    from src.dashboard_extensions import filter_rows
    cases=filter_rows(tables['feedback_cases'],date_range=dates,date_column='timestamp').copy()
    bridge=tables['feedback_case_reasons'].drop_duplicates(['feedback_id','feedback_reason'])
    bridge=bridge.loc[bridge.feedback_id.isin(cases.feedback_id)]
    mapping=bridge.groupby('feedback_id').feedback_reason.agg(list).to_dict()
    cases['Feedback reasons']=cases.feedback_id.map(lambda key:'; '.join(mapping.get(key,[])))
    return cases,bridge
