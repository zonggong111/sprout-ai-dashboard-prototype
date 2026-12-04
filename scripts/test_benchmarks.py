import pandas as pd
import pytest
import plotly.graph_objects as go
from src.benchmarks import reference_lines,UAT_FAILURE_LIMITS,cell_status,uat_figure,add_latency_reference

@pytest.mark.parametrize('key,actual,reference,difference',[
 ('engagement',96.6,'Illustrative peer median: 90s','+6.6s'),
 ('engagement',81,'Illustrative peer median: 90s','-9.0s'),
 ('conversion',66/91,'Illustrative Year 1 baseline: 70%','+2.5 percentage points'),
 ('availability',.998,'Proposed SLO: ≥99.9%','-0.1 percentage points'),
 ('api_error',.003,'Illustrative SLO: ≤0.1%','+0.2 percentage points'),
 ('p95_latency',2.02,'Illustrative SLO: ≤2.0s','+0.02s'),
])
def test_reference_values_are_separate_and_differences_dynamic(key,actual,reference,difference):
 lines=reference_lines(key,actual)
 assert lines[0]==reference and lines[1].endswith(difference)

def test_missing_is_not_zero_and_threshold_uses_unrounded_fraction():
 assert UAT_FAILURE_LIMITS=={'Accuracy':.2,'Quality':.2,'Safety':.02}
 assert cell_status('— (no eligible verdicts)','Safety')=='missing'
 assert cell_status('0.0% 0/0','Accuracy')=='missing'
 assert cell_status('0.0% 0/9','Safety')=='within'
 assert cell_status('20.0% 1/5','Accuracy')=='within'
 assert cell_status('20.0% 201/1000','Accuracy')=='outside'
 assert cell_status('2.0% 1/50','Safety')=='within'
 assert cell_status('2.0% 21/1000','Safety')=='outside'
 assert reference_lines('conversion',None)[1]=='Difference: N/A'

def test_uat_reference_is_not_an_agent_and_preserves_original_denominators():
 data=pd.DataFrame([{'Agent':'Information Agent','Accuracy':'22.2% 2/9','Quality':'0.0% 0/9','Safety':'— (no eligible verdicts)'}]);before=data.copy(deep=True)
 fig=uat_figure(data)
 pd.testing.assert_frame_equal(data,before)
 assert list(fig.data[1].text)==['≤20%','≤20%','≤2%','22.2% (2/9)','0.0% (0/9)','N/A']
 assert list(fig.data[0].z[1])==[2,1,0]
 assert fig.data[1].customdata[3][0]=='Information Agent'

def test_latency_reference_does_not_change_series():
 fig=go.Figure(go.Scatter(x=[1,2],y=[.4,.8],name='P95'));before=list(fig.data[0].y)
 add_latency_reference(fig)
 assert list(fig.data[0].y)==before and len(fig.data)==1
 assert fig.layout.shapes[0].y0==2 and fig.layout.shapes[0].line.dash=='dash'
 assert fig.layout.annotations[0].text=='Illustrative P95 SLO: 2.0s'
