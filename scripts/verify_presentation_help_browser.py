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
report['information_panels']=[];report['native_tooltips']=[]
if os.environ.get('RESUME_AUDIT') and (OUT.parent/'information_audit_progress.json').exists():report.update(json.loads((OUT.parent/'information_audit_progress.json').read_text()))
FORBIDDEN=['COUNTDISTINCT','SUM(','unit_id','query_id','event_name','chat_message_sent',' / DISTINCT','non-additive','As you can see','Let me explain','I would like']
def audit(f,name):
 pg.wait_for_timeout(500)
 for idx in range(f.locator('[data-testid="stPopoverButton"]:visible').count()):
  btn=f.locator('[data-testid="stPopoverButton"]:visible').nth(idx);btn.click();body=f.get_by_test_id('stPopoverBody');expect(body).to_be_visible()
  value=body.inner_text();assert not any(t in value for t in FORBIDDEN),(name,value)
  assert body.get_by_role('heading').count()==1
  pg.mouse.move(230,740);pg.wait_for_timeout(200);expect(body).to_be_visible()
  dims=body.evaluate('e=>({w:e.clientWidth,sw:e.scrollWidth,h:e.clientHeight,sh:e.scrollHeight,b:e.getBoundingClientRect().toJSON()})')
  assert dims['sw']<=dims['w']+1 and dims['sh']<=dims['h']+1,(name,dims)
  assert dims['b']['left']>=0 and dims['b']['right']<=1441 and dims['b']['top']>=0 and dims['b']['bottom']<=811,(name,dims)
  report['information_panels'].append({'state':name,'heading':body.get_by_role('heading').inner_text(),'text':value,'dimensions':dims})
  if name in ['page0','performance','feature_Active_users','compare','full_case'] and idx==0:pg.screenshot(path=str(OUT/(name+'_information.png')))
  btn.click();expect(body).not_to_be_visible()
 for idx in range(f.locator('[data-testid="stTooltipIcon"]:visible').count()):
  icon=f.locator('[data-testid="stTooltipIcon"]:visible').nth(idx);icon.hover();tip=f.get_by_role('tooltip');expect(tip).to_be_visible();value=tip.inner_text()
  assert not any(t in value for t in FORBIDDEN),(name,value)
  assert len(value.split())>=15,(name,value)
  report['native_tooltips'].append({'state':name,'label':icon.get_by_role('button').get_attribute('aria-label'),'text':value})
  pg.keyboard.press('Escape');pg.mouse.move(40,740);pg.wait_for_timeout(600)
  expect(tip).not_to_be_visible()
 (OUT.parent/'information_audit_progress.json').write_text(json.dumps(report,indent=2))
 print('PASS information review',name,flush=True)
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome');pg=b.new_page(viewport={'width':1366,'height':768});pg.goto(URL);wait_root(pg)
 for index in ([2,3,4] if os.environ.get('RESUME_AUDIT') else [0,1,2,3,7,4]):
  f=nav(pg,index);audit(f,'page'+str(index))
  if index==0:
   for metric in ['Active users','Views / active user','Avg engagement / active user','Page views']:
    choose(f,'Portal Feature Usage metric',metric);pg.wait_for_timeout(600)
    audit(f,'feature_'+metric.replace(' ','_').replace('/','per'))
   f.get_by_role('button',name='Portal details',exact=True).click();pg.wait_for_timeout(600);audit(f,'feature_details');layout(pg,f,'feature_details')
   f.get_by_role('button',name='Recorded Portal Actions',exact=True).click();pg.wait_for_timeout(600);audit(f,'action_details');layout(pg,f,'action_details');f.get_by_role('button',name='Back to report',exact=True).click();pg.wait_for_timeout(600)
   f.get_by_role('button',name='Portal details',exact=True).click();pg.wait_for_timeout(600);f.get_by_role('button',name='Original event records',exact=True).click();pg.wait_for_timeout(600);audit(f,'event_details');f.get_by_role('button',name='Back to report',exact=True).click();pg.wait_for_timeout(600)
   f.get_by_role('button',name='GA assessment',exact=True).click();pg.wait_for_timeout(600);audit(f,'ga_assessment');layout(pg,f,'ga_assessment');f.get_by_role('button',name='Back to report',exact=True).click();pg.wait_for_timeout(600)
   f.get_by_role('button',name='Metric Dictionary',exact=True).click();pg.wait_for_timeout(600);audit(f,'dictionary');layout(pg,f,'dictionary');f.get_by_role('button',name='Back to report',exact=True).click()
  if index in [2,3]:
   f.get_by_role('button',name='Open case details',exact=True).click();pg.wait_for_timeout(600);audit(f,'original_case_'+str(index));f.get_by_role('button',name='Back to report',exact=True).click()
  if index==7:
   for view in ['Topics That Trigger Safety or Scope Rules','Topics Where Information May Be Missing']:
    f.get_by_text(view,exact=True).click();pg.wait_for_timeout(600);audit(f,view)
   f.get_by_role('button',name='View case',exact=True).click();pg.wait_for_timeout(600);audit(f,'full_case');layout(pg,f,'full_case');f.get_by_role('button',name='Back to report',exact=True).click();pg.wait_for_timeout(600)
   f.get_by_role('button',name='Content checks · separate logs',exact=True).click();pg.wait_for_timeout(600);audit(f,'separate_log_checks');layout(pg,f,'separate_log_checks');f.get_by_role('button',name='View log case',exact=True).click();pg.wait_for_timeout(600);audit(f,'separate_log_case');f.get_by_role('button',name='Back to content checks',exact=True).click();pg.wait_for_timeout(600);f.get_by_role('button',name='Back to report',exact=True).click()
  if index==4:
   f.get_by_text('By AI Function',exact=True).click();pg.wait_for_timeout(600);audit(f,'function_matrix')
   f.get_by_role('button',name='Compare periods',exact=True).click();pg.wait_for_timeout(600);audit(f,'compare');layout(pg,f,'compare');f.get_by_role('tab',name='Failed cases after the change',exact=True).click();audit(f,'comparison_cases');f.get_by_role('button',name='Back to report',exact=True).click();pg.wait_for_timeout(600)
   f.get_by_role('button',name='Investigate failures',exact=True).click();pg.wait_for_timeout(600);audit(f,'failure_reasons')
   f.get_by_text('Components and criteria',exact=True).click();pg.wait_for_timeout(600);audit(f,'failure_components');f.get_by_role('button',name='View case',exact=True).click();pg.wait_for_timeout(500);audit(f,'failure_case');f.get_by_role('button',name='Back to report',exact=True).click();pg.wait_for_timeout(500)
   f.get_by_role('button',name='Filters & definitions',exact=True).click();pg.wait_for_timeout(600);audit(f,'advanced');layout(pg,f,'advanced');f.get_by_role('button',name='Back to report',exact=True).click();pg.wait_for_timeout(600)
   f.get_by_text('Service operations',exact=True).click();pg.wait_for_timeout(600);audit(f,'service')
 b.close()
(OUT.parent/'information_audit.json').write_text(json.dumps(report,indent=2))
print('PASS',len(report['information_panels']),'opened panels,',len(report['native_tooltips']),'native help instances',flush=True)
