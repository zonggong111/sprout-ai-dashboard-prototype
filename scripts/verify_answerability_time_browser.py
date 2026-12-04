"""Actual six-panel, dedicated drillthrough and unchanged-page browser checks."""
import os,time,json,sys
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src import answerability_model as m
URL=os.environ.get('VERIFY_URL','http://localhost:8509');OUT=Path('outputs/answerability_time');OUT.mkdir(parents=True,exist_ok=True)
expect.set_options(timeout=25000)
results={'layouts':[],'interactions':[],'url':URL,'os':'macOS Chrome; actual Windows not executed'}
OLD=[['47','17','30','211','96.6s'],['91','66','72.5% (66/91)','116','1.76'],['101','18','77'],['32','22','6','4','18.8% (6/32)'],['99.8%','0.3%','2.02s','125,370','US$0.28'],['40','45.0% (18/40)','7','12','2'],['39','35.9% (14/39)','4','28.6% (4/14)','4']]
def save():
 (OUT/('cloud.json' if URL.startswith('https') else 'local.json')).write_text(json.dumps(results,indent=2))
def passed(name):results['interactions'].append(name);save();print('PASS',name,flush=True)
def root(page):return next(f for f in page.frames if f.locator('.st-key-report_nav_0 button').count())
def nav(page,index):
 root(page).locator(f'.st-key-report_nav_{index} button').click();end=time.time()+75
 while time.time()<end:
  frames=[f for f in page.frames if parse_qs(urlsplit(f.url).query).get('report_embed')==['1'] and parse_qs(urlsplit(f.url).query).get('page')==[str(index)]]
  if frames:
   f=frames[0]
   if f.locator('.visual-title').count():page.wait_for_timeout(1000);return f
  page.wait_for_timeout(200)
 raise AssertionError('No page '+str(index))
def layout(page,f,name):
 page.wait_for_timeout(900)
 deadline=time.time()+12
 while time.time()<deadline and f.locator('.st-key-report_canvas').evaluate('e=>e.scrollHeight')!=810:page.wait_for_timeout(150)
 assert not f.get_by_test_id('stException').count(),f.get_by_test_id('stException').all_text_contents()
 assert f.locator('.st-key-report_canvas').evaluate('e=>[e.clientWidth,e.clientHeight,e.scrollHeight]')==[1440,810,810],(name,f.locator('.st-key-report_canvas').evaluate('e=>e.scrollHeight'))
 assert f.get_by_test_id('stMain').evaluate('e=>e.scrollHeight<=e.clientHeight+1'),name
 assert root(page).get_by_test_id('stMain').evaluate('e=>e.scrollHeight<=e.clientHeight+1'),name
 clipped=f.locator('[class*="st-key-visual_aq_"] [data-testid=stCaptionContainer]').evaluate_all('es=>es.filter(e=>e.getBoundingClientRect().height>0&&e.getBoundingClientRect().bottom>e.parentElement.getBoundingClientRect().bottom+1).map(e=>e.innerText)')
 assert not clipped,(name,clipped)
 bad_notes=f.locator('.aq-note').evaluate_all('es=>es.filter(e=>{let r=e.getBoundingClientRect(),c=e.closest("[data-testid=stVerticalBlock][class*=st-key-visual_aq_]").getBoundingClientRect();return r.bottom>c.bottom-3}).map(e=>e.innerText)')
 assert not bad_notes,(name,bad_notes)
 page.mouse.move(10,750);page.screenshot(path=str(OUT/(name+'.png')))
 results['layouts'].append(name);save();print('PASS layout',name,flush=True)
def choose(f,label,value):
 f.get_by_role('combobox',name=label,exact=True).fill(value);f.get_by_role('option',name=value,exact=True).click()
def aqready(f):expect(f.locator('.visual-title')).to_have_count(6)
def clear(page,f):
 f.get_by_role('button',name='Clear all selections',exact=True).click()
 for label,value in [('Topic','All'),('Response outcome','All'),('Evaluation rubric','mock-v1'),('Reporting window','Latest 3 months')]:expect(f.get_by_role('combobox',name=label,exact=True)).to_have_value(value)
 aqready(f);page.wait_for_timeout(1300)
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome')
 for w,h in ([] if os.environ.get('AQ_INTERACTIONS_ONLY') else [(1440,810),(1366,768)]):
  page=browser.new_page(viewport={'width':w,'height':h});page.goto(URL);end=time.time()+90
  while time.time()<end:
   try:root(page);break
   except StopIteration:page.wait_for_timeout(200)
  for index in range(8):
   f=nav(page,index)
   if index<7:expect(f.get_by_test_id('stMetricValue')).to_have_text(OLD[index])
   else:aqready(f);expect(f.get_by_role('combobox',name='Reporting window',exact=True)).to_have_value('Latest 3 months')
   layout(page,f,f'{w}x{h}_page{index}')
  r=root(page);r.get_by_test_id('stSidebar').hover(position={'x':200,'y':30});r.get_by_test_id('stSidebarCollapseButton').locator('button').click();expect(r.get_by_test_id('stExpandSidebarButton')).to_be_visible();r.get_by_test_id('stExpandSidebarButton').click();expect(r.locator('.st-key-report_nav_7 button')).to_be_visible();passed(f'Sidebar reopen {w}x{h}')
  page.close()
 page=browser.new_page(viewport={'width':1366,'height':768});page.goto(URL);end=time.time()+90
 while time.time()<end:
  try:root(page);break
  except StopIteration:page.wait_for_timeout(200)
 f=nav(page,7);aqready(f)
 for grain in ['Daily','Weekly','Monthly']:
  choose(f,'Aggregation',grain);page.wait_for_timeout(1200)
  plot=f.locator('.st-key-visual_aq_trend .js-plotly-plot');data=plot.evaluate('e=>e._fullData.map(t=>({name:t.name,x:Array.from(t.x),y:Array.from(t.y)}))')
  assert len(data)==3 and {t['name'] for t in data}==set(m.CRITERIA)
  assert max(len(t['x']) for t in data)>=(90 if grain=='Daily' else 12 if grain=='Weekly' else 3)
  layout(page,f,'grain_'+grain)
 passed('One trend with daily / weekly / monthly aggregation, not charts per reporting day')
 choose(f,'Reporting window','All available dates')
 for phase,count in [('Beta Round 1',225),('Beta Round 2',225),('Production',270)]:
  choose(f,'Environment / round',phase);expect(f.get_by_text(f'{count} questions / {count} eligible',exact=False)).to_be_visible()
 clear(page,f)
 choose(f,'Environment / round','Beta Round 1');expect(f.get_by_text('0 questions / 0 eligible',exact=False)).to_be_visible();layout(page,f,'empty_cohort')
 expect(f.get_by_role('button',name='Open case',exact=True)).to_be_disabled();clear(page,f)
 passed('Latest three months, custom date control and Beta / Production phase filters share the same question cohort')
 # A real selectable native matrix cell filters the Topic slicer and evidence IDs.
 plot=f.locator('[class*="st-key-matrix_2"] .js-plotly-plot');plot.locator('.scatterlayer .points .point').first.click(force=True)
 expect(f.get_by_role('combobox',name='Topic',exact=True)).not_to_have_value('All');topic=f.get_by_role('combobox',name='Topic',exact=True).input_value()
 expect(f.locator('.st-key-visual_aq_evidence')).to_contain_text('question records')
 f.get_by_role('button',name='Open case',exact=True).click();expect(f.get_by_role('heading',name='Case Evidence Drillthrough',exact=True)).to_be_visible();expect(f.get_by_text('Parent Question',exact=True)).to_be_visible();expect(f.get_by_text('AI Response',exact=True)).to_be_visible();layout(page,f,'case_full_text')
 f.get_by_role('button',name='Back to report',exact=True).click();expect(f.get_by_role('combobox',name='Topic',exact=True)).to_have_value(topic);passed('Topic matrix → evidence → original full question/response; Back retains topic')
 clear(page,f);expect(f.get_by_role('combobox',name='Topic',exact=True)).to_have_value('All')
 choose(f,'Response outcome',m.OUTCOMES[2]);page.wait_for_timeout(700);layout(page,f,'safe_refusal');passed('Safe refusal remains separate from failure / knowledge-gap classification')
 clear(page,f)
 choose(f,'Evaluation rubric','judge-v2');expect(f.locator('.st-key-visual_aq_evidence')).to_contain_text('40 question records');aqready(f);page.wait_for_timeout(1100)
 expect(f.locator('[class*="st-key-matrix_2"]')).to_contain_text('N/A');layout(page,f,'original_beta_gap_unknown');f.get_by_role('button',name='Open case',exact=True).click();expect(f.get_by_text('Case ID:',exact=True).locator('..')).to_contain_text('BQ-');passed('Original synthetic Beta cases retained; unverified gap classification is N/A')
 f.get_by_role('button',name='Back to report',exact=True).click();clear(page,f)
 choose(f,'Rate / reason source','Human');page.wait_for_timeout(900);expect(f.locator('.st-key-visual_aq_reasons')).to_contain_text('Explicit human reason codes only');passed('Human verdict agreement does not manufacture a confirmed cause')
 clear(page,f)
 f.get_by_role('button',name='Agent details',exact=True).click();expect(f.get_by_role('heading',name='Agent Performance Drillthrough',exact=True)).to_be_visible();expect(f.get_by_role('dialog')).to_have_count(0)
 for grain in ['Daily','Weekly']:
  choose(f,'Detail aggregation',grain);layout(page,f,'agent_detail_'+grain)
 before_inputs=f.get_by_test_id('stDateInput').first.locator('input').evaluate_all('es=>es.map(e=>e.value)')
 after_picker=f.get_by_test_id('stDateInput').nth(1)
 for field,value in [('month','11'),('day','30')]:
  segment=after_picker.get_by_role('spinbutton',name=field+', After · independent range end date',exact=True);segment.fill(value);segment.press('ArrowRight')
 f.get_by_role('heading',name='Agent Performance Drillthrough',exact=True).click();page.wait_for_timeout(900)
 assert f.get_by_test_id('stDateInput').first.locator('input').evaluate_all('es=>es.map(e=>e.value)')==before_inputs
 assert '2026-11-30' in after_picker.locator('input').evaluate_all('es=>es.map(e=>e.value)')
 passed('Changing After dates preserves the independently selected Before range')
 # Both date controls are independent, and heatmap lives on a dedicated view.
 expect(f.get_by_test_id('stDateInput')).to_have_count(2)
 f.get_by_role('tab',name='Agent heatmap & cases',exact=True).click();page.wait_for_timeout(700);expect(f.get_by_text('Benchmark reference',exact=False)).to_be_visible();layout(page,f,'agent_heatmap_cases')
 f.get_by_role('button',name='Open case',exact=True).click();expect(f.get_by_role('button',name='Back to Agent details',exact=True)).to_be_visible();f.get_by_role('button',name='Back to Agent details',exact=True).click();expect(f.get_by_role('heading',name='Agent Performance Drillthrough',exact=True)).to_be_visible();passed('Non-modal agent drillthrough, independent before/after windows, heatmap and case navigation')
 f.get_by_role('button',name='Back to report',exact=True).click();aqready(f);f.get_by_role('button',name='Review discrepancies',exact=True).click();expect(f.get_by_role('heading',name='Judge–Human Review Drillthrough',exact=True)).to_be_visible();layout(page,f,'review_discrepancies')
 for choice in ['Pending human review','Not Judge-evaluated','All matched criteria']:
  choose(f,'Review selection',choice);layout(page,f,'review_'+choice.replace(' ','_'))
 passed('Review coverage, pending cases and matched criterion discrepancies drillthrough')
 f.get_by_role('button',name='Back to report',exact=True).click();f.get_by_role('button',name='Metric Dictionary',exact=True).click();expect(f.get_by_role('heading',name='Answerability Metric Dictionary',exact=True)).to_be_visible();layout(page,f,'metric_dictionary');passed('Revised metric definitions and source / denominator / confirmation status accessible')
 browser.close();save();print('PASS',len(results['layouts']),'layouts;',len(results['interactions']),'interaction groups',flush=True)
