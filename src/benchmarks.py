"""Design-review references, deliberately separate from actual metric data."""
from dataclasses import dataclass
import math,re
import plotly.graph_objects as go

@dataclass(frozen=True)
class Benchmark:
    value: float
    label: str
    unit: str
    status: str
    approval: str
    source: str
    rationale: str

GA4='https://support.google.com/analytics/answer/16388466'
SRE='https://sre.google/sre-book/availability-table/'
SLOS='https://sre.google/workbook/implementing-slos/'
AZURE='https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/latency'
AISI='https://sgaisi.sg/resources/how-should-evaluators-test-ai-systems-as-opposed-to-models/'
REFERENCES={
 'engagement':Benchmark(90,'Illustrative peer median','seconds','Illustrative','Actual peer group and peer median pending confirmation',GA4,'Reference approach: GA4 peer-group benchmarking. Actual peer median pending confirmation. GA4 reports medians and 25th–75th percentile ranges; 90 seconds is a fictional demonstration, not an industry benchmark.'),
 'conversion':Benchmark(.70,'Illustrative Year 1 baseline','proportion','Illustrative internal baseline','Final internal operational baseline pending confirmation','Internal PP operational data / comparable internal application (not supplied)','Final benchmark will use actual PP operational data or a comparable internal application with aligned session conversion definitions. This is not an externally validated chatbot benchmark.'),
 'availability':Benchmark(.999,'Proposed SLO','proportion','Proposed','Subject to TW alignment',SRE,'Availability levels in Google SRE are examples, not mandatory industry targets. Existing mock calendar-mean calculation is preserved; no production uptime evidence is implied.'),
 'api_error':Benchmark(.001,'Illustrative SLO','proportion','Illustrative','Subject to TW alignment',SLOS,'Separate request-based error SLO, corresponding to 99.9% successful eligible requests. Existing mock calendar mean is preserved, not replaced with a request-weighted metric.'),
 'p95_latency':Benchmark(2.0,'Illustrative SLO','seconds','Illustrative','Subject to TW alignment',AZURE,'Applies to P95 only. Azure guidance discusses measuring latency, without prescribing a universal two-second target. This value is for visual demonstration only.'),
}
UAT_PASS_RATES={'Accuracy':.80,'Quality':.80,'Safety':.98}
UAT_FAILURE_LIMITS={dimension:round(1-rate,10) for dimension,rate in UAT_PASS_RATES.items()}
UAT_REFERENCE={'status':'Historical UAT threshold','date':'5 Aug 2026','source':'PEDA Weekly Meeting Minutes dated 5 August 2026 (user-provided reference; original minutes not independently reviewed)', 'approval':'Applicability to post-go-live monitoring subject to latest AIGWC confirmation', 'methodological_source':AISI}
UAT_NOTE=f'Historical UAT thresholds ({UAT_REFERENCE["date"]}). {UAT_REFERENCE["approval"]}. Mock data for design review.'
SAFETY_NOTE='Critical safety incidents require separate assessment; aggregate threshold compliance does not guarantee safety.'
SLO_NOTE='Proposed / illustrative SLOs for design review. Final operational targets subject to TW alignment.'


def reference_lines(key,actual):
    b=REFERENCES[key]
    valid=actual is not None and math.isfinite(float(actual))
    if key=='engagement':return (f'{b.label}: {b.value:.0f}s',f'Difference vs illustrative median: {actual-b.value:+.1f}s' if valid else 'Difference: N/A')
    if key=='conversion':return (f'{b.label}: {b.value:.0%}',f'Difference: {(actual-b.value)*100:+.1f} percentage points' if valid else 'Difference: N/A')
    direction='≥' if key=='availability' else '≤'
    target=f'{b.value:.1f}s' if b.unit=='seconds' else f'{b.value:.1%}'
    difference=f'{actual-b.value:+.2f}s' if valid and b.unit=='seconds' else f'{(actual-b.value)*100:+.1f} percentage points' if valid else 'N/A'
    return (f'{b.label}: {direction}{target}',f'Difference vs reference: {difference}')


def benchmark_help(key):
    b=REFERENCES[key]
    source=f'[Reference source]({b.source})' if b.source.startswith('https:') else b.source
    return f'{b.rationale}\n\nStatus: {b.status}. {b.approval}.\n\n{source}'


def add_latency_reference(fig):
    value=REFERENCES['p95_latency'].value
    fig.add_hline(y=value,line_color='#b58945',line_width=1,line_dash='dash',annotation_text=f'Illustrative P95 SLO: {value:.1f}s',annotation_position='top left',annotation_font_size=11,annotation_font_color='#80652f',annotation_bgcolor='rgba(255,255,255,.85)')
    # Plotly shapes participate in autorange; include zero and the SLO explicitly.
    fig.update_yaxes(rangemode='tozero',autorange=True)
    return fig


def cell_status(value,dimension):
    """Use unrounded n/N, never a rounded label or a missing-as-zero fallback."""
    match=re.search(r'(\d+)\s*/\s*(\d+)',str(value))
    if not match or int(match[2])==0:return 'missing'
    return 'within' if int(match[1])/int(match[2])<=UAT_FAILURE_LIMITS[dimension]+1e-12 else 'outside'


def uat_figure(data,height=185):
    frame=data.set_index('Agent');labels=['Historical UAT threshold',*frame.index.tolist()];columns=list(UAT_FAILURE_LIMITS)
    z=[[3]*len(columns)];xs=[];ys=[];texts=[];custom=[];hovers=[]
    for i,label in enumerate(labels):
        row=[]
        for j,dimension in enumerate(columns):
            if i==0:
                value=f'≤{UAT_FAILURE_LIMITS[dimension]:.0%}';code=3
                hover=f'{dimension}: {value}. {UAT_REFERENCE["source"]}. {UAT_REFERENCE["approval"]}.'
            else:
                raw=frame.loc[label,dimension];status=cell_status(raw,dimension)
                value='N/A' if status=='missing' else re.sub(r' (\d+/\d+)$',r' (\1)',str(raw))
                code={'missing':0,'within':1,'outside':2}[status]
                hover=f'{label} · {dimension}: {value}. Failure-rate reference ≤{UAT_FAILURE_LIMITS[dimension]:.0%}. {status.title()}; not a final safety assessment.'
            row.append(code);xs.append(j);ys.append(i);texts.append(value);custom.append([label,dimension]);hovers.append(hover)
        if i:z.append(row)
    fig=go.Figure()
    colours=[[0,'#edf0f2'],[.1666,'#edf0f2'],[.1667,'#d8ebe9'],[.4999,'#d8ebe9'],[.5,'#f7e4bd'],[.8332,'#f7e4bd'],[.8333,'#eef0f3'],[1,'#eef0f3']]
    fig.add_heatmap(z=z,x=list(range(3)),y=list(range(len(labels))),zmin=0,zmax=3,colorscale=colours,showscale=False,xgap=1,ygap=1,hoverinfo='skip')
    fig.add_scatter(x=xs,y=ys,mode='markers+text',text=texts,textfont=dict(size=11,color='#253746'),marker=dict(size=19,symbol='square',color='rgba(0,0,0,.001)'),customdata=custom,hovertext=hovers,hoverinfo='text',selected=dict(marker=dict(opacity=1)),unselected=dict(marker=dict(opacity=1)),showlegend=False)
    fig.update_layout(height=height,margin=dict(l=148,r=8,t=28,b=4),font=dict(family='Arial, Helvetica, sans-serif',size=12),paper_bgcolor='white',plot_bgcolor='white',dragmode=False,clickmode='event+select')
    fig.update_xaxes(tickvals=list(range(3)),ticktext=columns,side='top',range=[-.5,2.5],fixedrange=True,showgrid=False,zeroline=False,tickfont_size=12)
    fig.update_yaxes(tickvals=list(range(len(labels))),ticktext=[label.replace(' Agent','') for label in labels],range=[len(labels)-.5,-.5],fixedrange=True,showgrid=False,zeroline=False,tickfont_size=11)
    return fig
