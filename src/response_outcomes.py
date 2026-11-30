"""Presentation-only formatting for the Beta answerability 100% stacked bar."""
import plotly.graph_objects as go

# Preserve the previous actual left-to-right stack order, with explicit colors.
OUTCOMES = (
    ('Answer with conditions', 'Conditional', '#167c80'),
    ('Direct answer', 'Direct', '#507f9e'),
    ('Fallback', 'Fallback', '#b77138'),
    ('Safe refusal', 'Refusal', '#756499'),
    ('Unable to answer', 'Unable', '#a95654'),
)

def response_outcome_figure(cases):
    counts=cases['finalResponseOutcome'].value_counts(dropna=False)
    unknown=set(counts.index)-{field for field,_,_ in OUTCOMES}
    if unknown:raise ValueError(f'Unmapped response outcome: {unknown}')
    total=len(cases)
    fig=go.Figure()
    for rank,(outcome,label,color) in enumerate(OUTCOMES):
        count=int(counts.get(outcome,0));share=count/total if total else 0
        percentage=f'{share:.1%}'.replace('.0%','%') if share>=.12 else ''
        fig.add_bar(x=[share],y=['Responses'],orientation='h',name=label,
            marker=dict(color=color,line_width=0),width=.72,legendrank=rank,
            customdata=[[outcome,count,total]],text=[percentage],textposition='inside',
            insidetextanchor='middle',textfont=dict(size=12,color='#111111' if label=='Fallback' else 'white'),
            hovertemplate=outcome+'<br>%{x:.1%} (%{customdata[1]}/%{customdata[2]} questions)<extra></extra>')
    fig.update_layout(height=145,autosize=True,barmode='stack',dragmode=False,
        clickmode='event+select',font=dict(family='Arial, Helvetica, sans-serif',size=13,color='#253746'),
        paper_bgcolor='white',plot_bgcolor='white',
        margin=dict(l=12,r=18,t=49,b=27),
        legend=dict(orientation='h',traceorder='normal',x=0,y=1.06,yanchor='bottom',
            entrywidth=1/3,entrywidthmode='fraction',font_size=12,itemsizing='constant',
            itemclick=False,itemdoubleclick=False,tracegroupgap=0),
        uniformtext=dict(minsize=12,mode='hide'),showlegend=True)
    fig.update_xaxes(range=[0,1],tickvals=[0,.25,.5,.75,1],tickformat='.0%',
                     title=None,showgrid=False,zeroline=False,fixedrange=True,tickfont_size=11)
    fig.update_yaxes(range=[-.5,.5],title=None,showticklabels=False,showgrid=False,
                     zeroline=False,fixedrange=True)
    return fig
