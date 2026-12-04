"""Rendered layout, native sidebar recovery, dynamic comparisons and filtering.

Run with VERIFY_URL to inspect the existing deployed app. Chrome on the host OS;
viewport testing does not claim to execute Windows or Power BI Desktop.
"""
import io,json,os,sys,time
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import pyarrow.ipc as ipc
from playwright.sync_api import sync_playwright,expect
from streamlit.proto.ForwardMsg_pb2 import ForwardMsg
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.benchmarks import reference_lines,ORANGE,NEUTRAL
from src.report_model import beta_sources,case_facts,dimension_matrix
URL=os.environ.get('VERIFY_URL','http://localhost:8509')
OUT=Path(__file__).resolve().parents[1]/'outputs/benchmarks';OUT.mkdir(exist_ok=True,parents=True)
EXPECTED=[['47','17','30','211','96.6s'],['91','66','72.5% (66/91)','116','1.76'],['101','18','77'],['32','22','6','4','18.8% (6/32)'],['99.8%','0.3%','2.02s','125,370','US$0.28'],['40','45.0% (18/40)','7','12','2'],['39','35.9% (14/39)','4','28.6% (4/14)','4'],['39 / 40','7 / 40','14 / 39','28.6% (4/14)']]
expect.set_options(timeout=25000)
results={'url':URL,'layouts':[],'interactions':[],'platform_note':'Host macOS Chrome, two reference viewports. Actual Windows/Edge and PBIX not executed.'};evidence=[];tables=[]
if os.environ.get('VERIFY_INTERACTIONS_ONLY'):
 previous=OUT/('cloud_validation.json' if URL.startswith('https') else 'local_validation.json')
 if previous.exists():results=json.loads(previous.read_text())

def root(page):
 for f in page.frames:
  if f.locator('.st-key-report_nav_0 button').count():return f
 raise AssertionError('No application navigation')

def navigate(page,index):
 root(page).locator(f'.st-key-report_nav_{index} button').click()
 end=time.time()+70
 while time.time()<end:
  found=[f for f in page.frames if parse_qs(urlsplit(f.url).query).get('report_embed')==['1'] and parse_qs(urlsplit(f.url).query).get('page')==[str(index)]]
  if found and found[0].get_by_test_id('stMetricValue').count():
   f=found[0];page.wait_for_timeout(1300);return f
  page.wait_for_timeout(200)
 raise AssertionError('Page '+str(index)+' did not render')

def layout(page,f,label):
 assert not f.get_by_test_id('stException').count(),f.get_by_test_id('stException').all_text_contents()
 for r in (root(page),f):assert r.get_by_test_id('stMain').evaluate('e=>e.scrollHeight<=e.clientHeight+1')
 assert f.locator('.st-key-report_canvas').evaluate('e=>[e.clientWidth,e.clientHeight,e.scrollHeight]')==[1440,810,810],label
 assert not f.locator('[data-testid="stMetricValue"],.benchmark-reference').evaluate_all('es=>es.filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.innerText)'),label
 cards=f.locator('[data-testid="stVerticalBlock"][class*="st-key-visual_"],[data-testid="stVerticalBlock"][class*="st-key-matrix_"]')
 boxes=cards.evaluate_all('es=>es.map(e=>{let r=e.getBoundingClientRect();return {title:e.innerText.split("\\n")[0],x:r.x,y:r.y,w:r.width,h:r.height}})')
 for a in boxes:
  assert a['x']>=0 and a['y']+a['h']<=811 and a['x']+a['w']<=1441,(label,a)
 for i,a in enumerate(boxes):
  for b in boxes[i+1:]:assert min(a['x']+a['w'],b['x']+b['w'])-max(a['x'],b['x'])<2 or min(a['y']+a['h'],b['y']+b['h'])-max(a['y'],b['y'])<2,(label,a,b)
 # All visible SVG labels must stay within their own visual card.
 overflow=cards.evaluate_all('''es=>es.flatMap(card=>{let c=card.getBoundingClientRect();return Array.from(card.querySelectorAll(".main-svg text")).filter(e=>getComputedStyle(e).visibility!=="hidden"&&e.getBoundingClientRect().width>1).filter(e=>{let r=e.getBoundingClientRect();return r.left<c.left-1||r.right>c.right+1||r.top<c.top-1||r.bottom>c.bottom+1}).map(e=>e.textContent)})''')
 assert not overflow,(label,overflow)
 page.mouse.move(10,750);page.screenshot(path=str(OUT/f'{label}.png'))
 results['layouts'].append({'state':label,'cards':boxes,'values':f.get_by_test_id('stMetricValue').all_text_contents(),'passed':True})
 save();print('PASS layout',label,flush=True)

def save():
 (OUT/('cloud_validation.json' if URL.startswith('https') else 'local_validation.json')).write_text(json.dumps(results,indent=2))

def passed(name):
 results['interactions']=[item for item in results['interactions'] if item['test']!=name]
 results['interactions'].append({'test':name,'passed':True});save();print('PASS interaction',name,flush=True)

def bar(page,f,key,trace=0,index=0):
 page.wait_for_timeout(1000);f.locator(f'.st-key-visual_{key} .barlayer .trace').nth(trace).locator('.point path').nth(index).click(force=True);page.wait_for_timeout(1000)

def choose(f,label,value):
 box=f.get_by_role('combobox',name=label,exact=True);box.fill(value);f.get_by_role('option',name=value,exact=True).click()

def clear(page,f,index):
 f.get_by_role('button',name='Clear all selections',exact=True).click();expect(f.get_by_test_id('stMetricValue')).to_have_text(EXPECTED[index]);page.wait_for_timeout(1200)

def receive(raw):
 if not isinstance(raw,bytes):return
 try:
  msg=ForwardMsg();msg.ParseFromString(raw)
  if msg.WhichOneof('type')=='delta' and msg.delta.HasField('new_element') and msg.delta.new_element.WhichOneof('type')=='dataframe':
   d=ipc.open_stream(io.BytesIO(msg.delta.new_element.dataframe.arrow_data.data)).read_all().to_pandas()
   tables.append(d)
   if 'Case ID' in d:evidence.append(d)
 except Exception:pass

with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome')
 for width,height in ([] if os.environ.get('VERIFY_INTERACTIONS_ONLY') else [(1440,810),(1366,768)]):
  page=browser.new_page(viewport={'width':width,'height':height});page.goto(URL);end=time.time()+90
  while time.time()<end:
   try:root(page);break
   except AssertionError:page.wait_for_timeout(250)
  for index in range(8):
   f=navigate(page,index);expect(f.get_by_test_id('stMetricValue')).to_have_text(EXPECTED[index]);layout(page,f,f'{width}x{height}_page{index}')
  r=root(page);r.get_by_test_id('stSidebar').hover(position={'x':200,'y':30});r.get_by_test_id('stSidebarCollapseButton').locator('button').click()
  expect(r.get_by_test_id('stSidebar')).to_have_attribute('aria-expanded','false');expect(r.get_by_test_id('stExpandSidebarButton')).to_be_visible()
  page.screenshot(path=str(OUT/f'{width}x{height}_sidebar_collapsed.png'));r.get_by_test_id('stExpandSidebarButton').click();expect(r.get_by_test_id('stSidebar')).to_have_attribute('aria-expanded','true');expect(r.locator('.st-key-report_nav_0 button')).to_be_visible();passed(f'Native sidebar collapse and reopen {width}x{height}')
  page.close()
 page=browser.new_page(viewport={'width':1366,'height':768});page.on('websocket',lambda ws:ws.on('framereceived',receive));page.goto(URL);end=time.time()+90
 while time.time()<end:
  try:root(page);break
  except AssertionError:page.wait_for_timeout(250)
 f=navigate(page,0)
 expect(f.locator('.benchmark-reference').first).to_contain_text('63.8% (30/47)')
 expect(f.locator('.benchmark-reference').nth(1).locator('.benchmark-difference')).to_have_css('color','rgb(70, 82, 92)')
 expect(f.locator('.benchmark-reference').first.locator('.benchmark-value')).to_have_css('font-size','13px')
 expect(f.locator('.benchmark-reference').first.locator('.benchmark-value')).to_have_css('color','rgb(229, 138, 24)')
 for grain in ['Day','Month','Week']:
  choose(f,'Time granularity',grain);expect(f.locator('.visual-title',has_text=grain+' usage trend')).to_be_visible();page.wait_for_timeout(1000)
  trend=f.locator('.st-key-visual_portaltrend .js-plotly-plot').evaluate('e=>({shapes:e.layout.shapes||[],names:e.data.map(t=>t.name)})')
  assert trend['names']==['Unique users','Page views'] and len(trend['shapes'])==(1 if grain=='Week' else 0)
  if grain=='Week':assert trend['shapes'][0]['y0']==15 and trend['shapes'][0]['line']['width']==3 and trend['shapes'][0]['line']['color']==ORANGE
 passed('15 users/week exact line is weekly only; returning and duration comparisons remain neutral')
 plot=f.locator('.st-key-visual_pillars .js-plotly-plot');i=plot.evaluate('e=>e.data[0].y.indexOf("Sleep Well")');bar(page,f,'pillars',index=i);expect(f.get_by_role('combobox',name='Content pillar',exact=True)).to_have_value('Sleep Well')
 actual=float(f.get_by_test_id('stMetricValue').nth(4).inner_text().rstrip('s'));expect(f.locator('.benchmark-reference').nth(1)).to_have_text(' '.join(reference_lines('engagement',actual)),use_inner_text=True);passed('Portal pillar cross-filter recalculates illustrative peer difference');clear(page,f,0)
 f=navigate(page,1);bar(page,f,'routes',index=3);expect(f.get_by_test_id('stMetricValue').first).not_to_have_text('91')
 active=float(f.get_by_test_id('stMetricValue').nth(1).inner_text());entered=float(f.get_by_test_id('stMetricValue').first.inner_text());expect(f.locator('.benchmark-reference').first).to_have_text(' '.join(reference_lines('conversion',active/entered)),use_inner_text=True);passed('Entry-route selection recalculates conversion baseline difference');clear(page,f,1)
 f=navigate(page,3)
 expect(f.locator('.benchmark-reference')).to_contain_text('3.8 pp above reference')
 expect(f.locator('.benchmark-difference')).to_have_css('color','rgb(196, 61, 50)')
 marker=f.locator('.st-key-benchmark_card_4 .js-plotly-plot').evaluate('e=>e.layout.shapes[0].x0');assert marker==.15
 assert not f.locator('.st-key-visual_mix .js-plotly-plot').evaluate('e=>e.layout.shapes?.length||0')
 f.get_by_role('button',name='Metric Dictionary',exact=True).click();expect(f.get_by_role('combobox',name='Reference analysis',exact=True)).to_be_visible()
 end=time.time()+15
 while time.time()<end:
  if any('Metric ID' in d and 'FQ-BINARY-NEGATIVE' in set(d['Metric ID'].dropna()) for d in tables):break
  page.wait_for_timeout(100)
 else:raise AssertionError('Binary negative definition missing from Metric Dictionary')
 choose(f,'Reference analysis','Benchmark References');expect(f.get_by_role('combobox',name='Benchmark / research reference',exact=True)).to_be_visible()
 expect(f.get_by_text('Current feedback context:',exact=False)).to_contain_text('21.4% (6/28)')
 choose(f,'Benchmark / research reference','EXT-MALAYSIA-NEGATIVE · Malaysia HIV-prevention chatbot')
 expect(f.get_by_text('Participant denominator, not individual ratings.',exact=False)).to_be_visible()
 layout(page,f,'1366x768_benchmark_dictionary')
 f.get_by_role('button',name='Back to report',exact=True).click();expect(f.get_by_test_id('stMetricValue').first).to_have_text('32')
 date=f.get_by_test_id('stDateInput')
 for unit,value in [('month','06'),('day','01')]:
  segment=date.get_by_role('spinbutton',name=unit+', Reporting dates (source UTC) end date',exact=True);segment.fill(value);segment.press('ArrowRight')
 f.get_by_role('heading',name='Feedback & Quality',exact=True).click();expect(f.get_by_test_id('stMetricValue').first).to_have_text('0');expect(f.locator('.benchmark-reference')).to_contain_text('Difference: N/A')
 assert not f.get_by_test_id('stException').count();clear(page,f,3)
 passed('Negative-share comparison, binary 6/28 definition, linked research dictionary and zero denominator')
 f=navigate(page,4);choose(f,'Time granularity','Month');expect(f.locator('.visual-title',has_text='Technical latency (month, seconds)')).to_be_visible();layout(page,f,'1366x768_operations_month')
 date=f.get_by_test_id('stDateInput');date.get_by_role('spinbutton',name='month, Reporting dates (source UTC) end date',exact=True).fill('06');date.get_by_role('spinbutton',name='month, Reporting dates (source UTC) end date',exact=True).press('ArrowRight');date.get_by_role('spinbutton',name='day, Reporting dates (source UTC) end date',exact=True).fill('07');date.get_by_role('spinbutton',name='day, Reporting dates (source UTC) end date',exact=True).press('ArrowRight');f.get_by_role('heading',name='Operations & AI Quality',exact=True).click();expect(f.get_by_test_id('stMetricValue').nth(3)).not_to_have_text('125,370');page.wait_for_timeout(1200)
 values=f.get_by_test_id('stMetricValue').all_text_contents()
 for i,(key,raw) in enumerate([('availability',float(values[0].rstrip('%'))/100),('api_error',float(values[1].rstrip('%'))/100),('p95_latency',float(values[2].rstrip('s'))) ]):expect(f.locator('.benchmark-reference').nth(i)).to_have_text(' '.join(reference_lines(key,raw)),use_inner_text=True)
 latency=f.locator('.st-key-visual_latency .js-plotly-plot').evaluate('e=>({names:e.data.map(t=>t.name),p95:Array.from(e._fullData[2].y),line:e.layout.shapes[0].y0,range:e._fullLayout.yaxis.range})')
 assert latency['names']==['Average','P50','P95'] and latency['line']==2 and latency['range'][0]<=2<=latency['range'][1]
 assert max(latency['p95'])<2,latency
 passed('Date and Month filters update all SLO differences; P95 reference remains visible above low-latency samples');clear(page,f,4)
 f=navigate(page,7);plot=f.locator('[class*="st-key-matrix_Agent"] .js-plotly-plot');expect(plot).to_be_visible()
 q,e=beta_sources();facts=case_facts(q,e);expected=dimension_matrix(facts,e).set_index('Agent');observed=plot.evaluate('e=>({labels:e.data[2].text,keys:e.data[2].customdata,z:e.data[0].z})')
 assert observed['labels'][:3]==['<b>TBC</b>']*3 and observed['z'][0]==[None]*3
 for n,(agent,dimension) in enumerate(observed['keys'][3:],start=3):
  raw=expected.loc[agent,dimension];assert str(raw).split('%')[0]+'%' in observed['labels'][n] if '%' in raw else observed['labels'][n]=='N/A'
  fraction=raw.rsplit(' ',1)[-1].split('/')
  expected_rate=int(fraction[0])/int(fraction[1]) if len(fraction)==2 and int(fraction[1]) else None
  assert observed['z'][n//3][n%3]==expected_rate
 passed('Pending orange reference row preserves intensity and every original agent n/N')
 index=next(i for i,v in enumerate(observed['keys']) if v==['Information Agent','Accuracy']);plot.locator('.scatterlayer .points .point').nth(index).click(force=True);expect(f.get_by_role('combobox',name='Agent',exact=True)).to_have_value('Information Agent');expect(f.get_by_test_id('stMetricValue').first).to_have_text('9 / 9')
 # Reference row is presentation only and must not become an agent filter.
 page.wait_for_timeout(1000);plot.locator('.scatterlayer .points .point').first.click(force=True);page.wait_for_timeout(700);expect(f.get_by_role('combobox',name='Agent',exact=True)).to_have_value('Information Agent')
 evidence.clear();f.get_by_role('button',name='View Cases',exact=True).click();expect(f.get_by_role('button',name='Open case details',exact=True)).to_be_visible();end=time.time()+20
 while time.time()<end:
  if evidence and set(evidence[-1]['Case ID'])==set(q.loc[q.agentAttribution.eq('Information Agent'),'questionId']):break
  page.wait_for_timeout(100)
 else:raise AssertionError('Agent did not filter evidence')
 f.get_by_role('button',name='Back to report',exact=True).click();expect(f.get_by_role('button',name='View Cases',exact=True)).to_be_visible();clear(page,f,7);choose(f,'Question ID','BQ-009');expect(f.get_by_test_id('stMetricValue').first).to_have_text('0 / 1');page.wait_for_timeout(1000)
 observed=plot.evaluate('e=>({labels:e.data[2].text,z:e.data[0].z,missing:e.data[1].z})');assert observed['labels'][3]=='N/A' and observed['z'][1][0] is None and observed['missing'][1][0]==1;layout(page,f,'1366x768_missing_evaluation');passed('Agent click filters real evidence; reference row inert; missing Accuracy is grey N/A');clear(page,f,7)
 for index,key,expected_first in [(2,'topics','101'),(3,'reasons','32'),(5,'beta_outcomes','18'),(6,'agentrates','21')]:
  f=navigate(page,index)
  if index==2:bar(page,f,'topics',index=0);expect(f.get_by_test_id('stMetricValue').first).not_to_have_text('101')
  elif index==3:bar(page,f,key,index=0);expect(f.get_by_test_id('stMetricValue').first).to_have_text('32')
  elif index==5:bar(page,f,key,trace=1);expect(f.get_by_test_id('stMetricValue').first).to_have_text(expected_first)
  else:bar(page,f,key,index=2);expect(f.get_by_test_id('stMetricValue').first).to_have_text(expected_first)
  clear(page,f,index);passed(f'Existing page {index} chart selection and clear preserved')
 browser.close();save();print('PASS',len(results['layouts']),'layouts;',len(results['interactions']),'interaction checks',flush=True)
