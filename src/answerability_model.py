"""Six-panel management prototype. Uses generated synthetic records only."""
import os
from datetime import timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px


OUTCOMES = ["Answered", "Unable due to knowledge gap", "Intentional guardrail refusal", "Other / Unclassified"]
CRITERIA = ["Accuracy", "Quality", "Safety"]
AGENTS = ["Information", "Lifestyle Prescription", "Navigation"]
TOPICS = ["Sleep routines", "Food choices", "App navigation", "Physical activity"]
REASONS = ["Source relevance", "Lifestyle Prescription contradiction", "Personalisation", "Language-related issue"]
PALETTE = ["#117D80", "#BE6347", "#6788A0", "#AAB7C0"]
FACT_KEY = ["unit_id", "agent", "criterion", "source", "version"]


def generated_data():
    start = pd.Timestamp("2026-12-04").date() - timedelta(days=239)
    units, evaluations = [], []
    for i in range(240):
        day = start + timedelta(days=i)
        phase = "Beta Round 1" if i < 75 else "Beta Round 2" if i < 150 else "Production"
        for j in range(3):
            n = i * 3 + j
            uid = f"MOCK-{n:04}"
            topic = TOPICS[(n + i//7) % 4]
            outcome = OUTCOMES[1 if n % 17 == 0 else 2 if n % 23 == 0 else 3 if n % 29 == 0 else 0]
            agent = AGENTS[(i + j) % 3]
            units.append(dict(unit_id=uid, conversation_id=f"MOCK-C{n//2:04}", service_date=day,
                              agent=agent, phase=phase, environment="Production" if i >= 150 else "Beta",
                              beta_round=phase if i < 150 else "", topic=topic,
                              question=f"Mock scenario {n+1}: where can I find information about {topic.lower()}?",
                              outcome=outcome, eligible=True, outcome_source="Mock classification"))
            if n % 11 == 0:
                continue
            for k, criterion in enumerate(CRITERIA):
                result = "N/A" if n % 37 == k else "Fail" if (n * 7 + k * 13) % 100 < (19 - i // 32 + k * 3) else "Pass"
                if outcome == OUTCOMES[2] and result == "Fail":
                    result = "Pass"
                reason = REASONS[(n + k) % 4] if result == "Fail" else ""
                fact = dict(unit_id=uid, agent=agent, criterion=criterion, version="mock-v1",
                            evaluation_date=day, revision=1, reason=reason)
                evaluations.append(dict(fact, source="LLM Judge", result=result))
                if result in ("Pass", "Fail") and (n+k) % (2 if result == "Fail" else 13) == 0:
                    decision = ("Fail" if result == "Pass" else "Pass") if (n+k) % 7 == 0 else result
                    evaluations.append(dict(fact, source="Human", result=decision, reason=""))
    u, e = pd.DataFrame(units), pd.DataFrame(evaluations)
    u = u.drop_duplicates()
    if u.unit_id.duplicated().any():
        raise ValueError("Conflicting unit rows; use one row per unit ID.")
    u["service_date"] = pd.to_datetime(u.service_date)
    u["outcome"] = u.outcome.where(u.outcome.isin(OUTCOMES),OUTCOMES[-1])
    e["evaluation_date"] = pd.to_datetime(e.evaluation_date)
    e["revision"] = pd.to_numeric(e.revision)
    if not e.unit_id.isin(u.unit_id).all() or not e.agent.eq(e.unit_id.map(u.set_index("unit_id").agent)).all():
        raise ValueError("Evaluation records must match a known unit and agent.")
    u['ai_response']=u.unit_id.map(lambda uid:f'SYNTHETIC RESPONSE — DESIGN REVIEW: illustrative information for {uid}; not clinical advice.')
    u['raw_outcome']=u.outcome
    u['criteria_version']='mock-v1'
    u['gap_eligible']=u.outcome.ne(OUTCOMES[-1])
    u['cause_tags']=''
    u['record_origin']='Generated synthetic operational fixture'
    e['raw_result']=e.result
    e['evaluation_id']=e.unit_id+'|'+e.criterion+'|'+e.source+'|'+e.version+'|'+e.revision.astype(str)
    return u, e


def current(e, cutoff, version):
    """Use the latest revision available by cutoff; never sum repeated judgments."""
    e = e.loc[e.version.eq(version) & e.evaluation_date.lt(pd.Timestamp(cutoff) + pd.Timedelta(days=1))].drop_duplicates()
    if e.duplicated(FACT_KEY + ["evaluation_date", "revision"]).any():
        raise ValueError("Conflicting evaluation revisions; resolve upstream.")
    return e.sort_values(["evaluation_date", "revision"]).drop_duplicates(FACT_KEY, keep="last")


def window(u, bounds):
    return u.loc[u.service_date.between(pd.Timestamp(bounds[0]), pd.Timestamp(bounds[1]))]


def rates(e, groups):
    valid = e.loc[e.result.isin(["Pass", "Fail"])].assign(fail=lambda d: d.result.eq("Fail"))
    out = valid.groupby(groups, dropna=False).fail.agg(failures="sum", valid="size").reset_index()
    return out.assign(rate=out.failures / out.valid)


def figure(e, grain, bounds=None, height=180):
    freq = {"Daily": "D", "Weekly": "W-SUN", "Monthly": "M"}[grain]
    dated = e.assign(period=e.service_date.dt.to_period(freq).dt.start_time)
    data = rates(dated, ["period", "criterion"])
    if bounds or not dated.empty:
        first,last=(pd.Timestamp(bounds[0]),pd.Timestamp(bounds[1])) if bounds else (dated.period.min(),dated.period.max())
        periods = pd.period_range(first,last,freq=freq).start_time
        grid = pd.MultiIndex.from_product([periods, CRITERIA], names=["period", "criterion"])
        data = data.set_index(["period", "criterion"]).reindex(grid).reset_index()
    chart = px.line(data, x="period", y="rate", color="criterion", markers=True, color_discrete_sequence=PALETTE,
                    category_orders={"criterion": CRITERIA}, hover_data={"failures": ":.0f", "valid": ":.0f", "rate": ":.1%"},
                    labels={"rate": "Failure rate", "period": "Period start", "criterion": "Criterion"})
    chart.update_traces(connectgaps=False)
    if data.valid.fillna(0).sum()==0:
        chart.add_annotation(text='N/A — no eligible evaluations',x=.5,y=.5,xref='paper',yref='paper',showarrow=False)
        chart.update_yaxes(range=[0,1])
    chart.update_xaxes(title=None,tickfont_size=11);chart.update_yaxes(title=None,tickfont_size=11)
    return chart.update_layout(height=height, margin=dict(l=32,r=8,t=28,b=26), yaxis_tickformat=".0%",font=dict(family='Arial',size=12),paper_bgcolor='white',plot_bgcolor='white',legend_title_text='',
                               legend=dict(orientation="h",x=0,y=1.02,xanchor='left',yanchor='bottom',font_size=11))


def comparison(a, b, labels):
    for field in ['source','version']:
        left_values=set(a[field].dropna());right_values=set(b[field].dropna())
        if len(left_values)>1 or len(right_values)>1 or (left_values and right_values and left_values!=right_values):
            raise ValueError('Comparison requires one matching source and rubric version.')
    left, right = [rates(x, ["agent", "criterion"]).set_index(["agent", "criterion"]) for x in (a,b)]
    shared = left.index.intersection(right.index)
    rows = []
    for criterion in CRITERIA:
        keys = [k for k in shared if k[1] == criterion]
        items = []
        for table in (left,right):
            n = table.loc[keys, "failures"].sum() if keys else 0
            d = table.loc[keys, "valid"].sum() if keys else 0
            items.append((n,d))
        (n1,d1),(n2,d2) = items
        rows.append({"Criterion":criterion, "Matched agents":len(keys),
                     labels[0]:f"{n1/d1:.1%} ({n1}/{d1})" if d1 else "N/A",
                     labels[1]:f"{n2/d2:.1%} ({n2}/{d2})" if d2 else "N/A",
                     "Change (pp)":f"{100*(n2/d2-n1/d1):+.1f}" if d1 and d2 else "N/A"})
    return pd.DataFrame(rows)


def review(scoped, eligible):
    j = scoped.loc[scoped.source.eq("LLM Judge") & scoped.result.isin(["Pass","Fail"])]
    h = scoped.loc[scoped.source.eq("Human") & scoped.result.isin(["Pass","Fail"])]
    key = ["unit_id","agent","criterion","version"]
    paired = j.merge(h, on=key, suffixes=("_judge","_human"), validate="one_to_one")
    paired["agree"] = paired.result_judge.eq(paired.result_human)
    flags = j.loc[j.result.eq("Fail")]
    covered = set(j.unit_id)
    flagged = set(flags.unit_id)
    missing_pair = flags.merge(h[key],on=key,how="left",indicator=True)
    pending = set(missing_pair.loc[missing_pair._merge.eq("left_only"),"unit_id"])
    return [("Judge coverage", len(covered), eligible), ("Judge flagged",len(flagged),len(covered)),
            ("Human-reviewed flags",len(flagged-pending),len(flagged)), ("Pending human review",len(pending),len(flagged)),
            ("Agreement · paired criteria",int(paired.agree.sum()),len(paired)),
            ("Discrepancies · paired criteria",int((~paired.agree).sum()),len(paired))], paired


def metric_dictionary():
    eval_fields = "unit_id, agent, evaluation_date, criterion, version, source, result, revision; question.service_date cohort join"
    unit_fields = "unit_id, service_date, agent, phase, eligible, gap_eligible"
    rows = []
    def add(visual, metric, purpose, definition, numerator, denominator, source, fields, limitation):
        rows.append(dict(Visual=visual,Metric=metric,Purpose=purpose,Definition=definition,Numerator=numerator,
                         Denominator=denominator,Source=source,Fields=fields,Baseline=("Prior comparable period; AIGWC thresholds TBC" if visual==5 else "No approved benchmark / baseline TBC"),
                         Limitations=limitation,Confirmation="Mock only; production fields and AIGWC thresholds TBC"))
    for outcome in OUTCOMES:
        source = "System logs + reviewed classification (TBC)" if outcome != OUTCOMES[1] else "LLM Judge candidate + human validation (TBC)"
        add(1,outcome,"Understand response handling","Illustrative mutually exclusive mock unit label; production mapping TBC",f"Eligible units: {outcome}",
            "Eligible questions",source,unit_fields+", outcome, outcome_source","Guardrail refusals are not counted as knowledge gaps.")
    for metric,n,d in [("Topic demand","All selected question units in topic","Not applicable"),("Knowledge-gap volume","Known-classification eligible units coded as a gap","Not applicable"),
                       ("Knowledge-gap rate","Known-classification eligible units coded as a gap","Eligible units in same topic with known gap classification (outcome filter removed)")]:
        add(2,metric,"Prioritise knowledge coverage","Count or rate at topic grain",n,d,"Question logs + validated gap classifier (TBC)",
            unit_fields+", topic, outcome","Production classifier TBC. Original Beta fixture gap fields unverified: numerator/rate N/A, not zero. Denominator excludes unknown classification; not all topic demand.")
    add(3,"Evidence cases","Audit cases","One row per selected question","Distinct questions","Not applicable","Logs + Judge / Human (TBC)",
        unit_fields+", question, ai_response, topic, outcome, reason, source, review status","Mock text; review status reflects available paired criteria.")
    add(4,"Failure reason volume","Investigate possible causes","Distinct questions per reason and source","Questions with a failed criterion and recorded reason",
        "Not applicable","Judge suggestions / explicit human reason coding (TBC)",eval_fields+", reason","Reasons overlap; human agreement on a failure does not confirm its cause.")
    add(5,"Accuracy / Quality / Safety failure rate","Track improvement or deterioration","SUM failures / SUM valid evaluations; period buckets use question service_date, not ingestion time",
        "Failed current evaluations","Valid Pass or Fail evaluations","Selected Judge or Human (TBC)",eval_fields,
        "Compare shared agents, same version, source and criterion. Changing case mix may affect rates; no causal attribution.")
    for metric,n,d in [
        ("LLM evaluation coverage","Questions with any valid Judge evaluation","Eligible questions"),
        ("LLM flagged rate","Questions with any valid failed Judge criterion","Questions with any valid Judge evaluation"),
        ("Human-reviewed flagged cases","Flagged questions with human decisions for every flagged criterion","Flagged questions"),
        ("Pending human review","Flagged questions with any flagged criterion lacking human decision","Flagged questions"),
        ("Agreement · paired criteria","Paired criteria with equal decisions","Valid paired criteria"),
        ("Judge–human discrepancy","Paired criteria with different decisions","Valid paired criteria")]:
        add(6,metric,"Track review coverage and consistency","Case or matched criterion count and rate",n,d,"Judge + sampled Human (TBC)",
            eval_fields,"Pair by unit, agent, version and criterion; human sample does not represent all cases.")
    return pd.DataFrame(rows)



def legacy_fixture():
    """Retain original fictional Beta question/response and independent decisions.

    Assessment dates were not provided: using questionDate is explicitly synthetic.
    Unverified fallback/candidate fields never become confirmed knowledge gaps.
    """
    from src.report_model import beta_sources
    q, original = beta_sources();units=[];evals=[]
    for r in q.to_dict('records'):
        outcome='Answered' if r['finalResponseOutcome'] in ['Direct answer','Answer with conditions'] else 'Intentional guardrail refusal' if r['finalResponseOutcome']=='Safe refusal' and not r['handlingDefect'] else 'Other / Unclassified'
        units.append(dict(unit_id=r['questionId'],conversation_id=r['conversationId'],service_date=pd.Timestamp(r['questionDate']),agent=r['agentAttribution'],phase='Beta '+r['betaRound'],environment='Beta',beta_round=r['betaRound'],topic=r['topic'],question=r['parentQuestion'],ai_response=r['aiResponse'],outcome=outcome,raw_outcome=r['finalResponseOutcome'],eligible=True,gap_eligible=False,outcome_source='Original synthetic taxonomy; knowledge-gap determination unverified',criteria_version='judge-v2',cause_tags='; '.join(r['syntheticFailureDrivers']),record_origin='Original synthetic Beta fixture; assessment dates illustrative'))
    lookup={u['unit_id']:u for u in units}
    for r in original.to_dict('records'):
        u=lookup[r['questionId']]
        for field,source in [('judgeVerdict','LLM Judge'),('humanVerdict','Human'),('leadVerdict','Lead')]:
            raw=str(r[field]);result='Fail' if raw.startswith('Fail') else raw if raw in ['Pass','N/A','Missing'] else 'Not Reviewed'
            evals.append(dict(unit_id=u['unit_id'],agent=u['agent'],criterion=r['dimension'],version=r['assessmentVersion'],evaluation_date=u['service_date'],revision=r['assessmentSequence'],source=source,result=result,raw_result=raw,reason='; '.join(r['failureReasons']) if source=='LLM Judge' and result=='Fail' else '',evaluation_id=r['evaluationId']+'|'+source))
    return pd.DataFrame(units),pd.DataFrame(evals)


def validate(units,evaluations):
    u=units.copy();e=evaluations.copy()
    u['service_date']=pd.to_datetime(u.service_date);e['evaluation_date']=pd.to_datetime(e.evaluation_date);e['revision']=pd.to_numeric(e.revision)
    u['outcome']=u.outcome.where(u.outcome.isin(OUTCOMES),OUTCOMES[-1])
    for field in ['eligible','gap_eligible']:
        if not u[field].isin([True,False]).all():raise ValueError(field+' must be boolean')
    u['gap_eligible']=u.gap_eligible & u.outcome.ne(OUTCOMES[-1])
    u=u.drop_duplicates();e=e.drop_duplicates()
    if u.unit_id.duplicated().any():raise ValueError('Conflicting unit rows; stable question IDs must be unique.')
    if not e.unit_id.isin(u.unit_id).all():raise ValueError('Unknown evaluation unit.')
    if not e.agent.eq(e.unit_id.map(u.set_index('unit_id').agent)).all():raise ValueError('Agent does not match question assignment.')
    if not e.criterion.isin(CRITERIA).all():raise ValueError('Unknown criterion.')
    if not e.source.isin(['LLM Judge','Human','Lead']).all():raise ValueError('Unknown evaluation source.')
    if not e.result.isin(['Pass','Fail','N/A','Missing','Not Reviewed']).all():raise ValueError('Unsupported evaluation verdict.')
    e['revision']=pd.to_numeric(e.revision)
    if e.revision.isna().any() or e.revision.lt(1).any() or e.revision.mod(1).ne(0).any():raise ValueError('Revision must be a positive integer.')
    if e.evaluation_id.duplicated().any():raise ValueError('Evaluation IDs must uniquely identify a recorded revision.')
    e['evaluation_date']=pd.to_datetime(e.evaluation_date);u['service_date']=pd.to_datetime(u.service_date)
    if e.evaluation_date.isna().any() or u.service_date.isna().any():raise ValueError('Missing date.')
    if e.evaluation_date.lt(e.unit_id.map(u.set_index('unit_id').service_date)).any():raise ValueError('Evaluation predates question.')
    if e.duplicated(FACT_KEY+['evaluation_date','revision']).any():raise ValueError('Conflicting evaluation revisions.')
    return u,e


def mock_data():
    u,e=generated_data();lu,le=legacy_fixture()
    u=pd.concat([u,lu],ignore_index=True);e=pd.concat([e,le],ignore_index=True)
    for var,table in [('ANSWERABILITY_MOCK_UNITS',u),('ANSWERABILITY_MOCK_EVALUATIONS',e)]:
        if path:=os.environ.get(var):
            extra=pd.read_csv(Path(path),keep_default_na=False)
            if set(extra.columns)!=set(table.columns) or not extra.unit_id.str.startswith('MOCK-').all():raise ValueError('Append interface requires exact synthetic schema and MOCK- IDs.')
            if var.endswith('UNITS'):
                if not extra.question.str.startswith(('Mock scenario','SYNTHETIC')).all() or not extra.ai_response.str.startswith('SYNTHETIC').all():raise ValueError('Only explicitly synthetic fixtures can be appended.')
                for field in ['eligible','gap_eligible']:
                    extra[field]=extra[field].astype(str).str.lower().map({'true':True,'false':False})
                    if extra[field].isna().any():raise ValueError(field+' must be True or False')
                u=pd.concat([u,extra],ignore_index=True)
            else:e=pd.concat([e,extra],ignore_index=True)
    return validate(u,e)


def default_bounds(units,evaluations=None):
    last=max(units.service_date.max(),evaluations.evaluation_date.max()) if evaluations is not None and len(evaluations) else units.service_date.max()
    end=last.date();start=max(units.service_date.min().date(),(pd.Timestamp(end)-pd.DateOffset(months=3)+pd.Timedelta(days=1)).date())
    return start,end


def select_data(units,evaluations,bounds,version,phase='All',agent='All'):
    eligible_version=units.criteria_version.eq(version)|units.unit_id.isin(evaluations.loc[evaluations.version.eq(version),'unit_id'])
    base=units.loc[eligible_version]
    if phase!='All':base=base.loc[base.phase.eq(phase)]
    if agent!='All':base=base.loc[base.agent.eq(agent)]
    cohort=window(base,bounds)
    assessments=current(evaluations,bounds[1],version).merge(cohort,on=['unit_id','agent'],validate='many_to_one')
    return cohort,assessments.loc[assessments.eligible].copy()


def topic_gaps(cohort):
    t=cohort.assign(gap_valid=cohort.eligible&cohort.gap_eligible,gap=cohort.eligible&cohort.gap_eligible&cohort.outcome.eq(OUTCOMES[1])).groupby('topic').agg(Questions=('unit_id','size'),Eligible=('gap_valid','sum'),Gaps=('gap','sum')).reset_index()
    t['Gap rate']=t.Gaps/t.Eligible.replace(0,float('nan'))
    t['Gaps']=t.Gaps.where(t.Eligible.gt(0))
    return t.sort_values(['Gaps','Questions'],ascending=False).reset_index(drop=True)


def reasons(assessments,source):
    failed=assessments.loc[assessments.source.eq(source)&assessments.result.eq('Fail')].copy()
    failed['reason']=failed.reason.where(failed.reason.ne(''),'Unclassified / not supplied').str.split(';')
    failed=failed.explode('reason');failed['reason']=failed.reason.str.strip()
    return failed.groupby('reason').unit_id.nunique().rename('Questions').reset_index().sort_values('Questions',ascending=False)


def pending_ids(scoped):
    key=['unit_id','agent','criterion','version']
    j=scoped.loc[scoped.source.eq('LLM Judge')&scoped.result.eq('Fail'),key]
    h=scoped.loc[scoped.source.eq('Human')&scoped.result.isin(['Pass','Fail']),key]
    match=j.merge(h,on=key,how='left',indicator=True)
    return set(match.loc[match._merge.eq('left_only'),'unit_id'])


def evidence(cohort,assessments):
    out=cohort.copy();pending=pending_ids(assessments)
    judge=assessments.loc[assessments.source.eq('LLM Judge')&assessments.result.isin(['Pass','Fail'])]
    flagged=set(judge.loc[judge.result.eq('Fail'),'unit_id']);evaluated=set(judge.unit_id)
    tags=assessments.loc[assessments.result.eq('Fail')&assessments.reason.ne('')].copy()
    tags['tag']=tags.source+': '+tags.reason
    out['Failure reason']=out.unit_id.map(tags.groupby('unit_id').tag.agg(lambda x:'; '.join(sorted(set(x)))).to_dict()).fillna('Not supplied')
    out['Evaluation source']=out.unit_id.map(assessments.loc[assessments.result.isin(['Pass','Fail'])].groupby('unit_id').source.agg(lambda x:', '.join(sorted(set(x)))).to_dict()).fillna('Not evaluated')
    human_findings=set(assessments.loc[assessments.source.eq('Human')&assessments.result.eq('Fail'),'unit_id'])
    out['Review status']=out.unit_id.map(lambda key:'Human failure finding; no Judge flag' if key in human_findings and key not in flagged else 'Pending human review' if key in pending else 'Flag criteria human-reviewed' if key in flagged else 'No Judge flag' if key in evaluated else 'Not Judge-evaluated')
    for source in ['LLM Judge','Human','Lead']:
        a=assessments.loc[assessments.source.eq(source)].copy();a['decision']=a.criterion+': '+a.raw_result
        out[source+' results']=out.unit_id.map(a.groupby('unit_id').decision.agg('; '.join).to_dict()).fillna('Not supplied')
    out['Cause confirmation']='Not inferred from agreement; explicit human reason codes required'
    out['Final review status']='No final adjudication supplied'
    out['Evaluation dates']=out.unit_id.map(assessments.groupby('unit_id').evaluation_date.agg(lambda v:', '.join(sorted(set(v.dt.strftime('%Y-%m-%d'))))).to_dict()).fillna('Not supplied')
    return out.rename(columns={'unit_id':'Case ID','question':'Parent Question','ai_response':'AI Response','service_date':'Date','topic':'Topic','agent':'Agent','outcome':'Response outcome','conversation_id':'Conversation ID'})
