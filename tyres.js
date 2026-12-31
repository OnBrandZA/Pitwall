// Full-grid tyre analysis. The comparison population is independent of the 10-start leaderboard rule.
let raceTyres=true, compound='';
const tyreNames=['Relative management','Raw pace change','Fuel-corrected estimate'];
const onTyres=()=>rankSession===3 && raceTyres;
const modeIndex=()=>Number(rankGreen);
const matchCompound=r=>!compound||r.compound===compound;
const tyreRuns=g=>Object.values(g.tyres).filter(matchCompound).map(t=>t.modes[modeIndex()]);
function tyreValues(g){
 const runs=tyreRuns(g);
 return tyreNames.map((_,j)=>middle(runs.map(r=>r.values[j])))
}
const fmtRate=x=>x==null?'—':changeRate(x);
function tyreBar(){
 const choices=['Soft','Medium','Hard','Intermediate','Wet','Unknown'];
 const available=new Set();
 season.profiles.forEach((p,i)=>{
  if(!rankRound||rankRound===i+1)for(const g of Object.values(p.grid))for(const r of Object.values(g.tyres))available.add(r.compound)
 });
 return '<div class="row tyreBar"><div id="rankFocus" class="seg"><button data-focus="tyres" aria-pressed="'+raceTyres+'">Tyre management</button><button data-focus="corners" aria-pressed="'+!raceTyres+'">Corner speeds</button></div>'+
 (raceTyres?'<div class="row"><label>Compound <select id="rankCompound"><option value="">All compounds</option>'+choices.map(c=>'<option value="'+c+'">'+c+(available.has(c)?'':' · no stints')+'</option>').join('')+'</select></label><select id="paceMode" aria-label="Tyre pace sample"><option>All timed laps</option><option>Green laps</option></select></div>':'')+'</div>'
}
function tyreInfo(){
 return '<details><summary>How tyre management is measured</summary><p><b>Relative management</b> measures the change in the lap-time gap over 10 laps. A positive score means the driver held pace better than peers. It does not say who was faster overall. Each comparison uses at least six common race laps on the same compound with tyre ages within three laps. We take the median advantage across at least two other drivers per stint. The same fuel correction applies to both cars and cancels out.</p>'+
 '<p><b>Raw pace change</b> is the median slope between lap times as tyres age, scaled to 10 laps. A negative value means lap times fell. <b>Fuel-corrected estimate</b> adds the estimated benefit from burning fuel. We assume '+season.fuelKg+' kg per race at '+(season.fuelPenalty/1000).toFixed(3)+' seconds per kg each lap, spread evenly over the winner’s laps. '+(rankRound?'The adjustment here is '+changeRate(season.profiles[rankRound-1].fuelMs10)+' s per 10 laps. ':'')+'The estimate still includes traffic, strategy, weather and track evolution.</p>'+
 '<p>Green laps exclude starts, identified pit laps and interruptions. All timed laps can include those effects. A raw or corrected trend needs six usable laps. Each driver’s result is the median across selected stints per race, then the median across races. GP counts show coverage for each metric. The 10-start minimum includes all compounds. A dash means too little data. Short stints remain available in driver details.</p></details>'
}
function peerTable(d){
 const matches=new Map();
 for(const [index,g] of d.events)for(const run of tyreRuns(g)){
  for(const [tag,entry] of Object.entries(run.peers)){
   if(!matches.has(tag))matches.set(tag,[]);
   matches.get(tag).push([index,...entry])
  }
 }
 if(!matches.size)return '<p class="hint">No drivers matched for six laps under these filters.</p>';
 const rows=[...matches].map(([tag,items])=>{
  const laps=items.reduce((s,a)=>s+a[2],0),pace=middle(items.map(a=>a[3])),retention=middle(items.map(a=>a[1]));
  return [laps,metricRow([tag,new Set(items.map(a=>a[0])).size,items.length,laps,changeRate(pace),changeRate(retention)])]
 }).sort((a,b)=>b[0]-a[0]).map(a=>a[1]);
 return '<h3>Direct comparisons</h3><p class="hint">Positive pace means '+d.id+' was faster. Positive retention means '+d.id+' held pace better. These are medians across matched stints, including individual matches that lack a second peer for the field score.</p>'+metricsTable(['Opponent','GP','Stints','Shared laps','Pace (s/lap)','Retention (s/10)'],rows)
}
function tyreDetail(out,d){
 const context=(compound||'All compounds')+' · '+(rankGreen?'Green laps':'All timed laps');
 out.innerHTML='<p class="hint">'+context+' · Seconds per 10 tyre laps. Higher relative management is better. Lower raw and fuel-corrected changes are better.</p>';
 if(!rankRound){
  out.insertAdjacentHTML('beforeend',metricsTable(['Circuit','Team','Result','Stints','Relative','Raw','Fuel est.'],d.events.map(([i,g])=>
   metricRow(['<button data-round="'+(i+1)+'">'+pad(i+1)+' '+season.teams[0].events[i].track+' ↗</button>',season.teams[g.team].name,g.status,tyreRuns(g).length,...tyreValues(g).map(fmtRate)])))+peerTable(d));
  out.querySelectorAll('[data-round]').forEach(b=>b.onclick=()=>{rankRound=+b.dataset.round;rankings();driverDetail(driverList().find(x=>x.id===d.id))})
 }else{
  const [i,g]=d.events[0],profile=season.profiles[i];
  const runs=Object.entries(g.tyres).filter(([,t])=>matchCompound(t));
  out.insertAdjacentHTML('beforeend','<div class="row"><b>'+d.teamText+' · '+g.status+'</b><button id="backSeason">Full season</button></div>'+
   (runs.length?metricsTable(['Stint','Compound','Laps used','Peers','Relative','Raw','Fuel est.'],runs.map(([n,t])=>{
    const m=t.modes[modeIndex()];
    return metricRow([n,t.compound,m.count,Object.keys(m.peers).length,...m.values.map(fmtRate)])
   })):'<p>No stints for this selection.</p>'));
  $('backSeason').onclick=()=>{rankRound=0;rankings();driverDetail(driverList().find(x=>x.id===d.id))};
  if(runs.length){
   const rows=g.rows.filter(r=>!compound||compound===r[4]);
   driverStints(out,{...g,rows},profile.zones,d);
   out.insertAdjacentHTML('beforeend',peerTable(d))
  }
 }
}

function teamTyreStats(filter){
 const pair=codes.map(id=>Object.values(season.profiles[data.n-1].grid[id].tyres).filter(t=>!filter||t.compound===filter));
 return '<div class="metric-grid three">'+tyreNames.map((label,i)=>{
  const values=pair.map(runs=>middle(runs.map(r=>r.modes[1].values[i])));
  return '<div><small>'+label+'</small><strong>'+pairText(values,fmtRate)+'</strong>'+(i?'Lower is better':'Higher is better')+'</div>'
 }).join('')+'</div>'
}
