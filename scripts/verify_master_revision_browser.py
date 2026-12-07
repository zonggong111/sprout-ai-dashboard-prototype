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
 for w,h in [(1440,810),(1366,768)]:
  pg=b.new_page(viewport={'width':w,'height':h});pg.goto(URL);wait_root(pg)
  for index in [0,1,2,3,7,4]:
   f=nav(pg,index);layout(pg,f,f'{w}_{h}_page{index}')
   if index==7:
    for view in ['Topics That Trigger Safety or Scope Rules','Topics Where Information May Be Missing']:
     f.get_by_text(view,exact=True).click();layout(pg,f,f'{w}_{h}_answerability_{view.split()[1]}')
   if index==4:
    for view in ['LLM Judge – Failure Investigation','Service Operations']:
     f.get_by_text(view,exact=True).click();layout(pg,f,f'{w}_{h}_{view.replace(" ","_")}')
  pg.close()
 b.close()
(OUT.parent/'layout_test.json').write_text(json.dumps(report,indent=2))
