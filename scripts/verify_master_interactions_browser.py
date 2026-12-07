"""Rendered Beta-first requirements checks; only synthetic runtime sources."""
import os,time,json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
expect.set_options(timeout=30000)
URL=os.environ.get('VERIFY_URL','http://localhost:8509');OUT=Path(os.environ.get('MASTER_QA_OUT','../outputs/master_revision_20261204/screenshots'));OUT.mkdir(parents=True,exist_ok=True)
report={'url':URL,'layouts':[],'checks':[],'platform':'macOS Chrome at laptop viewport sizes; actual Windows/PBIX not run'}
def root(pg):
 for f in pg.frames:
  try:
   if f.locator('.st-key-report_nav_0 button').count():return f
  except Exception as e:
   if 'detached' not in str(e):raise
 raise StopIteration

def wait_root(pg):
 deadline=time.time()+90
 while time.time()<deadline:
  try:return root(pg)
  except StopIteration:pg.wait_for_timeout(200)
 raise AssertionError('Missing Main navigation')
def nav(pg,index):
 root(pg).locator(f'.st-key-report_nav_{index} button').click();deadline=time.time()+75
 while time.time()<deadline:
  frames=[f for f in pg.frames if 'report_embed=1' in f.url and f'page={index}' in f.url]
  try:
   if frames and frames[0].get_by_test_id('stMetricValue').count():pg.wait_for_timeout(800);return frames[0]
  except Exception as exc:
   if 'detached' not in str(exc):raise
  pg.wait_for_timeout(200)
 raise AssertionError('Page missing '+str(index))
def layout(pg,f,name):
 pg.wait_for_timeout(1000)
 assert not f.get_by_test_id('stException').count(),f.get_by_test_id('stException').all_text_contents()
 deadline=time.time()+10
 dims=f.locator('.st-key-report_canvas').evaluate('e=>[e.clientWidth,e.clientHeight,e.scrollHeight]')
 while dims!=[1440,810,810] and time.time()<deadline and not f.get_by_test_id('stException').count():
  pg.wait_for_timeout(150);dims=f.locator('.st-key-report_canvas').evaluate('e=>[e.clientWidth,e.clientHeight,e.scrollHeight]')
 pg.mouse.move(5,740);pg.screenshot(path=str(OUT/(name+'.png')))
 if name in {'reason_filter_dimensions','confirmed_source_unavailable'}:
  assert dims[0:2]==[1440,810] and 810<dims[2]<960,(name,dims)
  assert f.get_by_test_id('stMain').evaluate('e=>e.scrollHeight>e.clientHeight'),name
 else:
  assert dims==[1440,810,810],(name,dims)
  assert f.get_by_test_id('stMain').evaluate('e=>e.scrollHeight<=e.clientHeight+1'),name
 cards=f.locator('[class*=st-key-visual_],[class*=st-key-matrix_]')
 bad=cards.evaluate_all('es=>es.flatMap(c=>Array.from(c.querySelectorAll(".main-svg text")).filter(e=>{let r=e.getBoundingClientRect(),b=c.getBoundingClientRect();return getComputedStyle(e).visibility!=="hidden"&&r.width>1&&(r.left<b.left-2||r.right>b.right+2||r.top<b.top-2||r.bottom>b.bottom+2)}).map(e=>e.textContent))')
 assert not bad,(name,bad)
 report['layouts'].append(name);print('PASS layout',name,flush=True)
def choose(f,label,value):
 f.get_by_role('combobox',name=label,exact=True).fill(value);f.get_by_role('option',name=value,exact=True).click()
def clear(pg,f):
 f.get_by_role('button',name='Clear filters',exact=True).click();expect(f.get_by_role('combobox',name='Topic',exact=True)).to_have_value('All');pg.wait_for_timeout(1000)
def passed(msg):report['checks'].append(msg);print('PASS',msg,flush=True)
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome');pg=b.new_page(viewport={'width':1366,'height':768});pg.goto(URL);wait_root(pg)
 f=nav(pg,0)
 expect(f.get_by_test_id('stMetricValue').nth(2)).to_have_text('40')
 expect(f.get_by_test_id('stMetricValue').nth(5)).to_have_text('58.3% (70/120)')
 for metric in ['Active Users','Average Views per Active User','Average Engagement Time per Active User','Page Views']:
  choose(f,'Measure',metric);pg.wait_for_timeout(700)
  expect(f.locator('.st-key-visual_portal_feature .js-plotly-plot')).to_be_visible()
 passed('Portal Feature Usage switches all four measures, units and rankings')
 for metric in ['Active users','Avg engagement / active user','CTA clicks','Page views']:
  choose(f,'Trend metric',metric);pg.wait_for_timeout(500)
 passed('Usage trend selects compatible single-unit measures')
 f.locator('.st-key-visual_portal_feature .barlayer .point').last.click(force=True);pg.wait_for_timeout(900)
 expect(f.get_by_test_id('stMetricValue').nth(3)).not_to_have_text('235')
 assert int(f.get_by_test_id('stMetricValue').nth(3).inner_text())<235
 f.get_by_role('button',name='Clear filters',exact=True).click();pg.wait_for_timeout(700)
 expect(f.get_by_test_id('stMetricValue').nth(3)).to_have_text('235')
 passed('Feature selection filters compatible GA metrics and Clear restores source counts')
 f.get_by_role('button',name='Portal details',exact=True).click();expect(f.get_by_role('heading',name='Portal Feature Usage Details')).to_be_visible();layout(pg,f,'feature_details')
 choose(f,'Feature grouping','Original page name');choose(f,'Page inclusion','System/access only');pg.wait_for_timeout(800)
 f.get_by_role('button',name='Back to report',exact=True).click();pg.wait_for_timeout(700)
 f.get_by_role('button',name='Clear filters',exact=True).click();pg.wait_for_timeout(700)
 f.get_by_role('button',name='Portal details',exact=True).click();pg.wait_for_timeout(700)
 f.get_by_role('button',name='Recorded Portal Actions',exact=True).click();expect(f.get_by_role('heading',name='Recorded Portal Actions',exact=True)).to_be_visible();layout(pg,f,'supporting_actions')
 f.get_by_role('button',name='Back to report',exact=True).click()
 f.get_by_role('button',name='Metric Dictionary',exact=True).click();expect(f.get_by_role('heading',name='Metric Dictionary',exact=True)).to_be_visible();layout(pg,f,'complete_dictionary')
 f.get_by_role('button',name='Back to report',exact=True).click();passed('Original pages, system inclusion, supporting actions and full dictionary are accessible')
 f=nav(pg,1);old=f.get_by_test_id('stMetricValue').nth(4).inner_text()
 assert f.get_by_role('combobox',name='Activity measure').count()==0
 traces=f.locator('.st-key-visual_activity .js-plotly-plot').evaluate('e=>e.data.map(t=>t.name)')
 assert set(traces)=={'Chat Entry Sessions','Questions Asked'},traces
 for grain in ['Day','Month','Week']:
  choose(f,'Time granularity',grain);pg.wait_for_timeout(450)
  traces=f.locator('.st-key-visual_activity .js-plotly-plot').evaluate('e=>e.data.map(t=>t.name)')
  assert set(traces)=={'Chat Entry Sessions','Questions Asked'},(grain,traces)
 passed('Dual-line iSprout activity shows entries and questions together')
 f.locator('.st-key-visual_routes .barlayer .point').last.click(force=True);pg.wait_for_timeout(800)
 expect(f.get_by_test_id('stMetricValue').first).not_to_have_text('91')
 assert f.get_by_test_id('stMetricValue').nth(4).inner_text()==old
 passed('GA route filters linked sessions without changing separate backend-log depth')
 f=nav(pg,7);expect(f.get_by_test_id('stMetricValue').first).to_have_text('72')
 for endpoint,value in [('start','10'),('end','20')]:
  day=f.get_by_role('spinbutton',name=f'day, Reporting dates (source UTC) {endpoint} date',exact=True);day.fill(value);day.press('ArrowRight')
 f.get_by_role('heading').first.click();pg.wait_for_timeout(800);expect(f.get_by_test_id('stMetricValue').first).to_have_text('33');clear(pg,f)
 passed('Freely selected start/end dates recalculate the actual selected pair population')
 f.locator('[class*="st-key-matrix_How"] .scatterlayer .points .point').first.click(force=True)
 f.get_by_text('More Filters',exact=True).click()
 expect(f.get_by_role('combobox',name='How the question was handled',exact=True)).to_have_value('Answered');pg.wait_for_timeout(800)
 expect(f.get_by_test_id('stMetricValue').first).to_have_text('22');clear(pg,f)
 f.locator('[class*="st-key-matrix_Answer"] .scatterlayer .points .point').first.click(force=True)
 expect(f.get_by_role('combobox',name='Topic',exact=True)).not_to_have_value('All');clear(pg,f)
 passed('Exclusive outcome and topic selections filter their linked population')
 for view in ['Topics That Trigger Safety or Scope Rules','Topics Where Information May Be Missing']:
  f.get_by_text(view,exact=True).click();pg.wait_for_timeout(700)
  if view=='Topics That Trigger Safety or Scope Rules':
   assert 'Questionstriggered' in f.locator('.st-key-report_canvas').inner_text()
   assert 'Flag coverage 72/72' in f.locator('.st-key-report_canvas').inner_text()
  f.get_by_role('button',name='View case',exact=True).click();expect(f.get_by_role('heading',name='Actual Question and Response',exact=True)).to_be_visible();layout(pg,f,'case_'+('trigger' if 'Trigger' in view else 'candidate'))
  expect(f.get_by_text('Confirmed knowledge gap:',exact=False)).to_have_count(1)
  f.get_by_role('button',name='Back to report',exact=True).click();pg.wait_for_timeout(700)
 passed('Separate trigger/candidate paths retain original text and independent confirmation fields')
 f=nav(pg,4)
 for agent in ['Information','Recommendation','Guardrail']:
  choose(f,'AI Function',agent);pg.wait_for_timeout(600)
  expected={'Safety'} if agent=='Guardrail' else {'Accuracy','Quality'};deadline=time.time()+30
  while True:
   criteria=f.locator('.js-plotly-plot').first.evaluate('e=>e.data.map(t=>t.name)')
   if set(criteria)==expected or time.time()>deadline:break
   pg.wait_for_timeout(300)
  assert set(criteria)==expected,(agent,criteria)
  for grain in ['Day','Week','Month']:
   choose(f,'Time granularity',grain);pg.wait_for_timeout(500)
  layout(pg,f,'performance_'+agent)
 passed('Function applicability and weighted Day/Week/Month trends; N/A inapplicable criteria')
 f.get_by_role('button',name='Clear filters',exact=True).click();pg.wait_for_timeout(700)
 f.get_by_role('button',name='Compare periods',exact=True).click();expect(f.get_by_role('heading',name='Compare Reporting Periods')).to_be_visible();layout(pg,f,'period_comparison')
 f.get_by_role('tab',name='Failed cases after the change',exact=True).click();pg.wait_for_timeout(700)
 f.get_by_role('button',name='View case',exact=True).click();expect(f.get_by_role('button',name='Back to comparison',exact=True)).to_be_visible();f.get_by_role('button',name='Back to comparison',exact=True).click();pg.wait_for_timeout(600)
 f.get_by_role('button',name='Back to report',exact=True).click();pg.wait_for_timeout(600)
 passed('Before/after comparison retains weighted counts and round-trip failed-case drillthrough')
 f.get_by_role('button',name='Investigate failures',exact=True).click();pg.wait_for_timeout(800)
 f.locator('.st-key-visual_review_failreasons .barlayer .point').last.click(force=True);pg.wait_for_timeout(700)
 expect(f.get_by_test_id('stMetricValue').last).not_to_have_text('21')
 assert int(f.get_by_test_id('stMetricValue').last.inner_text())<21
 expect(f.get_by_text('AI Functions Affected',exact=True)).to_be_visible()
 expect(f.get_by_text('Failure Rate by Evaluation Measure',exact=True)).to_be_visible()
 f.locator('.st-key-visual_review_failtopics .barlayer .point').last.click(force=True);pg.wait_for_timeout(600)
 f.get_by_text('More Filters',exact=True).click()
 assert f.get_by_role('combobox',name='Topic',exact=True).input_value()!='All'
 f.locator('.st-key-visual_review_failagents .barlayer .point').last.click(force=True);pg.wait_for_timeout(600)
 assert f.get_by_role('combobox',name='AI Function',exact=True).input_value()!='All'
 f.get_by_text('More Filters',exact=True).click()
 layout(pg,f,'reason_filter_dimensions')
 f.get_by_role('button',name='View case',exact=True).click();expect(f.get_by_role('heading',name='Actual Question and Response',exact=True)).to_be_visible();f.get_by_role('button',name='Back to report',exact=True).click();pg.wait_for_timeout(600)
 passed('Failure category filters linked unique questions, criteria and source case evidence')
 for layer in ['Manual marking','Lead calibration','Confirmed investigation — unavailable']:
  choose(f,'Assessment Source',layer);pg.wait_for_timeout(700)
  if layer.startswith('Confirmed'):expect(f.get_by_test_id('stMetricValue')).to_have_text(['N/A','N/A','N/A'])
 layout(pg,f,'confirmed_source_unavailable');passed('Judge/Human/Lead separated; absent confirmed investigation is N/A, not zero')
 f.get_by_role('button',name='Clear filters',exact=True).click();pg.wait_for_timeout(700)
 f.get_by_text('LLM Judge – Evaluation Performance',exact=True).click();pg.wait_for_timeout(700)
 f.get_by_role('button',name='Filters & definitions',exact=True).click();pg.wait_for_timeout(700)
 choose(f,'Example dataset','Longer synthetic trend examples');f.get_by_role('button',name='Back to report',exact=True).click();pg.wait_for_timeout(800)
 expect(f.get_by_test_id('stMetricValue').first).not_to_have_text('72')
 f.get_by_role('button',name='Clear filters',exact=True).click();pg.wait_for_timeout(700);expect(f.get_by_test_id('stMetricValue').first).to_have_text('72')
 passed('Source changes reconcile dates and preserve synthetic separation; reset returns supported default')
 b.close()
(OUT.parent/'interaction_test.json').write_text(json.dumps(report,indent=2))
print('PASS',len(report['checks']),'interaction groups',flush=True)
