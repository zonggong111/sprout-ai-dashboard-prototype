import dataclasses
import pandas as pd
import plotly.graph_objects as go
import pytest
from src.benchmarks import (reference_lines,reference_markup,difference_colour,agent_benchmark_figure,
 add_latency_reference,add_reach_reference,bullet_figure,REFERENCES,RESEARCH,benchmark_table,ratio,ORANGE,RED,GREEN,NEUTRAL)

@pytest.mark.parametrize('key,actual,expected',[
 ('engagement',96.6,'Difference: +6.6s'),('conversion',66/91,'+2.5 pp vs reference'),
 ('negative',6/32,'3.8 pp above reference'),('availability',.998,'0.1 pp below reference'),
 ('api_error',.003,'0.2 pp above reference'),('p95_latency',2.02,'0.02s above reference')])
def test_dynamic_comparisons_preserve_units(key,actual,expected):assert reference_lines(key,actual)[1]==expected

def test_external_comparisons_are_neutral_and_zero_is_not_pass():
 assert reference_lines('returning',(30,47))[0]=='Returning user share: 63.8% (30/47)'
 assert 'External context' in reference_lines('returning',(30,47))[1]
 assert difference_colour('returning',(30,47))==NEUTRAL
 assert difference_colour('engagement',96.6)==NEUTRAL
 assert difference_colour('messages_depth',1.76)==NEUTRAL
 assert difference_colour('negative',6/32)==RED
 assert difference_colour('negative',.1)==GREEN
 assert difference_colour('conversion',66/91)==GREEN
 assert reference_lines('negative',None)[1]=='Difference: N/A'
 assert reference_lines('returning',(0,0))[0].endswith('N/A')
 assert ratio(6,22+6)==pytest.approx(.214285714) and ratio(0,0) is None
 assert len(bullet_figure('negative',None).data)==1


def test_references_have_complete_metadata_and_no_approved_agent_thresholds():
 required={'metric_id','value','unit','benchmark_type','source_name','publication_year','source_url','comparison_direction','applicable_period','metric_definition','comparability_limitation','approval_status','display_label','verification_status'}
 for b in [*REFERENCES.values(),*RESEARCH.values()]:assert required<=set(dataclasses.asdict(b))
 for key in ['agent_accuracy','agent_quality','agent_safety']:
  assert RESEARCH[key].value is None and RESEARCH[key].benchmark_type=='Pending AIGWC confirmation'
 assert RESEARCH['malaysia'].value==14/127
 assert RESEARCH['rosie'].value==5831/(13008+5831)
 assert RESEARCH['osteo'].value==10/389
 assert 'not a health standard' not in RESEARCH['jmir'].display_label # no misleading numeric target
 assert 'not its source' in REFERENCES['reach'].comparability_limitation
 assert RESEARCH['jacaranda'].details['clinical_safety_pass_score']==4
 assert 'clinical safety' in RESEARCH['jacaranda'].comparability_limitation
 assert 'unconfirmed' in REFERENCES['messages_depth'].comparability_limitation
 table=benchmark_table().set_index('Metric')
 assert '90s' in table.loc['PP-ENGAGEMENT','Proposed benchmark']
 assert '44%' in table.loc['PP-RETURNING-SHARE','External reference']
 assert '3.02' in table.loc['SU-MESSAGES-DEPTH','External reference']
 assert len(table)==len(REFERENCES)+len(RESEARCH)


def test_pending_agent_row_keeps_rates_and_missing_separate():
 data=pd.DataFrame([{'Agent':'Information Agent','Accuracy':'22.2% 2/9','Quality':'0.0% 0/9','Safety':'— (no eligible verdicts)'}]);before=data.copy(deep=True)
 fig=agent_benchmark_figure(data);pd.testing.assert_frame_equal(data,before)
 assert list(fig.data[2].text)==['<b>TBC</b>']*3+['22.2% (2/9)','0.0% (0/9)','N/A']
 assert fig.data[0].z[1][0]==2/9 and fig.data[0].z[1][1]==0 and fig.data[0].z[1][2] is None
 assert fig.data[1].z[1][2]==1
 assert fig.data[2].customdata[3][0]=='Information Agent'
 assert 'threshold' not in ' '.join(fig.data[2].hovertext).lower()


def test_exact_numeric_reference_lines_and_weekly_only_scope():
 original=go.Figure(go.Scatter(x=[1,2],y=[.4,.8],name='P95'));before=list(original.data[0].y)
 add_latency_reference(original)
 assert list(original.data[0].y)==before and len(original.data)==1
 assert original.layout.shapes[0].y0==2 and original.layout.shapes[0].line.width==3 and original.layout.shapes[0].line.color==ORANGE
 for grain in ['Week','Day','Month']:
  f=go.Figure(go.Scatter(x=[1,2],y=[10,13],name='Unique users'));add_reach_reference(f,grain)
  assert len(f.layout.shapes)==(1 if grain=='Week' else 0)
  if grain=='Week':assert f.layout.shapes[0].y0==15 and f.layout.shapes[0].line.width==3
 assert bullet_figure('conversion',66/91).layout.shapes[0].x0==.70
 assert bullet_figure('negative',6/32).layout.shapes[0].x0==.15
