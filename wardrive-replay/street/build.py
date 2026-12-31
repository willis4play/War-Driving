"""Build wardrive-street-replay.html. The CSV/KML reader and sample trips come from globe/index.html."""
import json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
g=open(ROOT/'globe/index.html').read()
csv=g[g.index('/* ---------- CSV'):g.index('const realTime=')]
sim=g[g.index('/* ---------- simulated'):g.index('/* ---------- map drawing')]
def sub(s,a,b,n=1):
    assert s.count(a)==n,(a,s.count(a)); return s.replace(a,b)
csv='const vec=()=>[0,0,0];\n'+csv
# simulated mall walk with three stays
mall="""  drive('2026-08-08T14:00:00',[[36.1262,-115.1708],[36.1268,-115.1712],[36.1272,-115.1716]],1.2,1);
  {let t=Date.parse('2026-08-08T14:03:00Z')/1e3;const S=[[36.1273,-115.1717,14,'T-Mobile (sample)','[ESS]'],[36.1279,-115.1722,22,'Free Mall WiFi (sample)','[ESS]'],[36.1284,-115.1716,9,'Coffee Guest (sample)','[ESS]']];
   S.forEach(([la,lo,min,n,a],i)=>{const m=mac();for(let j=0;j<min*4;j++,t+=15){const x=la+(r()-.5)*1e-4,y=lo+(r()-.5)*1e-4;put(m,n,a,t,6,-42-r()*20,x,y,'WIFI');if(r()<.5)put(mac(),pick(A)+'-Shop'+(r()*90|0),'[WPA2-PSK-CCMP][ESS]',t,11,-60-r()*25,x,y,'WIFI')}
    const q=S[i+1];if(q)for(let j=1;j<8;j++,t+=12)put(mac(),pick(A)+'-Kiosk','[WPA2-PSK-CCMP][ESS]',t,1,-70,la+(q[0]-la)*j/8,lo+(q[1]-lo)*j/8,'WIFI')})}
"""
# a simulated tag on three drives and a watch on all of them, so the Insights tab has something to show
tag="""  const T='02:00:00:00:00:02',Q='02:00:00:00:00:01';let c=-1,pt_=0,n=0;const extra=[];for(const l of L.slice(2)){const q=l.split(','),t=Date.parse(q[3].replace(' ','T')+'Z');if(t-pt_>18e5){c++;n=0}if(t===pt_)continue;pt_=t;n++;const w=(m,s,g)=>extra.push([m,s,'Misc [LE]',q[3],0,'',g,q[7],q[8],0,5,'','','BLE'].join());if(n%8===0)w(Q,'My Watch (sample)',-47);if((c===0||c===2||c===4)&&n>60&&n<(c===2?420:260)&&n%3===0)w(T,'Unlabelled Tag (sample)',-64)}
  L.push(...extra);
  return L}"""
sim=sub(sim,"  return L}",tag)
k="  drive('2026-08-08T21:30:00'"
sim=sub(sim,k,mall+k)
app=open(ROOT/'street/app.js').read().replace('/*SHARED*/',csv+sim).replace('/*INSIGHTS*/',open(ROOT/'street/insights.js').read())
D=str(ROOT/'node_modules/maplibre-gl')+'/'
VER=json.load(open(D+'package.json'))['version']
ml=open(D+'dist/maplibre-gl.js').read(); ml=re.sub(r'\n//# sourceMappingURL.*','',ml); css=open(D+'dist/maplibre-gl.css').read()
H='https://tiles.openfreemap.org https://basemap.nationalmap.gov https://imagery.nationalmap.gov'
csp=f"default-src 'none'; script-src 'unsafe-inline' blob:; worker-src blob:; child-src blob:; style-src 'unsafe-inline'; img-src data: blob: {H}; connect-src data: blob: {H} http://localhost:11434"
lic=open(D+'LICENSE.txt').read().replace('--','- -')
out=f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Wardrive street replay</title><meta name="viewport" content="width=device-width,initial-scale=1">
<!-- This rule limits the page to the map servers and Ollama on this computer, so a loaded log cannot be sent anywhere else. -->
<meta http-equiv="Content-Security-Policy" content="{csp}">
<style>{css}</style></head><body>
{open(ROOT/'street/body.html').read()}
<!-- MapLibre GL JS {VER}
{lic} -->
<script>{ml}</script>
<script>
{app}</script></body></html>'''
open(ROOT/'wardrive-street-replay.html','w').write(out); print('Built wardrive-street-replay.html,',len(out),'characters')
