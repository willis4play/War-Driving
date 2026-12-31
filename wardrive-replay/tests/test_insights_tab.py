"""Insights tab test: it must agree with insights/insights.py, respect KML limits, and keep addresses from the AI.
Uses simulated logs and a stand-in for Ollama on port 11434, so stop a real Ollama first."""
import atexit,json,os,subprocess,sys,tempfile,threading,time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
os.environ['TZ']='America/New_York'; time.tzset()
ROOT=Path(__file__).resolve().parent.parent; TOOL=ROOT.parent/'insights'; T=Path(tempfile.mkdtemp()); sent=[]
class Ollama(BaseHTTPRequestHandler):
  def log_message(self,*a): pass
  def out(self,code,o=None):
    self.send_response(code); og=self.headers.get('Origin','')
    if og.startswith('http://localhost'): self.send_header('Access-Control-Allow-Origin',og); self.send_header('Access-Control-Allow-Headers','content-type')
    self.end_headers(); self.wfile.write(json.dumps(o or {}).encode())
  def do_OPTIONS(self): self.out(204)
  def do_POST(self):
    b=json.loads(self.rfile.read(int(self.headers['Content-Length']))); sent.append(b); n=sum(m['role']=='assistant' for m in b['messages'])
    if b['model']=='plain' and 'tools' in b: return self.out(400,{'error':'plain does not support tools'})
    if b['model']=='plain': return self.out(200,{'message':{'role':'assistant','content':'One-shot summary.'}})
    c=[('get_overview',{}),('get_finding',{'number':0}),('get_encounters',{'device':'B-nope'}),('constructor',{})]
    self.out(200,{'message':{'role':'assistant','content':'','tool_calls':[{'function':{'name':c[n][0],'arguments':c[n][1]}}]} if n<4 else {'role':'assistant','content':'<think>x</think><img src=x> B-abcdef is worth checking.'}})
threading.Thread(target=ThreadingHTTPServer(('127.0.0.1',11434),Ollama).serve_forever,daemon=True).start()
page=(ROOT/'wardrive-street-replay.html').read_text()
for h in['https://tiles.openfreemap.org','https://basemap.nationalmap.gov','https://imagery.nationalmap.gov']: page=page.replace(h,'http://localhost:8124')
(T/'p.html').write_text(page)
for c in[['node',str(ROOT/'tests/mock-tiles.mjs')],[sys.executable,'-m','http.server','8125','--bind','127.0.0.1','-d',str(T)]]: atexit.register(subprocess.Popen(c,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).terminate)
subprocess.run([sys.executable,TOOL/'make_demo.py'],cwd=T,check=True,capture_output=True)
def tool(f): subprocess.run([sys.executable,TOOL/'insights.py',f,'--json','o.json'],cwd=T,check=True,capture_output=True); return sorted((x['level'],x['title'],x['name']) for x in json.loads((T/'o.json').read_text())['findings'])
norm=lambda t:t.replace('No name broadcast','')
(T/'k.kml').write_text('<?xml version="1.0"?><kml><Document><Placemark><name>Arlo Cam</name><description>Network ID: aa:aa:aa:00:00:01\nCapabilities: [WPA2][ESS]\nFrequency: 2437\nTimestamp: 1767225600000\nSignal: -40\nType: WIFI</description><Point><coordinates>-115.17,36.12</coordinates></Point></Placemark></Document></kml>')
time.sleep(1.5)
with sync_playwright() as p:
  b=p.chromium.launch(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
  g=b.new_context(viewport={'width':1360,'height':860},timezone_id='America/New_York').new_page(); errs=[]; g.on('pageerror',lambda e:errs.append(str(e)))
  g.goto('http://localhost:8125/p.html'); g.wait_for_timeout(4000)
  def cards(): return sorted((a.get_attribute('class').split()[0],a.locator('h3').inner_text(),norm(a.locator('.dv b').inner_text()) if a.locator('.dv').count() else '') for a in g.locator('#cards article').all())
  g.click('#t2'); s=cards(); assert ('look','Moved with you on more than one day','Unlabelled Tag (sample)') in s and ('identify','Almost always travels with you','My Watch (sample)') in s,s
  for f in['demo-travel.csv','demo-home.csv']:
    g.set_input_files('#file',T/f); g.wait_for_timeout(2500); assert g.is_visible('#cards'); assert cards()==tool(f),(cards(),tool(f))
  assert g.is_visible('#nightbox') and g.locator('#grid .hit').count()>=12; g.screenshot(path='/tmp/i_home.png')
  g.set_input_files('#file',T/'demo-travel.csv'); g.wait_for_timeout(2500); assert not g.is_visible('#nightbox')
  g.locator('#cards article',has_text='Unlabelled Tag').locator('[data-a=map]').click(); g.wait_for_timeout(3500); assert 'Nov 4' in g.inner_text('#clock'),g.inner_text('#clock'); g.screenshot(path='/tmp/i_follow.png')
  g.locator('#cards article',has_text='My Watch').locator('[data-a=mine]').click(); g.wait_for_timeout(300); assert 'My Watch' not in str(cards())
  g.click('#ask'); g.locator('#aiout').wait_for(timeout=15000); o=g.inner_text('#aiout'); assert 'not in your log' in o and '<img src=x>' in o and 'think' not in o,o
  r=[json.loads(m['content']) for m in sent[-1]['messages'] if m['role']=='tool']; assert r[0]['findings'] and r[1]['facts'] and 'error' in r[2] and 'error' in r[3],r
  g.fill('#model','plain'); g.click('#ask'); g.wait_for_timeout(1500); assert g.inner_text('#aiout')=='One-shot summary.'
  d=json.dumps(sent); assert '02:00:00:00:00' not in d and '36.1' not in d and '-115.1' not in d,'private detail reached the AI'
  g.set_input_files('#file',T/'k.kml'); g.wait_for_timeout(1500); assert 'KML keeps one point' in g.inner_text('#inotes') and cards()==[('low','Name suggests a camera, and it was close','Arlo Cam')],cards()
  g.click('#samp'); g.wait_for_timeout(2500); assert any(c[2]=='Unknown Phone' for c in cards()),cards()
  g.click('#forget'); g.goto((T/'p.html').as_uri()); g.wait_for_timeout(2500); g.click('#t2'); assert g.is_disabled('#ask') and g.is_visible('#aihelp')
  g.set_viewport_size({'width':390,'height':800}); g.wait_for_timeout(1200); assert g.evaluate('document.documentElement.scrollWidth')<=390
  assert not errs,errs; print('ok insights tab')
