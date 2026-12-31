"""Import test for both pages, using made-up files and stand-in map tiles. Nothing leaves this machine.
Needs: npm install, pip install playwright, playwright install chromium"""
import atexit,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent; T=tempfile.mkdtemp()
pm=lambda n,d,c:f'<Placemark>\n<name><![CDATA[{n}]]></name>\n<description><![CDATA[{d}]]></description><styleUrl>#red</styleUrl>\n<Point>\n<coordinates>{c}</coordinates></Point>\n</Placemark>\n'
app='<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2"><Document><Style id="red"></Style><Folder><name>Wifi Networks</name>\n'
app+=pm('T-Mobile A&B','Network ID: aa:aa:aa:00:00:01\nCapabilities: [ESS]\nFrequency: 5180\nTimestamp: 1767225600000\nTime: 2025-12-31T19:00:00-0500\nSignal: -51\nRoamingCOIs: \nType: WIFI\nEncryption: Unknown\n','-115.17170,36.12730')
app+=pm('(no SSID)','Network ID: aa:aa:aa:00:00:02\nCapabilities: [WPA2-PSK-CCMP][ESS]\nFrequency: 2437\nTimestamp: 1767225660000\nTime: x\nSignal: -70\nType: WIFI\nEncryption: WPA2\n','-115.17180,36.12740')
app+=pm('zero','Network ID: aa:aa:aa:00:00:03\nCapabilities: [ESS]\nFrequency: 2437\nTimestamp: 0\nTime: 1970-01-01T00:00:00+0000\nSignal: -70\nType: WIFI\n','0.0,0.0')
app+='</Folder>\n<Folder><name>Bluetooth Networks</name>\n'+pm('Buds','Network ID: aa:aa:aa:00:00:04\nCapabilities: Misc [LE]\nFrequency: 7936\nTimestamp: 1767225720000\nTime: x\nSignal: -60\nService: \nType: BLE','-115.17190,36.12750')+'</Folder>\n</Document></kml>'
open(T+'/app.kml','w').write(app)
srv='<?xml version="1.0"?><kml><Document><Folder>'+''.join(f'<Placemark><name>cafe &amp; {i}</name><open>1</open><description>Network ID: 2A:A4:3C:4F:{i>>8:02X}:{i&255:02X}\nEncryption: {["WPA2","None","WEP","Unknown"][i%4]}\nTime: 2024-02-08T18:{i//60%60:02d}:{i%60:02d}.000-08:00\nSignal: -80.0\nAccuracy: 12.0\nType: WIFI</description><Point><coordinates>{-115.17-i*1e-6},{36.12+i*2e-6}</coordinates></Point></Placemark>' for i in range(3000))+'</Folder></Document></kml>'
open(T+'/srv.kml','w').write(srv)
with zipfile.ZipFile(T+'/srv.kmz','w',zipfile.ZIP_DEFLATED) as z: z.writestr('doc.kml',srv)
open(T+'/other.kml','w').write('<?xml version="1.0"?><kml><Document><Placemark><name>x</name><Point><coordinates>1,2</coordinates></Point></Placemark></Document></kml>')

open(T+'/a.csv','w').write('WigleWifi-1.4,x\nMAC,SSID,AuthMode,FirstSeen,Channel,RSSI,CurrentLatitude,CurrentLongitude,AltitudeMeters,AccuracyMeters,Type\naa:bb:cc:00:00:01,"Smith, <b>Home</b>",[WPA2-PSK-CCMP][ESS],2025-03-01 10:00:00,6,-70,40.0,-75.0,10,5,WIFI\naa:bb:cc:00:00:02,x,[ESS],2025-03-01 10:01:10,6,-60,0,0,10,5,WIFI\n')
page=(ROOT/'wardrive-street-replay.html').read_text()
for h in['https://tiles.openfreemap.org','https://basemap.nationalmap.gov','https://imagery.nationalmap.gov']: page=page.replace(h,'http://localhost:8124')
Path(T+'/street.html').write_text(page)
for cmd in[['node',str(ROOT/'tests/mock-tiles.mjs')],[sys.executable,'-m','http.server','8123','--bind','127.0.0.1','-d',str(ROOT/'globe')]]:
  atexit.register(subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).terminate)
time.sleep(1.5)
CASES=[(['app.kml'],'3 devices, 1 trip.'),(['srv.kml'],'3,000 devices, 1 trip.'),(['srv.kmz'],'3,000 devices, 1 trip.'),(['a.csv'],'1 devices, 1 trip.'),(['a.csv','app.kml'],'4 devices, 2 trips.')]
N=str(ROOT/'node_modules')
with sync_playwright() as p:
  b=p.chromium.launch(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
  for url in['http://localhost:8123/index.html',Path(T+'/street.html').as_uri()]:
    g=b.new_context(timezone_id='America/New_York').new_page(); errs=[]; g.on('pageerror',lambda e:errs.append(str(e)))
    g.route('**/d3.min.js',lambda r:r.fulfill(path=N+'/d3/dist/d3.min.js')); g.route('**/topojson-client.min.js',lambda r:r.fulfill(path=N+'/topojson-client/dist/topojson-client.min.js')); g.route('**/fonts.googleapis.com/**',lambda r:r.fulfill(body='',content_type='text/css'))
    g.goto(url); g.wait_for_timeout(2500)
    for files,want in CASES:
      g.set_input_files('#file',[T+'/'+f for f in files]); g.wait_for_timeout(1800); got=g.inner_text('#src'); assert got.endswith(want),(files,got)
    g.set_input_files('#file',T+'/other.kml'); g.wait_for_timeout(800); assert 'No WiGLE data' in g.inner_text('#msg')
    if url.startswith('file'):
      g.click('#t1'); g.fill('#q','t-mobile'); g.wait_for_timeout(500); g.click('#hits button'); g.locator('#near li').first.wait_for(timeout=20000); c=g.inner_text('#card'); assert 'T-Mobile A&B' in c and 'Mock Phones' in c and '7:00' in c,c
    assert not errs,errs; print('ok',url.split('/')[-1])
