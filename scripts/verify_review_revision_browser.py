"""Real Chrome QA for the six-section review refinement, including Cloud."""
import os,time,json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
expect.set_options(timeout=30000)
URL=os.environ.get('VERIFY_URL','http://localhost:8509');OUT=Path('outputs/review_revision');OUT.mkdir(parents=True,exist_ok=True)
report={'url':URL,'screenshots':[],'checks':[],'platform':'macOS Chrome; Windows-equivalent viewport sizes, not a Windows runtime'}
def root(pg):return next(f for f in pg.frames if f.locator('.st-key-report_nav_0 button').count())
def wait_root(pg):
 end=time.time()+100
 while time.time()<end:
  try:return root(pg)
  except StopIteration:pg.wait_for_timeout(200)
 raise AssertionError('Missing report navigation')
def nav(pg,i):
 root(pg).locator(f'.st-key-report_nav_{i} button').click();end=time.time()+60
 while time.time()<end:
  fs=[f for f in pg.frames if 'report_embed=1' in f.url and f'page={i}' in f.url]
  if fs and fs[0].get_by_test_id('stMetricValue').count():pg.wait_for_timeout(1000);return fs[0]
  pg.wait_for_timeout(200)
 raise AssertionError('Missing page '+str(i))
def layout(pg,f,name):
 pg.wait_for_timeout(1200)
 assert not f.get_by_test_id('stException').count(),f.get_by_test_id('stException').all_text_contents()
 dims=f.locator('.st-key-report_canvas').evaluate('e=>[e.clientWidth,e.clientHeight,e.scrollHeight]')
 if dims!=[1440,810,810]:pg.screenshot(path=str(OUT/(name+'_FAIL.png')))
 assert dims==[1440,810,810],(name,dims)
 assert f.get_by_test_id('stMain').evaluate('e=>e.scrollHeight<=e.clientHeight+1'),name
 pg.mouse.move(5,740);pg.screenshot(path=str(OUT/(name+'.png')));report['screenshots'].append(name);print('PASS layout',name,flush=True)
def choose(f,label,value):
 f.get_by_role('combobox',name=label,exact=True).fill(value);f.get_by_role('option',name=value,exact=True).click()
def clear(pg,f):
 f.get_by_role('button',name='Clear filters',exact=True).click()
 expect(f.get_by_role('combobox',name='Topic',exact=True)).to_have_value('All')
 if f.get_by_role('combobox',name='How the question was handled',exact=True).count():expect(f.get_by_role('combobox',name='How the question was handled',exact=True)).to_have_value('All')
 pg.wait_for_timeout(1000)
def passed(msg):report['checks'].append(msg);print('PASS',msg,flush=True)
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome')
 for w,h in ([] if os.environ.get('REVIEW_INTERACTIONS_ONLY') else [(1440,810),(1366,768)]):
  pg=browser.new_page(viewport={'width':w,'height':h});pg.goto(URL);rt=wait_root(pg)
  assert rt.locator('[class*=st-key-report_nav_] button').count()==6
  expect(rt.get_by_text('BETA ANALYTICS',exact=True)).to_have_count(0)
  for i in [0,1,2,3,7,4]:
   f=nav(pg,i);layout(pg,f,f'{w}_{h}_page{i}')
   if i==0:
    expect(f.get_by_test_id('stMetricValue')).to_have_text(['47','17','30','211','96.6s'])
    expect(f.get_by_test_id('stTooltipIcon')).not_to_have_count(0)
   if i==4:
    plot=f.locator('.js-plotly-plot').first;assert len(plot.evaluate('e=>e.layout.shapes||[]'))>=2
    f.get_by_text('Failure investigation',exact=True).click();layout(pg,f,f'{w}_{h}_failures')
    f.get_by_text('Service operations',exact=True).click();layout(pg,f,f'{w}_{h}_service')
  passed(f'Six navigation links and all subpages fit {w}×{h}')
  pg.close()
 pg=browser.new_page(viewport={'width':1366,'height':768});pg.goto(URL);wait_root(pg);f=nav(pg,7)
 choose(f,'How the question was handled','Declined for safety / scope');pg.wait_for_timeout(800)
 expect(f.get_by_test_id('stMetricValue').first).to_have_text('12')
 f.get_by_role('button',name='View case',exact=True).click();expect(f.get_by_role('heading',name='Actual Question and Response',exact=True)).to_be_visible();expect(f.get_by_role('heading',name='Parent Question',exact=True)).to_be_visible();layout(pg,f,'full_case')
 f.get_by_role('button',name='Back to report',exact=True).click();expect(f.get_by_role('combobox',name='How the question was handled',exact=True)).to_have_value('Declined for safety / scope')
 clear(pg,f);choose(f,'Test / service stage','Beta Round 1');pg.wait_for_timeout(800);expect(f.get_by_test_id('stMetricValue').first).to_have_text('225')
 clear(pg,f);choose(f,'Assessment rules','judge-v2');pg.wait_for_timeout(800);expect(f.get_by_test_id('stMetricValue').first).to_have_text('40')
 choose(f,'Topic','Health Navigation');expect(f.get_by_test_id('stMetricValue').first).to_have_text('5')
 passed('Outcome filtering, full case drillthrough/back, historical initialization, reset and unforced topic mapping')
 f=nav(pg,4)
 for grain in ['Day','Week','Month']:
  choose(f,'Time granularity',grain);pg.wait_for_timeout(900);layout(pg,f,'performance_'+grain)
 f.get_by_role('button',name='Targets & definitions',exact=True).click();expect(f.get_by_role('heading',name='Metric Definitions & Provisional Targets')).to_be_visible();layout(pg,f,'definitions')
 f.get_by_role('spinbutton',name='Accuracy target (%) · provisional',exact=True).fill('75');f.get_by_role('spinbutton',name='Accuracy target (%) · provisional',exact=True).press('Enter')
 f.get_by_role('button',name='Back to report',exact=True).click();pg.wait_for_timeout(700)
 shapes=f.locator('.js-plotly-plot').first.evaluate('e=>e.layout.shapes.map(s=>s.y0)');assert .75 in shapes
 f.get_by_role('button',name='Investigate failures',exact=True).click();pg.wait_for_timeout(900)
 plot=f.locator('.st-key-visual_review_failreasons .js-plotly-plot');plot.locator('.barlayer .point').first.click(force=True);pg.wait_for_timeout(900)
 expect(f.get_by_text('Selected reason:',exact=False)).not_to_contain_text('Selected reason: All.')
 layout(pg,f,'reason_filtered');f.get_by_role('button',name='View case',exact=True).click();expect(f.get_by_role('heading',name='Actual Question and Response')).to_be_visible()
 passed('Day/Week/Month pass trends, configurable visible benchmarks, failure-reason→evidence drillthrough')
 f=nav(pg,0);f.get_by_role('button',name='GA assessment',exact=True).click();expect(f.get_by_role('heading',name='GA Metric Assessment')).to_be_visible();layout(pg,f,'ga_assessment');passed('GA source assessment accessible')
 browser.close()
(OUT/('cloud.json' if URL.startswith('https') else 'local.json')).write_text(json.dumps(report,indent=2))
print('PASS',len(report['screenshots']),'screenshots;',len(report['checks']),'interaction groups',flush=True)
