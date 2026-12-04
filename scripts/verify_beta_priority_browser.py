"""Rendered Beta-first requirements checks; only synthetic runtime sources."""
import os,time,json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
expect.set_options(timeout=30000)
URL=os.environ.get('VERIFY_URL','http://localhost:8509');OUT=Path('outputs/beta_priority');OUT.mkdir(parents=True,exist_ok=True)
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
 b=p.chromium.launch(channel='chrome')
 for w,h in ([] if os.environ.get('INTERACTIONS_ONLY') else [(1440,810),(1366,768)]):
  pg=b.new_page(viewport={'width':w,'height':h});pg.goto(URL);rt=wait_root(pg);expect(rt.locator('[class*=st-key-report_nav_] button')).to_have_count(6)
  for index in [0,1,2,3,7,4]:
   f=nav(pg,index);layout(pg,f,f'{w}_{h}_page{index}')
   if index==2:
    expect(f.get_by_text('Questions that may need a content check',exact=True)).to_have_count(0)
    expect(f.get_by_test_id('stMetricValue')).to_have_text(['101','18','77'])
   if index==7:
    expect(f.get_by_test_id('stMetricValue')).to_have_text(['40','20','29','7/40'])
    for view in ['Safety rules','Potential information gaps']:
     f.get_by_text(view,exact=True).click();layout(pg,f,f'{w}_{h}_{view.replace(" ","_")}')
   if index==4:
    for view in ['Failure investigation','Service operations']:
     f.get_by_text(view,exact=True).click();layout(pg,f,f'{w}_{h}_{view.replace(" ","_" )}')
  pg.close()
 pg=b.new_page(viewport={'width':1366,'height':768});pg.goto(URL);wait_root(pg);f=nav(pg,7)
 # Triggers include answered cases and have their own case path.
 f.get_by_text('Safety rules',exact=True).click();pg.wait_for_timeout(800)
 f.get_by_role('button',name='View case',exact=True).click();expect(f.get_by_role('heading',name='Actual Question and Response',exact=True)).to_be_visible();layout(pg,f,'trigger_case')
 f.get_by_role('button',name='Back to report',exact=True).click();pg.wait_for_timeout(800)
 f.get_by_text('Potential information gaps',exact=True).click();pg.wait_for_timeout(800);layout(pg,f,'candidate_cases')
 f.get_by_role('button',name='View case',exact=True).click();expect(f.get_by_role('heading',name='Actual Question and Response',exact=True)).to_be_visible();f.get_by_role('button',name='Back to report',exact=True).click()
 passed('Separate trigger/candidate paths and full case drillthrough')
 f.get_by_text('Response outcomes',exact=True).click();pg.wait_for_timeout(900)
 f.locator('[class*="st-key-matrix_How"] .scatterlayer .points .point').first.click(force=True);expect(f.get_by_role('combobox',name='How the question was handled',exact=True)).to_have_value('Answered');clear(pg,f)
 f.locator('[class*="st-key-matrix_Answer"]').first.locator('.scatterlayer .points .point').first.click(force=True);expect(f.get_by_role('combobox',name='Topic',exact=True)).not_to_have_value('All');clear(pg,f)
 passed('Outcome and topic selections filter the same question population')
 f.get_by_role('button',name='Filters & definitions',exact=True).click();expect(f.get_by_role('heading',name='Metric Definitions & Provisional Targets')).to_be_visible();layout(pg,f,'advanced_filters')
 choose(f,'Example dataset','Time-series design examples');f.get_by_role('button',name='Back to report',exact=True).click();expect(f.get_by_test_id('stMetricValue').first).to_have_text('273')
 f.get_by_text('Potential information gaps',exact=True).click();pg.wait_for_timeout(800);expect(f.get_by_role('button',name='View case',exact=True)).to_be_disabled();layout(pg,f,'unknown_candidates')
 clear(pg,f);expect(f.get_by_test_id('stMetricValue').first).to_have_text('40');passed('Advanced source controls preserve mock separation; unknown candidate tags are not fabricated')
 f.get_by_text('Response outcomes',exact=True).click();pg.wait_for_timeout(800)
 for endpoint,value in [('start','10'),('end','20')]:
  segment=f.get_by_role('spinbutton',name=f'day, Reporting dates (source UTC) {endpoint} date',exact=True);segment.fill(value);segment.press('ArrowRight')
 f.get_by_role('heading').first.click();pg.wait_for_timeout(800)
 fixture=json.loads(Path('beta_testing/synthetic-cases.json').read_text());expected=sum('2026-10-10'<=q['questionDate'][:10]<='2026-10-20' for q in fixture['questions'])
 expect(f.get_by_test_id('stMetricValue').first).to_have_text(str(expected));layout(pg,f,'custom_date_range');clear(pg,f)
 passed('Free start/end reporting dates update question counts and linked evidence')
 f.get_by_role('button',name='Content checks · separate logs',exact=True).click();expect(f.get_by_role('heading',name='Content Checks — Separate Conversation Logs')).to_be_visible();layout(pg,f,'separate_log_checks')
 f.locator('.st-key-visual_log_checks .barlayer .point').first.click(force=True);expect(f.get_by_role('combobox',name='Content-check signal',exact=True)).not_to_have_value('All candidates');pg.wait_for_timeout(800)
 f.get_by_role('button',name='View log case',exact=True).click();expect(f.get_by_role('button',name='Back to content checks',exact=True)).to_be_visible();f.get_by_role('button',name='Back to content checks',exact=True).click();f.get_by_role('button',name='Back to report',exact=True).click();passed('Content checks moved with separate dates, source IDs and round-trip case navigation')
 f=nav(pg,4)
 for grain in ['Day','Week','Month']:
  choose(f,'Time granularity',grain);layout(pg,f,'performance_'+grain)
 choose(f,'AI component','Information Agent');layout(pg,f,'individual_agent')
 f.get_by_text('By AI component',exact=True).click();layout(pg,f,'agent_matrix')
 f.get_by_role('button',name='Investigate failures',exact=True).click();pg.wait_for_timeout(800)
 plot=f.locator('.st-key-visual_review_failreasons .js-plotly-plot');plot.locator('.barlayer .point').first.click(force=True);pg.wait_for_timeout(900);layout(pg,f,'reason_filtered')
 f.get_by_text('Components and criteria',exact=True).click();layout(pg,f,'criteria_failures')
 f.get_by_role('button',name='View case',exact=True).click();expect(f.get_by_role('heading',name='Actual Question and Response',exact=True)).to_be_visible();passed('Agent Day/Week/Month, period targets, criterion denominators and failure evidence')
 f=nav(pg,2)
 plot=f.locator('.st-key-visual_clusters .js-plotly-plot');plot.locator('.barlayer .point').first.click(force=True);pg.wait_for_timeout(700);layout(pg,f,'recurring_selection');passed('Consolidated Parent Needs retains exact group-ID case filtering')
 b.close()
(OUT/('cloud.json' if URL.startswith('https') else 'local.json')).write_text(json.dumps(report,indent=2))
print('PASS',len(report['layouts']),'rendered states;',len(report['checks']),'interaction groups',flush=True)
