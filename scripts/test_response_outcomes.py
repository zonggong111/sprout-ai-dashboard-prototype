"""Formatting and unchanged row-count/customdata semantics of one chart."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.report_model import beta_sources
from src.response_outcomes import response_outcome_figure,OUTCOMES

def test_explicit_trace_legend_order_and_colors():
 q,_=beta_sources();fig=response_outcome_figure(q)
 assert [t.name for t in fig.data]==[label for _,label,_ in OUTCOMES]
 assert [t.marker.color for t in fig.data]==[color for _,_,color in OUTCOMES]
 assert fig.layout.legend.traceorder=='normal'
 assert fig.layout.legend.entrywidthmode=='fraction' and fig.layout.legend.entrywidth==1/3
 assert fig.layout.barmode=='stack' and fig.layout.height==145

def test_counts_and_callback_raw_keys_preserved_for_all_filters():
 q,_=beta_sources()
 for data in [q,q.iloc[:0],*[q.loc[q.topic.eq(t)]for t in q.topic.unique()],*[q.loc[q.finalResponseOutcome.eq(o)]for o,_,_ in OUTCOMES]]:
  fig=response_outcome_figure(data)
  assert len(fig.data)==5
  for trace,(raw,_,_) in zip(fig.data,OUTCOMES):
   n=int(data.finalResponseOutcome.eq(raw).sum());share=n/len(data)if len(data)else 0
   assert trace.customdata[0]==[raw,n,len(data)] and trace.x[0]==share
  assert abs(sum(t.x[0]for t in fig.data)-(1 if len(data)else 0))<1e-12

def test_small_segments_have_hover_but_no_overlapping_text():
 q,_=beta_sources();fig=response_outcome_figure(q)
 for trace in fig.data:
  assert trace.width==.72 and trace.textposition=='inside'
  assert bool(trace.text[0])==(trace.x[0]>=.12)
  assert 'customdata[1]'in trace.hovertemplate and 'customdata[2]'in trace.hovertemplate
 assert fig.layout.uniformtext.mode=='hide' and fig.layout.uniformtext.minsize==12
