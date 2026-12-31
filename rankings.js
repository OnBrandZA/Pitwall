let sectionIndex=0,rankRound=0,rankSession=3,rankSort=0,rankGreen=true;
const sectionNames=['Head to head','Performance summary','Driver rankings'];
const sessionNames=['Q1','Q2','Q3','Race'];
const sectionTabs=buttons($('year'),showSection);
function showSection(i){
 sectionIndex=i;
 sectionTabs.forEach((b,j)=>b.setAttribute('aria-pressed',j===i));
 ['landing','summaryPage','rankPage'].forEach((id,j)=>$(id).hidden=j!==i);
 document.title='Pitwall · '+season.year+' '+sectionNames[i];
 $('home').textContent=i===1?'‹ Summary':'‹ Teams';
 [...flags.children].forEach(b=>b.setAttribute('aria-pressed',false));
 if(i===1)teamSummary();
 if(i===2)rankings();
 window.scrollTo(0,0)
}
function teamSummary(){
 $('summaryPage').innerHTML='<div class="row"><div><div class="eyebrow round">'+season.year+' / TEAMMATES</div><h1>Performance summary</h1></div><div class="row"><select id="summaryTeam" aria-label="Summary team"><option value="">Choose a team</option>'+season.teams.map((t,i)=>'<option value="'+i+'" style="color:'+t.color+'">'+t.name+'</option>').join('')+'</select><span id="summaryMate"></span></div></div><div id="summaryBody" class="card pad"></div>';
 const menu=$('summaryTeam');
 menu.value=team??'';
 menu.onchange=()=>{chooseTeam(menu.value===''?null:+menu.value);teamSummary()};
 if(team===null){
  $('summaryBody').innerHTML='<h2>Choose a team to compare its drivers</h2><p class="hint">Select a constructor above or use Driver rankings for the full grid.</p><div id="quickTeams">'+season.teams.map((t,i)=>'<button data-team="'+i+'" style="color:'+t.color+'">'+t.name+'</button>').join('')+'</div>';
  $('quickTeams').onclick=e=>{if(e.target.dataset.team!=null){menu.value=e.target.dataset.team;menu.onchange()}};
  return
 }
 const t=loadTeam(team);menu.style.color=t.color;
 const others=[...new Set(t.events.map(e=>e.drivers[1].tag))];
 if(others.length>1)$('summaryMate').innerHTML='<select id="summaryFilter" aria-label="Summary teammate"><option value="">All teammates</option>'+others.map(d=>'<option>'+d+'</option>').join('')+'</select>';
 const render=()=>seasonSummary(t,t.events.filter(e=>!$('summaryFilter')?.value||$('summaryFilter').value===e.drivers[1].tag));
 if($('summaryFilter'))$('summaryFilter').onchange=render;
 render();
 $('summaryBody').onclick=e=>{const row=e.target.closest('[data-r]');if(row){openRace(+row.dataset.r);nav[3].click()}}
}
const present=a=>a.filter(v=>v!=null);
function middle(a){
 const v=present(a).sort((a,b)=>a-b);
 return v.length?(v[Math.floor((v.length-1)/2)]+v[Math.floor(v.length/2)])/2:null
}
function average(a){const v=present(a);return v.length?avg(v):null}
const fix=(x,n=1)=>x==null?'—':x.toFixed(n);
const paceValue=g=>middle(g.runs.map(x=>x[rankGreen?2:1]));
const rankTitle=()=>rankRound?season.teams[0].events[rankRound-1].track:'Full season';
const metricNames=['Low speed','Medium speed','High speed','Tyre pace'];
function driverList(){
 const result=new Map();
 season.profiles.forEach((p,i)=>{
  if(rankRound&&rankRound!==i+1)return;
  for(const [id,g] of Object.entries(p.grid)){
   if(!result.has(id))result.set(id,{id,name:g.name,events:[],teams:new Set()});
   const d=result.get(id);d.events.push([i,g]);d.teams.add(g.team)
  }
 });
 return [...result.values()].map(d=>{
  const list=d.events.map(x=>x[1]);
  d.starts=list[0].starts;
  const key=onTyres()?'T'+modeIndex()+compound:sessionNames[rankSession];
  d.classification=season.standings[key][d.id];
  d.values=bands.map((_,j)=>{
   const a=list.map(g=>g.sessions[rankSession][1][j]);
   return [average(a.map(x=>x[0])),average(a.map(x=>x[1])),present(a.map(x=>x[0])).length]
  });
  if(onTyres()){
   const rates=list.map(tyreValues);
   d.values=tyreNames.map((_,i)=>{
    const v=present(rates.map(a=>a[i]));return [middle(v),middle(v),v.length]
   })
  }
  const rows=list.flatMap(g=>g.rows).filter(r=>!onTyres()||!compound||r[4]===compound);
  d.laps=onTyres()&&rankGreen?rows.filter(r=>!r[6]).length:rows.length;
  d.sampled=rows.filter(r=>r[7].length).length;
  d.stints=list.reduce((n,g)=>n+tyreRuns(g).length,0);
  d.used=onTyres()?d.values[rankSort][2]:list.filter(g=>g.sessions[rankSession][0].some(v=>v!=null)).length;
  d.color=season.teams[list.at(-1).team].color;
  d.teamText=[...d.teams].map(i=>season.teams[i].name).join(' / ');
  return d
 })
}
function scoreOrder(list,b){
 if(!rankRound)return list.map(d=>[d,d.classification[b][0]])
  .sort(([a,x],[b,y])=>(x??999)-(y??999)||a.id.localeCompare(b.id));
 const score=d=>d.values[b][1];
 const sorted=[...list].sort((a,c)=>score(a)==null?score(c)==null?a.id.localeCompare(c.id):1:score(c)==null?-1:(score(a)-score(c))*(onTyres()&&b>0?1:-1)||a.id.localeCompare(c.id));
 let rank=0;
 return sorted.map((d,i)=>{
  if(i===0||score(d)!==score(sorted[i-1]))rank=i+1;
  return [d,score(d)==null?null:rank]
 })
}
function sampleBadge(result){
 const [,,,level,reason,gp,stints]=result;
 const sample=(onTyres()&&compound?stints+' stints / ':'')+gp+' GP';
 return '<span class="sample '+level+'">'+level+' · '+sample+'</span>'+(reason==='Eligible'?'':'<small>'+reason+'</small>')
}
function seasonNotes(count){
 const rule=onTyres()?(compound?'5 valid stints across 3 races':'5 races'):[10,7,5,10][rankSession]+' '+sessionNames[rankSession]+' sessions';
 return '<p class="hint"><b>'+count+' eligible</b> · Minimum 10 GP starts and '+rule+' with data for this metric. Bold scores are weighted. Measured values appear below.</p>'+
 '<details><summary>How sample size affects the ranking</summary><p>Each metric counts only rounds with a measurement. For one tyre compound we count valid stints and also require three distinct races. Coverage is high from 15 observations, moderate from 8 to 14 and limited from 5 to 7. A missed minimum means insufficient coverage.</p>'+
 '<p>Weight = n / (n + 5), where n is the observation count. With 5 observations a score keeps 50% of its difference from the baseline. With 20 it keeps 80%. The baseline is zero for speed differences and relative management. For raw and fuel-corrected changes it is the median of eligible drivers. These labels describe sample size, not a probability. Individual rounds use the measured results.</p></details>'
}
function rankings(){
 if(rankSort>2)rankSort=0;
 [...flags.children].forEach((b,i)=>b.setAttribute('aria-pressed',rankRound===i+1));
 const race=rankSession===3,tyre=onTyres(),metrics=tyre?tyreNames:bands.map(b=>b+' speed');
 const list=driverList(),sorted=scoreOrder(list,rankSort);
 const lapCount=list.reduce((v,d)=>v+d.laps,0),sampleCount=list.reduce((v,d)=>v+d.sampled,0);
 const caution=tyre&&!list.some(d=>d.values[rankSort][0]!=null)?'<p class="coverage">No qualifying stints for this selection. Try another compound or sample.</p>':race&&!tyre&&sampleCount<lapCount*.6?'<p class="coverage">Limited telemetry · '+sampleCount+' of '+lapCount+' laps have usable corner readings. All timed laps remain available in driver details.</p>':'';
 const leaders=metrics.map((m,i)=>{
  const first=scoreOrder(list,i).filter(x=>x[1]===1).map(x=>x[0]);
  const value=rankRound?first[0]?.values[i][1]:first[0]?.classification[i][1];
  const coverage=!rankRound&&first.length===1?sampleBadge(first[0].classification[i]):'';
  const amount=value==null?(rankRound?'No measurements':'No eligible drivers'):
    (tyre?(rankRound?changeRate(value):signed(value,3))+' s / 10 laps':signed(value,2)+' km/h vs field')+(rankRound?'':' · weighted');
  return '<button data-sort="'+i+'" aria-pressed="'+(rankSort===i)+'"><small>'+m+'</small><strong>'+ (first.length>3?first.length+' tied':first.map(d=>'<span style="color:'+d.color+'">'+d.id+'</span>').join(' / ')||'—')+'</strong>'+amount+coverage+'</button>'
 }).join('');
 const eligible=sorted.filter(([,r])=>rankRound||r!=null);
 const reserves=sorted.filter(([,r])=>!rankRound&&r==null);
 const makeLine=([d,rank])=>{
  const g=d.events[0][1];
  const status=rankRound?(race?g.status:(g.times[rankSession]?time(g.times[rankSession]):'—')+(g.qual==='DQ'?' · DQ':'')):sampleBadge(d.classification[rankSort]);
  const scores=metrics.map((m,i)=>{
   const [v,delta,n]=d.values[i];
   if(!rankRound){
    const [place,score,,,,gp]=d.classification[i];
    const observed=v==null?'':tyre?changeRate(v):signed(delta,2);
    return (place==null?'—':signed(score,tyre?3:2))+'<small>'+(v==null?'No data':observed+' · '+gp+' GP')+'</small>'+
      (v!=null&&!tyre?'<small>'+fix(v)+' km/h</small>':'')
   }
   if(v==null)return '—';
   const coverage=rankRound?(tyre?'':' · '+g.sessions[rankSession][1][i][2]+' zones'):' · '+n+' GP';
   return tyre?changeRate(v)+'<small>s / 10 laps'+coverage+'</small>':signed(delta,2)+'<small>'+fix(v)+' km/h'+coverage+'</small>'
  });
  return metricRow([rank==null?'—':pad(rank),'<button data-driver="'+d.id+'" style="--driver:'+d.color+'">'+d.name+' <small>'+d.teamText+(rankRound?'':' · '+d.starts+(d.starts===1?' start':' starts'))+'</small>'+(rankRound?'':'<span class="mobileSample">'+status+'</span>')+'</button>',status,...(race?[d.laps+'<small>'+(tyre?d.stints+' stints':d.sampled+' sampled')+'</small>']:[]),...scores],'data-entry="'+d.id+'"')
 };
 const head=metrics.map((m,i)=>'<button data-sort="'+i+'">'+m+(rankSort===i?(tyre&&i>0?' ↑':' ↓'):'')+'</button>');
 const headers=['Rank','Driver',rankRound?(race?'Result':'Time'):'Coverage',...(race?['Laps']:[]),...head];
 const extra=reserves.length?'<details id="unranked"><summary>Unranked · insufficient coverage ('+reserves.length+')</summary>'+metricsTable(headers,reserves.map(makeLine))+'</details>':'';
 $('rankPage').innerHTML='<div class="row"><div><div class="eyebrow round">'+season.year+' / '+rankTitle()+'</div><h1>Driver rankings</h1></div><div class="row"><select id="rankTrack" aria-label="Rankings circuit"><option value="0">Full season</option>'+season.teams[0].events.map(e=>'<option value="'+e.n+'">'+pad(e.n)+' · '+e.track+'</option>').join('')+'</select><div id="rankSessions" class="seg">'+sessionNames.map((s,i)=>'<button data-session="'+i+'" aria-pressed="'+(rankSession===i)+'">'+s+'</button>').join('')+'</div><button id="rankExport">Export CSV</button></div></div>'+
 (race?tyreBar():'')+'<div class="rankLeaders three">'+leaders+'</div>'+
 '<div class="card rankBoard"><div class="row"><h2>'+sessionNames[rankSession]+' · '+metrics[rankSort]+(tyre?' (s / 10 laps)':' (km/h)')+'</h2>'+'</div>'+
 (rankRound?'':seasonNotes(eligible.length))+'<p class="hint">'+(rankRound?'All '+list.length+' drivers. ':'')+'Select a driver for '+(rankRound?'zone speeds and lap data':'round-by-round results')+'. '+(tyre?(rankSort===0?'Positive means better pace retention than matched peers. Higher is better.':'Lower is better. Negative means lap times fell after the selected adjustment.'):'Higher is better. Speed differences are relative to the field median in each zone.')+'</p>'+
 caution+(tyre?tyreInfo():'<details><summary>How rankings work</summary><p>Low is below 120 km/h, medium is 120 to under 200 and high is 200 or more, fixed from Q1. Qualifying uses each session’s recorded classified lap where available. Race uses the median of sampled minimum speeds at each zone across all measurable laps. Zones use Q1 speed dips and changes in track direction, including fast bends with little braking. For those bends the minimum is sampled within 50 m of the bend centre. Zone numbers follow lap order and can differ from official turns. Readings are approximate.</p><p>For each zone we subtract that session’s field median, then average the differences within each band. Each track with data has equal weight. The smaller values show actual average minimum speeds. Coverage counts vary. Season rankings require 10 Grand Prix starts across all teams. Retirements and post-race disqualifications count as starts. Non-starts do not. All drivers contribute to field medians and remain eligible at individual rounds. A dash indicates a missing measurement or an unranked result.</p><p>Tyre pace is the median stint trend in seconds per 10 tyre laps, then the median by track for the season. A trend needs six readings in a stint. All timed laps includes pit and safety car laps. Green laps removes the start, identified pit laps and interruptions from the tyre trend only. Weather, fuel and traffic also affect pace.</p></details>')+
 metricsTable(headers,eligible.map(makeLine))+extra+'</div>';
 const chosenColumn=(race?5:4)+rankSort;
 $('rankPage').querySelectorAll('tr').forEach(row=>row.children[chosenColumn-1].classList.add('chosenColumn'));
 $('rankTrack').value=rankRound;
 $('rankTrack').onchange=e=>{rankRound=+e.target.value;rankings()};
 if(tyre){
  $('rankCompound').value=compound;
  $('rankCompound').onchange=e=>{compound=e.target.value;rankings()};
  $('paceMode').selectedIndex=Number(rankGreen);$('paceMode').onchange=e=>{rankGreen=!!e.target.selectedIndex;rankings()}}
 $('rankPage').onclick=e=>{
  const b=e.target.closest('button'),tr=e.target.closest('[data-entry]');
  if(tr)driverDetail(list.find(d=>d.id===tr.dataset.entry));
  else if(b?.dataset.sort!=null){rankSort=+b.dataset.sort;rankings()}
  else if(b?.dataset.focus){raceTyres=b.dataset.focus==='tyres';rankSort=0;rankings()}
  else if(b?.dataset.session!=null){rankSession=+b.dataset.session;rankSort=0;rankings()}
  else if(b?.id==='rankExport')rankCSV(sorted)
 }
}
function addSeasonScores(table,sorted){
 if(rankRound)return;
 const names=onTyres()?['Relative','Raw','FuelCorrected']:bands;
 const fields=['Rank','Adjusted','Observations','Coverage','Eligibility','Rounds','ValidStints','Weight','Baseline'];
 table[0].push(...names.flatMap(name=>fields.map(field=>name+field)));
 sorted.forEach(([d],i)=>table[i+1].push(...d.classification.flat()))
}
function rankCSV(sorted){
 if(onTyres()){
  const table=[['Season','Scope','RankMetric','Rank','Driver','Team','SeasonStarts','Compound','Sample','Laps','Stints','RelativeSecondsPer10','RelativeGP','RawSecondsPer10','RawGP','FuelCorrectedSecondsPer10','CorrectedGP','AssumedKg','SecondsPerKg']];
  for(const [d,r] of sorted)table.push([season.year,rankTitle(),tyreNames[rankSort],r,d.name,d.teamText,d.starts,compound||'All',rankGreen?'Green':'All timed',d.laps,d.stints,...d.values.flatMap(([v,_,n])=>[v==null?null:v/1000,n]),season.fuelKg,season.fuelPenalty/1000]);
  addSeasonScores(table,sorted);
  saveGrid(table,'tyres-'+(compound||'all')+'-rankings');return
 }
 const rows=[['Season','Scope','Session','RankMetric','Rank','Driver','Team','SampledGP','Entries','SeasonStarts','SeasonEligible','RaceLaps','RaceLapsWithSpeeds',...bands.flatMap(b=>[b+'Kmh',b+'VsField',b+'GP'])]];
 for(const [d,r] of sorted)rows.push([season.year,rankTitle(),sessionNames[rankSession],metricNames[rankSort],r,d.name,d.teamText,d.used,d.events.length,d.starts,d.classification[rankSort][0]!=null?'Yes':'No',rankSession===3?d.laps:null,rankSession===3?d.sampled:null,...d.values.slice(0,3).flat()]);
 addSeasonScores(rows,sorted);
 saveGrid(rows,'rankings')
}
function saveGrid(rows,title){
 const link=document.createElement('a');
 link.href=URL.createObjectURL(new Blob(['\uFEFF'+rows.map(r=>r.map(v=>'"'+String(v??'').replaceAll('"','""')+'"').join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));
 link.download='Pitwall-'+season.year+'-'+(rankRound?'R'+pad(rankRound):'season')+'-'+sessionNames[rankSession]+'-'+title+'.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
$('closeDriver').onclick=()=>$('driverDetail').close();
function driverDetail(d){
 const k=rankSession,race=k===3;
 $('driverHeading').textContent=d.name+' · '+sessionNames[k]+' · '+rankTitle();
 const out=$('driverContent');
 if(onTyres()){
  tyreDetail(out,d);
  $('driverDetail').showModal();$('driverDetail').scrollTop=0;return
 }
 if(!rankRound){
  out.innerHTML='<p class="hint">Select a circuit to see individual zones'+(race?', tyre stints and every completed lap':'')+'. Speeds in km/h.</p>'+metricsTable(['Circuit','Team',race?'Result':'Time',...bands,...race?['Laps','s / 10 laps']:[]],d.events.map(([i,g])=>metricRow(['<button data-round="'+(i+1)+'">'+pad(i+1)+' '+season.teams[0].events[i].track+' ↗</button>',season.teams[g.team].name,race?g.status:g.times[k]?time(g.times[k]):'—',...g.sessions[k][1].map(a=>fix(a[0])),...race?[g.rows.length,paceValue(g)==null?'—':changeRate(paceValue(g))]:[]])));
  out.querySelectorAll('[data-round]').forEach(b=>b.onclick=()=>{rankRound=+b.dataset.round;rankings();driverDetail(driverList().find(x=>x.id===d.id))})
 }else{
  const g=d.events[0][1],p=season.profiles[rankRound-1],z=p.zones;
  const speeds=g.sessions[k][0];
  out.innerHTML='<div class="row"><p class="hint">'+d.teamText+' · '+(race?g.status+' · '+g.rows.length+' timed laps':g.times[k]?time(g.times[k]):'No recorded time')+'</p><button id="backSeason">Full season</button></div>'+
   metricsTable(['Zone','Distance','Band','Minimum km/h','Field median',...(race?['Sampled laps']:[])],z.map(([x,b],i)=>metricRow(['Z'+pad(i+1),x+' m',bands[b],fix(speeds[i]),fix(middle(Object.values(p.grid).map(a=>a.sessions[k][0][i]))),...race?[g.rows.filter(r=>r[7][i]!=null).length]:[]])));
  $('backSeason').onclick=()=>{rankRound=0;rankings();driverDetail(driverList().find(x=>x.id===d.id))};
  if(race&&g.rows.length)driverStints(out,g,z,d)
 }
 $('driverDetail').showModal();$('driverDetail').scrollTop=0
}
function driverStints(out,g,z,d){
 const groups=[...new Set(g.rows.map(r=>r[3]))];
 out.insertAdjacentHTML('beforeend','<div class="row"><h3>Time lost vs tyre age</h3><select id="gridStint" aria-label="Driver stint">'+groups.map(n=>'<option value="'+n+'">Stint '+n+' · '+g.rows.find(r=>r[3]===n)[4]+'</option>').join('')+'</select><button id="allLaps">Export laps</button></div><div id="gridTrace"></div>');
 $('allLaps').onclick=()=>saveGrid([['Lap','Position','TimeMs','Stint','Tyre','Age','Event',...z.map((_,i)=>'Z'+pad(i+1)+'Kmh')],...g.rows.map(r=>[...r.slice(0,7),...z.map((_,i)=>r[7][i])])],d.id);
 $('gridStint').value=groups.reduce((best,n)=>g.rows.filter(r=>r[3]===n).length>g.rows.filter(r=>r[3]===best).length?n:best);
 const plot=()=>{
  const no=+$('gridStint').value,rows=g.rows.filter(a=>a[3]===no),rate=g.runs.find(a=>a[0]===no)?.[rankGreen?2:1];
  const base=middle(rows.slice(0,3).map(r=>r[2])),diff=rows.map(r=>(r[2]-base)/1000);
  const lo=Math.min(-.1,...diff),hi=Math.max(.1,...diff),x=i=>45+660*i/Math.max(1,rows.length-1),y=v=>16+118*(hi-v)/(hi-lo);
  $('gridTrace').innerHTML='<p class="hint">'+(rate==null?'No six-lap trend':'Raw '+changeRate(rate)+' s / 10 laps')+' · Time change from the opening three-lap median. All laps shown.</p>'+
  '<svg viewBox="0 0 740 164" role="img" aria-label="Lap time change by tyre age"><path stroke="#758094" stroke-dasharray="4 4" d="M45 '+y(0)+'h660"/><text x="0" y="16">'+signed(hi)+'</text><text x="0" y="134">'+signed(lo)+'</text><polyline fill="none" stroke="'+d.color+'" stroke-width="2" points="'+diff.map((v,i)=>x(i)+','+y(v)).join(' ')+'"/>'+rows.map((r,i)=>'<circle r="3" fill="'+d.color+'" cx="'+x(i)+'" cy="'+y(diff[i])+'"><title>Lap '+r[0]+' · '+signed(diff[i],3)+'s</title></circle>'+(i%Math.ceil(rows.length/12)===0?'<text x="'+x(i)+'" y="156">'+(r[5]??'—')+'</text>':'')).join('')+'</svg>'+
   metricsTable(['Lap','Age','Time','Loss (s)','Position','Event'],rows.map((r,i)=>metricRow([r[0],r[5]??'—',time(r[2]),signed(diff[i],3),r[1],r[6]||'Racing'])))
 };
 $('gridStint').onchange=plot;plot()
}
