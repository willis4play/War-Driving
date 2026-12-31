{
const $=i=>document.getElementById(i),RAD=Math.PI/180,EARTH=6371000,calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';'),fmt=n=>n.toLocaleString('en-US'),p2=n=>String(n).padStart(2,'0');
const COL=['#0b63a5','#a8551b','#4b4b8f'],TYPES=['Wi-Fi','Bluetooth','Cell'],on=[true,true,true],ROUTE='#d6127e';
const when_=t=>{const d=new Date(t*1e3),z=$('zone').value==='local'?undefined:'UTC';return[d.toLocaleDateString('en-US',{timeZone:z,month:'short',day:'numeric',year:'numeric'}),d.toLocaleTimeString('en-US',{timeZone:z,hour:'numeric',minute:'2-digit'})]},day=t=>when_(t)[0],hm=t=>when_(t)[1];
let data=null,clock=0,playing=false,ready=false,last=0,cur=-1,sel=[],si=0,due=0,dirty=true,sat=false,job=0,solid=[];
/*SHARED*/
function stopsOf(obs,trips){let i=0;for(const T of trips){T.stops=[];let g=null;const end=()=>{if(g&&g.t1-g.t0>=240)T.stops.push({t0:g.t0,t1:g.t1,lo:g.lo,la:g.la,acc:g.acc/g.n})};
  for(;i<obs.length&&obs[i][0]<=T.t1;i++){const o=obs[i];if(g&&dist([0,g.lo,g.la],o)<50){g.n++;g.lo+=(o[1]-g.lo)/g.n;g.la+=(o[2]-g.la)/g.n;g.acc+=o[3];g.t1=o[0]}else{end();g={t0:o[0],t1:o[0],lo:o[1],la:o[2],n:1,acc:o[3]}}}end()}}
const realTime=a=>{const T=data.trips[tripAt(a)];return Math.min(T.t1,T.t0+a-T.off)};
function tripAt(a){let i=data.trips.length-1;while(i&&data.trips[i].off>a)i--;return i}
const upto=(n,get,a)=>{let lo=0,hi=n;while(lo<hi){const m=lo+hi>>1;get(m)<=a?lo=m+1:hi=m}return lo};
function here(){const R=data.route,n=upto(R.length,i=>R[i][0],clock);if(!n)return null;const a=R[n-1],b=R[n];if(!b||b[4])return[a[5],a[6]];const f=(clock-a[0])/(b[0]-a[0]||1);return[a[5]+(b[5]-a[5])*f,a[6]+(b[6]-a[6])*f]}
const seekTo=t=>{let i=data.trips.length-1;while(i&&data.trips[i].t0>t)i--;const T=data.trips[i];return T.off+Math.max(0,Math.min(T.t1,t)-T.t0)};

/* ---------- map ---------- */
const FC=f=>({type:'FeatureCollection',features:f}),line=c=>({type:'Feature',properties:{},geometry:{type:'MultiLineString',coordinates:c}}),pt=(c,p={})=>({type:'Feature',properties:p,geometry:{type:'Point',coordinates:c}});
const map=new maplibregl.Map({container:'map',style:'https://tiles.openfreemap.org/styles/liberty',center:[-98,34],zoom:2,maxPitch:70,attributionControl:{compact:false}});
map.addControl(new maplibregl.NavigationControl({visualizePitch:true}),'top-right');map.addControl(new maplibregl.ScaleControl({unit:'imperial'}),'bottom-left');
const passJs=d=>{const q=$('q').value.trim().toLowerCase(),s=$('sec').value;return on[d.k]&&(!q||d.n.includes(q))&&(!s||(s==='clash'?!!d.clash:d.sec===s))};
function filter(limit){const f=['all',['<=',['get','a'],limit],['in',['get','k'],['literal',[0,1,2].filter(k=>on[k])]]],q=$('q').value.trim().toLowerCase(),s=$('sec').value;if(q)f.push(['in',q,['get','n']]);if(s==='clash')f.push(['==',['get','c'],1]);else if(s)f.push(['==',['get','s'],s]);return f}
map.on('style.load',()=>{
  map.setProjection({type:'globe'});
  /* photos go above every road and building shape, but below the labels */
  const LS=map.getStyle().layers,sym=LS.slice(LS.findLastIndex(l=>l.type!=='symbol')+1)[0]?.id;solid=LS.filter(l=>l['source-layer']==='building').map(l=>l.id);
  map.setSky({'sky-color':'#7db8e8','horizon-color':'#eef4f7','fog-color':'#eef4f7','sky-horizon-blend':.6,'horizon-fog-blend':.6,'fog-ground-blend':.85,'atmosphere-blend':['interpolate',['linear'],['zoom'],0,1,5,1,8,0]});
  map.addSource('usgs',{type:'raster',tiles:['https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}'],tileSize:256,maxzoom:16,attribution:'Imagery: USGS The National Map'});
  map.addSource('naip',{type:'raster',tiles:['https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPPlus/ImageServer/exportImage?bbox={bbox-epsg-3857}&bboxSR=3857&imageSR=3857&size=512,512&format=jpgpng&f=image'],tileSize:512,minzoom:15,maxzoom:18,attribution:'USGS, USDA'});
  map.addLayer({id:'sat',type:'raster',source:'usgs',layout:{visibility:'none'}},sym);
  map.addLayer({id:'sharp',type:'raster',source:'naip',minzoom:15.5,layout:{visibility:'none'}},sym);
  for(const s of['past','now','dots','new','ring','marks','meet','home','me'])map.addSource(s,{type:'geojson',data:FC([]),...(s==='dots'?{maxzoom:17}:{})});
  const L=(id,source,type,paint,x={})=>map.addLayer({id,source,type,paint,...x}),K=['match',['get','k'],0,COL[0],1,COL[1],COL[2]],Z=(a,b)=>['interpolate',['linear'],['zoom'],10,a,18,b];
  for(const s of['past','now']){L(s+'c',s,'line',{'line-color':'#fff','line-width':Z(4,9)},{layout:{'line-cap':'round','line-join':'round'}});L(s,s,'line',{'line-color':ROUTE,'line-width':Z(2.5,5)},{layout:{'line-cap':'round','line-join':'round'}})}
  L('dots','dots','circle',{'circle-color':K,'circle-radius':Z(1.8,6),'circle-stroke-color':'#fff','circle-stroke-width':['interpolate',['linear'],['zoom'],15,0,18,1.5]},{minzoom:9,filter:['==',['get','a'],-1]});
  L('new','new','circle',{'circle-color':K,'circle-radius':Z(3,8),'circle-stroke-color':'#fff','circle-stroke-width':1.5,'circle-opacity':['get','f']},{minzoom:9});
  L('ringf','ring','fill',{'fill-color':ROUTE,'fill-opacity':.14});L('ringl','ring','line',{'line-color':ROUTE,'line-width':2,'line-dasharray':[2,2]});
  L('marks','marks','circle',{'circle-radius':7,'circle-color':ROUTE,'circle-stroke-color':'#fff','circle-stroke-width':2.5},{maxzoom:9});
  L('meet','meet','circle',{'circle-radius':Z(5,11),'circle-color':'#ffd400','circle-opacity':.55,'circle-stroke-color':'#13242e','circle-stroke-width':1.5});
  L('home','home','circle',{'circle-radius':8,'circle-color':'#13242e','circle-stroke-color':'#ffd400','circle-stroke-width':3});
  L('me','me','circle',{'circle-radius':9,'circle-color':ROUTE,'circle-stroke-color':'#fff','circle-stroke-width':3.5});
  ready=true;push();if(home)put('home',FC([pt(home)]));if(first){first=false;setTimeout(()=>{if(!touched)goTrip(1,false)},1200)}});
let first=true,touched=false,fails=0;map.getCanvas().addEventListener('pointerdown',()=>touched=true);
map.on('error',e=>{if(!ready&&++fails===1){$('msg').textContent='The street map did not load. Check your internet connection or firewall, then reload.';$('clock').textContent='No map'}});
const put=(s,d)=>map.getSource(s).setData(d);
function push(){if(!ready||!data)return;put('dots',FC(data.dv.map((d,i)=>pt([d.lo,d.la],{i,k:d.k,a:Math.round(data.at[i]),s:d.sec,c:d.clash?1:0,n:d.n}))));put('marks',FC(data.trips.map((T,i)=>pt([(T.box[0]+T.box[2])/2,(T.box[1]+T.box[3])/2],{i}))));cur=-1;dirty=true;due=0}
const coords=(i,a)=>{const R=data.route,T=data.trips[i],c=[];for(let j=T.r;j<R.length&&(j===T.r||!R[j][4])&&R[j][0]<=a;j++)c.push([R[j][5],R[j][6]]);return c};
function paint(now){
  const i=tripAt(clock),h=here(),c=coords(i,clock);if(i!==cur){cur=i;put('past',FC([line(data.trips.slice(0,i).map((_,j)=>coords(j,Infinity)).filter(x=>x.length>1))]));lists()}
  if(h)c.push(h);put('now',FC(c.length>1?[line([c])]:[]));put('me',FC(h?[pt(h)]:[]));
  const win=playing?Math.max(60,+$('speed').value*1.2):0,n1=upto(data.N,j=>data.at[j],clock),n0=upto(data.N,j=>data.at[j],clock-win),f=[];
  if(win)for(let j=Math.max(n0,n1-600);j<n1;j++){const d=data.dv[j];if(passJs(d))f.push(pt([d.lo,d.la],{k:d.k,f:.35+.65*(1-(clock-data.at[j])/win)}))}put('new',FC(f));
  if(now>due||!playing){due=now+400;map.setFilter('dots',filter(clock));const s=[0,0,0];for(let j=0;j<n1;j++)if(passJs(data.dv[j]))s[data.dv[j].k]++;s.forEach((v,k)=>$('n'+k).textContent=fmt(v));hist()}
  const t=realTime(clock);$('clock').textContent=day(t)+'  '+hm(t);$('scrub').value=clock/data.total*1e4;$('scrub').setAttribute('aria-valuetext',$('clock').textContent);$('play').textContent=playing?'Pause':clock>=data.total?'Replay':'Play'}
function hist(){const c=$('hist'),D=devicePixelRatio||1,w=c.clientWidth,h=c.clientHeight,g=c.getContext('2d');c.width=w*D;c.height=h*D;g.scale(D,D);
  const cs=n=>{c.style.color=`var(--${n})`;return getComputedStyle(c).color},A=cs('route'),B=cs('bar'),I=cs('ink'),n=Math.max(20,w/5|0),b=new Float64Array(n);data.dv.forEach((d,i)=>{if(passJs(d))b[Math.min(n-1,data.at[i]/data.total*n|0)]++});const m=Math.max(1,...b),at=clock/data.total*w;
  b.forEach((v,i)=>{const x=i*w/n,q=v?Math.max(2,v/m*(h-14)):1;g.fillStyle=x<=at?A:B;g.fillRect(x,h-q,w/n-1,q)});g.fillStyle=I;g.globalAlpha=.5;for(const T of data.trips)if(T.off)g.fillRect(T.off/data.total*w-1,0,2,h);g.globalAlpha=1;if(focus!=null)for(const t of ins.found[focus].times){const x=seekTo(t[0])/data.total*w;g.fillStyle='#13242e';g.fillRect(x-4,0,8,12);g.fillStyle='#ffd400';g.fillRect(x-2.5,0,5,10.5)}g.fillStyle=I;g.fillRect(Math.min(w-3,Math.max(0,at-1.5)),0,3,h)}
function tick(now){const dt=Math.min(.1,(now-last)/1e3);last=now;
  if(playing&&data&&ready&&!map.isEasing()){const i=tripAt(clock);clock=Math.min(data.total,clock+dt*+$('speed').value);if(clock>=data.total){playing=false}
    if($('follow').checked){const n=tripAt(clock),h=here();if(n!==i)goTrip(n,false);else if(h&&map.getZoom()>9){const c=map.getCenter(),k=calm?1:Math.min(1,dt*4);map.jumpTo({center:[c.lng+(h[0]-c.lng)*k,c.lat+(h[1]-c.lat)*k]})}}dirty=true}
  if(dirty&&ready&&data){dirty=false;paint(now)}requestAnimationFrame(tick)}
function goTrip(i,seek=true){const T=data.trips[i],b=T.box;if(seek)clock=T.off;map.fitBounds([[b[0],b[1]],[b[2],b[3]]],{padding:60,maxZoom:17,duration:calm?0:2200});dirty=true}

/* ---------- places ---------- */
const settle=()=>new Promise(r=>{let done=false;const f=()=>{if(!done){done=true;r()}};map.once('idle',f);setTimeout(f,9000)});
function near(lo,la,max){const m=new Map();for(const f of map.querySourceFeatures('openmaptiles',{sourceLayer:'poi'})){const n=f.properties['name:en']||f.properties.name;if(!n||f.geometry.type!=='Point')continue;const c=f.geometry.coordinates,d=dist([0,lo,la],[0,...c]);if(d<=max&&!(m.has(n)&&m.get(n).d<=d))m.set(n,{n,d,k:String(f.properties.subclass||f.properties.class||'').replace(/_/g,' ')})}return[...m.values()].sort((a,b)=>a.d-b.d)}
const circle=(lo,la,r)=>({type:'Feature',properties:{},geometry:{type:'Polygon',coordinates:[Array.from({length:49},(_,i)=>{const a=i/48*2*Math.PI;return[lo+r*Math.cos(a)/EARTH/RAD/Math.cos(la*RAD),la+r*Math.sin(a)/EARTH/RAD]})]}});
const ft=m=>Math.round(m*3.28084/5)*5+' ft';
async function places(lo,la,acc,fly){
  const me=++job,box=$('near'),r=Math.max(10,acc||0);put('ring',FC([circle(lo,la,r)]));
  if(fly){const w=settle();map.flyTo({center:[lo,la],zoom:Math.max(17.5,map.getZoom()),duration:calm?0:1800});await w}
  else if(map.getZoom()<14){box.innerHTML='<p class="s">Zoom in or pick this from the list to look up places.</p>';return}else if(!map.areTilesLoaded())await settle();
  if(me!==job||!$('near'))return;const P=near(lo,la,Math.max(75,r*1.5)).slice(0,6),in_=P.filter(p=>p.d<=r).length;
  $('near').innerHTML=P.length?`<ol>${P.map(p=>`<li><b>${esc(p.n)}</b>, ${ft(p.d)}${p.k?', '+esc(p.k):''}</li>`).join('')}</ol><p class="s">${acc?`GPS was good to about ${ft(r)} (the circle). ${in_>1?`${in_} of these fall inside it, so any could be right.`:in_?'Only the first falls inside it, so it is the likeliest. Indoors, GPS can be further off than it claims.':'None fall inside it, so treat these as guesses.'}`:'The log has no GPS accuracy here, so treat these as guesses.'}</p>`:'<p class="s">The map lists no named places within about 250 ft.</p>'}
const close=()=>{sel=[];job++;$('card').hidden=true;if(ready)put('ring',FC([]))};
function card(html){$('card').innerHTML='<button id="shut" aria-label="Close details">✕</button>'+html;$('card').hidden=false;$('shut').onclick=close}
function device(fly){const d=data.dv[sel[si]],m=$('mask').checked,S={open:'Open',wep:'WEP',wpa:'WPA or WPA2',wpa3:'WPA3 or OWE',unk:'Not recorded'},rows=[['Address',m?'Hidden':d.mac],['Type',TYPES[d.k]],...(d.k?[]:[['Security',S[d.sec]],['Channel',d.ch]]),['Best signal',d.sig+' dBm'],[d.kml?'Logged':d.k?'First seen':'Strongest at',day(d.k?d.t:d.tb)+', '+hm(d.k?d.t:d.tb)]];
  if(d.clash)rows.push(['Check','Open network sharing a name with a secured one nearby. Could be a guest setup or an impostor.']);
  card(`<b>${esc(m?'Name hidden':d.ssid||'No name broadcast')}</b><dl>${rows.map(r=>`<dt>${r[0]}</dt><dd>${esc(r[1])}</dd>`).join('')}</dl>${d.k?'':'<h3>Where you were at that moment</h3><div id="near"><p class="s">Looking up places</p></div>'}${sel.length>1?`<button id="next">Next device here (${si+1} of ${sel.length})</button>`:''}`);
  if(sel.length>1)$('next').onclick=()=>{si=(si+1)%sel.length;device()};
  if(d.k){job++;put('ring',FC([]));if(fly)map.flyTo({center:[d.lo,d.la],zoom:17})}else places(d.lo,d.la,d.acc,fly)}
function stop(s){playing=false;clock=seekTo(s.t0);dirty=true;sel=[];card(`<b>Stopped for ${Math.round((s.t1-s.t0)/60)} min</b><dl><dt>When</dt><dd>${day(s.t0)}, ${hm(s.t0)} to ${hm(s.t1)}</dd></dl><h3>Places nearby</h3><div id="near"><p class="s">Looking up places</p></div>`);places(s.lo,s.la,s.acc,true)}
map.on('click',e=>{if(!ready||!data)return;const b=[[e.point.x-7,e.point.y-7],[e.point.x+7,e.point.y+7]],mk=map.queryRenderedFeatures(b,{layers:['marks']})[0];if(mk)return goTrip(mk.properties.i);
  const ids=[...new Set(map.queryRenderedFeatures(b,{layers:['dots']}).map(f=>f.properties.i))].sort((x,y)=>data.dv[x].k-data.dv[y].k||data.dv[y].sig-data.dv[x].sig).slice(0,60);if(!ids.length)return close();sel=ids;si=0;device()});

/* ---------- lists and controls ---------- */
function lists(){const i=tripAt(clock);
  $('trips').innerHTML=data.trips.map((T,j)=>{const m=Math.round((T.t1-T.t0)/60),mi=T.m/1609.34;return`<button data-i="${j}" aria-current="${i===j}"><b>${day(T.t0)}, ${hm(T.t0)}</b>${m>=60?(m/60|0)+' h '+m%60:m} min, ${mi<10?mi.toFixed(1):fmt(Math.round(mi))} mi, ${fmt(T.n)} new devices</button>`}).join('');
  const S=data.trips[i].stops;$('stops').innerHTML=S.map((s,j)=>`<button data-i="${j}"><b>${hm(s.t0)}</b>Stayed ${Math.round((s.t1-s.t0)/60)} min. Look up places</button>`).join('')||'<p class="s">No stops of 4 minutes or more.</p>'}
function hits(){const q=$('q').value.trim(),s=$('sec').value;$('found').hidden=!q&&!s;if(!q&&!s||!data)return;const H=[];let n=0;data.dv.forEach((d,i)=>{if(passJs(d)){n++;if(H.length<60)H.push(i)}});$('fh').textContent=n?`${fmt(n)} found${n>60?', first 60 shown':''}`:'Nothing found';
  $('hits').innerHTML=H.map(i=>{const d=data.dv[i];return`<button data-i="${i}"><b>${esc($('mask').checked?'Name hidden':d.ssid||d.mac)}</b>${day(d.t)}, ${hm(d.t)}, ${TYPES[d.k]}</button>`}).join('')}
const refresh=()=>{hits();dirty=true;due=0};let qt;
$('q').oninput=()=>{clearTimeout(qt);qt=setTimeout(refresh,180)};$('sec').onchange=refresh;
$('hits').onclick=e=>{const b=e.target.closest('button');if(!b||!ready)return;playing=false;const i=+b.dataset.i,d=data.dv[i];clock=Math.max(data.at[i],seekTo(d.tb));dirty=true;sel=[i];si=0;device(true)};
$('stops').onclick=e=>{const b=e.target.closest('button');if(b&&ready)stop(data.trips[tripAt(clock)].stops[+b.dataset.i])};
$('trips').onclick=e=>{const b=e.target.closest('button');if(!b||!ready)return;close();$('follow').checked=true;goTrip(+b.dataset.i);playing=true};
$('types').innerHTML=TYPES.map((n,k)=>`<button data-k="${k}" aria-pressed="true" style="--c:${COL[k]}"><b id="n${k}">0</b>${n}</button>`).join('');
$('types').onclick=e=>{const b=e.target.closest('button');if(!b)return;const k=+b.dataset.k;on[k]=!on[k];b.setAttribute('aria-pressed',on[k]);refresh()};
$('mask').onchange=()=>{drawInsights();hits();if(sel.length)device()};$('zone').onchange=()=>{drawInsights();lists();hits();if(sel.length)device();dirty=true};
$('play').onclick=()=>{if(!data||!ready)return;if(clock>=data.total){clock=0;goTrip(0)}playing=!playing;touched=true;if(playing&&$('follow').checked&&map.getZoom()<9)goTrip(tripAt(clock),false);dirty=true};
$('scrub').oninput=e=>{if(!data)return;touched=true;clock=e.target.value/1e4*data.total;const h=ready&&here();if($('follow').checked&&h&&map.getZoom()>9)map.jumpTo({center:h});dirty=true};
map.on('dragstart',()=>{if(playing)$('follow').checked=false});
$('world').onclick=()=>{playing=false;touched=true;dirty=true;map.flyTo({zoom:2,pitch:0,bearing:0})};
$('tilt').onclick=()=>{const t=map.getPitch()<10;map.easeTo({pitch:t?55:0,bearing:t?-20:0})};map.on('pitchend',()=>$('tilt').setAttribute('aria-pressed',map.getPitch()>10));
$('sat').onclick=()=>{if(!ready)return;sat=!sat;for(const l of['sat','sharp'])map.setLayoutProperty(l,'visibility',sat?'visible':'none');for(const l of solid)map.setLayoutProperty(l,'visibility',sat?'none':'visible');$('sat').setAttribute('aria-pressed',sat)};
/*INSIGHTS*/
function show(p){data=build(p);stopsOf(p.obs,data.trips);let r=-1;data.route.forEach((q,j)=>{if(q[4])data.trips[++r].r=j});data.dv.forEach(d=>d.n=(d.ssid+' '+d.mac).toLowerCase());if(ready)close();clock=data.total;lists();hits();push();logs=p.obs;runInsights()}
let busy=false;
async function load(files){if(busy||!files.length)return;busy=true;touched=true;const p=parser();
  try{await readLogs(files,p,n=>$('msg').textContent=`Reading ${n}%`);const{rows,bad}=p.stat();$('zone').value='local';home=null;homeSet=false;only='';
    playing=false;show(p);$('src').textContent=`Showing ${files.length>1?files.length+' files':files[0].name}: ${fmt(data.N)} devices, ${fmt(data.trips.length)} trip${data.trips.length===1?'':'s'}.`;$('msg').textContent=`Read ${fmt(rows)} sightings.${bad?` Skipped ${fmt(bad)} without a usable time or position.`:''} Pick a trip or search a name.${p.kml?' KML keeps one point per network, so its route and stops are a rough sketch.':''}`;if(ready)goTrip(data.trips.length-1,false);tab('ins')
  }catch(e){$('msg').textContent='Could not open that file. '+e.message}busy=false;$('file').value=''}
$('open').onclick=()=>$('file').click();$('file').onchange=e=>load([...e.target.files]);addEventListener('dragover',e=>e.preventDefault());addEventListener('drop',e=>{e.preventDefault();load([...e.dataTransfer.files])});addEventListener('resize',()=>{dirty=true;due=0});
const p0=parser();for(const l of sample())p0.line(l);show(p0);clock=data.trips[1].off+(data.trips[1].t1-data.trips[1].t0)*.7;requestAnimationFrame(tick);
}
