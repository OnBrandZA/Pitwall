const bands=['Low','Medium','High'],avg=a=>a.reduce((x,y)=>x+y,0)/a.length;
const signed=(x,n=1)=>(x>0?'+':'')+x.toFixed(n);
const ink=(i,x)=>'<b class="d'+(i+1)+'">'+x+'</b>';
const metricsTable=(headers,rows)=>'<div class="scroll metrics-table"><table><thead><tr>'+headers.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+rows.join('')+'</tbody></table></div>';
const metricRow=(cells,attr='')=>'<tr '+attr+'>'+cells.map(x=>'<td>'+x+'</td>').join('')+'</tr>';
const pairText=(a,fmt)=>a?a.map((v,i)=>ink(i,fmt(v))).join(' / '):'—';
const changeRate=v=>signed(v/1000,3);
const bandGuide=['Under 120','120 to under 200','200 and above'];
function fastest(profile,k,b,shared=null){
 const ids=profile.zones.flatMap((z,i)=>z[1]===b&&(!shared||shared.includes(i))?[i]:[]);
 if(!ids.length)return [];
 return Object.entries(profile.laps[k]).filter(([,v])=>ids.every(i=>v[i]!=null))
  .map(([id,v])=>[id,avg(ids.map(i=>v[i])),avg(ids.map(i=>v[i]-profile.zones[i][2]))]).sort((a,b)=>b[1]-a[1])
}
function winner(list){
 if(list.length<2)return '—';
 return list.filter(r=>r[1]===list[0][1]).map(r=>r[0]).join(' / ')+' '+list[0][1].toFixed(1)
}
function seasonSummary(t,events){
 const seasonCard=(pairs,label,tyre=false)=>{
  const valid=pairs.filter(Boolean),sign=tyre?-1:1;
  if(!valid.length)return '<div><small>'+label+'</small><strong>—</strong>No comparisons</div>';
  const wins=[0,1].map(i=>valid.filter(v=>sign*(v[i]-v[1-i])>0).length);
  const means=[0,1].map(i=>{
   const sorted=valid.map(v=>v[i]).sort((a,b)=>a-b);
   return tyre?(sorted[Math.floor((sorted.length-1)/2)]+sorted[Math.floor(sorted.length/2)])/2:avg(sorted)
  });
  return '<div><small>'+label+'</small><strong>'+pairText(means,tyre?changeRate:v=>v.toFixed(1))+'</strong>'+pairText(wins,String)+' track wins · '+valid.length+' tracks</div>'
 };
 const lines=events.map(e=>metricRow(['<button>'+pad(e.n)+' '+e.track+' ↗</button>',e.drivers.map((d,i)=>ink(i,d.tag)).join(' / '),e.comparison==null?'—':'Q'+(e.comparison+1),...e.bands.map(v=>pairText(v,x=>x.toFixed(1))),pairText(e.pace,changeRate)],'data-r="'+e.n+'"'));
 const drivers=[0,1].map(i=>ink(i,[...new Set(events.map(e=>e.drivers[i].tag))].join(' + '))).join(' / ');
 $('summaryBody').innerHTML='<div class="season-metrics"><h2>'+season.year+' · Performance summary</h2><p class="hint">'+drivers+' · Mean corner minima in km/h and median track pace change in seconds per 10 tyre laps. Each comparable track counts once. Lower pace change is better.</p><div class="metric-grid">'+bands.map((b,i)=>seasonCard(events.map(e=>e.bands[i]),b+' speed')).join('')+seasonCard(events.map(e=>e.pace),'Tyre pace',true)+'</div>'+metricsTable(['Open performance','Drivers','Session',...bands,'s / 10 laps'],lines)+'</div>'
}
let perfSession=0;
function performanceView(){
 perfSession=data.comparison??0;
 $('performance').innerHTML='<article class="card pad"><div class="row"><h2>Minimum corner speeds <small>km/h</small></h2><div class="seg" id="speedTabs">'+[1,2,3].map(k=>'<button>Q'+k+'</button>').join('')+'</div></div><div id="cornerPanel"></div></article><article class="card pad" id="lifePanel"></article>';
 const tabs=buttons($('speedTabs'),renderCorners);
 tabs[perfSession].click();
 renderLife()
}
function cornerRows(){
 const p=season.profiles[data.n-1],laps=p.laps[perfSession];
 return p.zones.map(([distance,band,ref],i)=>({distance,band,ref,values:codes.map(tag=>laps[tag]?.[i]??null)}))
}
function renderCorners(k){
 perfSession=k;
 const p=season.profiles[data.n-1],zones=cornerRows();
 const cards=bands.map((name,b)=>{
  const group=zones.filter(z=>z.band===b),shared=group.filter(z=>z.values.every(x=>x!=null));
  const means=shared.length?[0,1].map(i=>avg(shared.map(z=>z.values[i]))):null;
  const list=fastest(p,k,b,shared.length?shared.map(z=>zones.indexOf(z)):null);
  const alternate=means?[]:p.laps.flatMap((laps,j)=>j!==k&&zones.some((z,i)=>z.band===b&&codes.every(tag=>laps[tag]?.[i]!=null))?['Q'+(j+1)]:[]);
  const lead=!group.length?'No detected zones':!means?(alternate.length?'Paired data in '+alternate.join(', '):'No paired readings'):means[0]===means[1]?'Tie':ink(+(means[1]>means[0]),codes[+(means[1]>means[0])]+' +'+Math.abs(means[1]-means[0]).toFixed(1));
  return '<div><small>'+name+' speed · '+bandGuide[b]+'</small><strong>'+pairText(means,x=>x.toFixed(1))+'</strong>'+lead+(group.length?' · '+shared.length+'/'+group.length+' zones':'')+'<div class="fastest">Field best &nbsp; '+winner(list)+'</div></div>'
 }).join('');
 const rows=zones.map((z,i)=>{
  const [x,y]=z.values,lead=x==null||y==null?'—':x===y?'Tie':ink(+(y>x),codes[+(y>x)]+' +'+Math.abs(x-y));
  const bars=z.values.map((v,j)=>'<i style="background:'+colors[j]+';width:'+(v||0)/3+'%"></i>').join('');
  return metricRow(['Z'+pad(i+1),z.distance+' m',bands[z.band],z.ref,...z.values.map((v,j)=>ink(j,v??'—')),'<div class="speedbars">'+bars+'</div>',lead])
 });
 const desc=codes.map((c,i)=>ink(i,c)+' '+(Q[k]['D'+(i+1)+'Time']?time(Q[k]['D'+(i+1)+'Time']):'no valid lap')).join(' &nbsp; / &nbsp; ');
 $('cornerPanel').innerHTML='<p class="hint">'+desc+' · Mean of sampled minimum speeds in shared zones. Higher is faster.</p><div class="metric-grid three">'+cards+'</div>'+metricsTable(['Zone','From start','Band','Q1 median',...codes,'Minimum speed','Advantage'],rows)+'<details><summary>How corner speeds are measured</summary><p>Zones use Q1 speed dips and changes of direction on the circuit map. For fast bends without a speed dip, we take the lowest sampled speed within 50 m either side of the bend centre. They are ordered by estimated lap distance, not official turn numbers. Linked bends can share a zone. Q1 medians set the bands for every session. The default is the latest session with paired readings. Field best uses the same shared zones as the pair, or the full band if there are no shared zones. At least two drivers must have complete readings for that comparison. Dashes indicate missing or unreliable samples. Speeds are sampled at about 3.7 Hz and may miss the exact minimum.</p></details>'
}
function renderLife(filter=''){
 const el=$('lifePanel');
 el.innerHTML='<h2>Tyre life and pace</h2>';
 if(!data.race.length){el.innerHTML+='<p class="hint">Race excluded. Both drivers must finish for tyre comparisons.</p>';return}
 const runs=data.runs,keep=r=>!filter||r.compound===filter;
 const pairs=data.matches.filter(m=>keep(runs[m.indices[0]]));
 const matched=pairs.length?[0,1].map(i=>Math.round(avg(pairs.map(m=>m.rates[i])))):null;
 el.innerHTML+='<div class="row"><p class="hint">Field comparisons · green laps · seconds per 10 laps</p><select id="teamCompound" aria-label="Team tyre compound"><option value="">All compounds</option>'+[...new Set(runs.map(r=>r.compound))].map(c=>'<option>'+c+'</option>').join('')+'</select></div>'+teamTyreStats(filter);
 const options=pairs.map(m=>'<option value="m'+data.matches.indexOf(m)+'">'+runs[m.indices[0]].compound+' · matched stints '+m.indices.map(j=>runs[j].no).join(' / ')+'</option>').join('')+runs.map((r,i)=>keep(r)&&r.points.length?'<option value="r'+i+'">'+codes[r.side]+' · stint '+r.no+' · '+r.compound+'</option>':'').join('');
 const rows=runs.map((r,i)=>!keep(r)?'':metricRow([ink(r.side,codes[r.side]),r.no,r.compound,r.start+'–'+r.end,r.points.length?r.points[0][0]+'–'+r.points.at(-1)[0]:'—',r.points.length,r.rate==null?'—':changeRate(r.rate),r.points.length?'<button data-run="'+i+'">Plot ↗</button>':'—']));
 el.innerHTML+='<p class="hint">Teammate matched raw change · '+pairText(matched,changeRate)+' '+(matched?'seconds per 10 laps · '+pairs.length+(pairs.length===1?' matched stint pair':' matched stint pairs'):'No comparable stints')+'. Negative means gaining pace. Lower is better.</p>'+(options?'<div class="row"><h3>Time lost vs tyre age</h3><select id="chooseRun" aria-label="Tyre stint">'+options+'</select></div><div id="lifeGraph"></div>':'')+metricsTable(['Driver','Stint','Tyre','Race laps','Tyre ages','Clean laps','s / 10 laps',''],rows)+'<details><summary>Reading the tyre trends</summary><p>The three field scores use each driver’s eligible green stints. Relative management compares the change in lap-time gap against at least two other drivers on the same compound with tyre ages within three laps and six shared laps. Fuel correction adds a modelled benefit of '+changeRate(season.profiles[data.n-1].fuelMs10)+' seconds per 10 laps. The separate teammate chart uses the two drivers’ matching tyre ages. Each line starts relative to the median of the first three usable times in its selection. Hover a point for its lap and time. The stint table uses all usable laps. The paired view uses matching tyre ages on the same compound with at least six shared ages and six overlapping race laps. Each stint is matched once. The rate is the median of pairwise slopes scaled to 10 laps. Start, pit, neutralised, first post-interruption and unpaired laps are omitted. Fuel burn, traffic, weather and driving approach also affect this measure.</p></details>';
 $('teamCompound').value=filter;
 $('teamCompound').onchange=e=>renderLife(e.target.value);
 if(!options)return;
 const select=$('chooseRun');
 select.onchange=()=>plotLife(select.value);
 el.querySelectorAll('[data-run]').forEach(b=>b.onclick=()=>{select.value='r'+b.dataset.run;select.onchange()});
 select.onchange()
}
function plotLife(key){
 const n=+key.slice(1),m=key[0]==='m'?data.matches[n]:null;
 const series=(m?m.indices:[n]).map((j,i)=>{
  const r=data.runs[j],pts=r.points.filter(p=>!m||m.ages.includes(p[0])),a=pts.slice(0,3).map(p=>p[2]).sort((a,b)=>a-b);
  const base=(a[Math.floor(a.length/2)]+a[Math.floor((a.length-1)/2)])/2;
  return {side:r.side,pts:pts.map(([age,lap,ms])=>[age,lap,ms,ms-base]),rate:m?m.rates[i]:r.rate}
 });
 const all=series.flatMap(s=>s.pts),ages=all.map(a=>a[0]),values=all.map(a=>a[3]);
 const lo=Math.min(...ages),hi=Math.max(lo+1,...ages),bottom=Math.min(-250,...values),top=Math.max(250,...values);
 const x=a=>68+(a-lo)*790/(hi-lo),y=v=>20+(top-v)*196/(top-bottom);
 let svg='<svg viewBox="0 0 890 265" role="img" aria-label="Seconds lost by tyre age">';
 for(let j=0;j<=4;j++){
  const v=bottom+(top-bottom)*j/4;
  svg+='<path d="M68 '+y(v)+'h790" stroke="#343b46"/><text x="60" y="'+(y(v)+4)+'" text-anchor="end">'+signed(v/1000,2)+'</text>'
 }
 svg+='<path d="M68 '+y(0)+'h790" stroke="#a1abba" stroke-dasharray="4 4"/>';
 for(let a=lo;a<=hi;a+=Math.ceil((hi-lo)/14))svg+='<text x="'+x(a)+'" y="236" text-anchor="middle">'+a+'</text>';
 for(const s of series){
  svg+='<polyline fill="none" stroke="'+colors[s.side]+'" stroke-width="2.5" points="'+s.pts.map(([a,l,t,v])=>x(a)+','+y(v)).join(' ')+'"/>';
  for(const [a,l,t,v] of s.pts)svg+='<circle cx="'+x(a)+'" cy="'+y(v)+'" r="4" fill="'+colors[s.side]+'"><title>'+codes[s.side]+' · Lap '+l+' · Age '+a+' · '+time(t)+' · '+signed(v/1000,3)+'s</title></circle>'
 }
 $('lifeGraph').innerHTML='<p>'+series.map(s=>ink(s.side,codes[s.side]+' '+(s.rate==null?'Insufficient laps':changeRate(s.rate)+' s / 10 laps'))).join(' &nbsp; &nbsp; ')+'</p><small>Seconds from opening median · positive is slower</small><div class="life-scroll">'+svg+'<text x="460" y="259" text-anchor="middle">Tyre age (laps)</text></svg></div>'
}
function exportPerformance(){
 const rows=[['Season','Round','Circuit','Session','Driver','Zone','Distance_m','Band','Minimum_kmh','Stint','Tyre','Lap','Tyre_age','Lap_ms','Stint_ms_per_10','Matched_ms_per_10']];
 const base=[season.year,data.n,data.track];
 cornerRows().forEach((z,i)=>z.values.forEach((v,j)=>rows.push([...base,'Q'+(perfSession+1),codes[j],i+1,z.distance,bands[z.band],v,'','','','','','',''])));
 data.runs.forEach((r,i)=>r.points.forEach(([a,l,t])=>rows.push([...base,'Race',codes[r.side],'','','','',r.no,r.compound,l,a,t,r.rate,data.matches.find(m=>m.indices.includes(i)&&m.ages.includes(a))?.rates[r.side]])));
 const link=document.createElement('a');link.href=URL.createObjectURL(new Blob(['\uFEFF'+rows.map(r=>r.join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));
 link.download=codes.join('-')+'-'+season.year+'-R'+pad(data.n)+'-performance.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
