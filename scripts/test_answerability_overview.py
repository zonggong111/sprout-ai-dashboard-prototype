from src.report_model import beta_sources,case_facts,beta_kpis,dimension_matrix
from src.answerability_overview import analyses,evidence_data

def test_overview_denominators_and_independent_review():
 q,e=beta_sources();facts=case_facts(q,e);k=beta_kpis(facts)
 assert (k['questions'],k['evaluated'],k['fallback'],k['failed'],k['reviewed'])==(40,39,7,14,4)
 assert k['human']==4 and k['lead']==0
 matrix=dimension_matrix(facts,e).set_index('Agent')
 assert matrix.loc['Orchestrator Agent','Accuracy']=='0.0% 0/3'
 assert matrix.loc['Orchestrator Agent','Quality']=='0.0% 0/4'

def test_only_documented_cause_tags_and_valid_case_relationships():
 q,e=beta_sources();facts=case_facts(q,e);drivers,handling=analyses(facts)
 for r in drivers.itertuples():
  case=facts.set_index('questionId').loc[r.questionId]
  assert r.Reason in case.syntheticFailureDrivers or (not case.syntheticFailureDrivers and r.Reason=='Unclassified (no tag)')
  assert (case.eligible and case.judgeAnyFail) or case.humanConfirmed or case.leadConfirmed
 for r in handling.itertuples():
  case=facts.set_index('questionId').loc[r.questionId]
  assert case.handlingDefect if r.Reason=='Documented handling defect' else case.fallbackTriggered and r.Reason==case.fallbackReasonProposed
 assert drivers.questionId.nunique()==15
 assert 'Unclassified (no tag)' in set(drivers.Reason)

def test_full_evidence_preserves_original_text_and_no_final_adjudication_invented():
 q,e=beta_sources();facts=case_facts(q,e);data=evidence_data(facts)
 assert data['Parent Question'].tolist()==q.parentQuestion.tolist()
 assert data['AI Response'].tolist()==q.aiResponse.tolist()
 assert data['Final review status'].str.startswith('No final adjudication').all()
 assert set(data['Case ID'])==set(q.questionId)
