let team=null;
const flags=$('flags'),teamGrid=$('teamGrid');
const pad=n=>String(n).padStart(2,'0');

const label=e=>'Round '+pad(e.n)+' · '+e.name+' · '+e.track;
const picker=$('teamSwitch');
picker.onchange=()=>{const tab=view;team=picker.selectedIndex;openRace(data.n);if(!nav[tab].hidden)nav[tab].click()};
function loadTeam(i){
 const t=season.teams[i];
 if(!t.ready){
  for(const e of t.events){
   for(const key of ['race','qualifying']){
    e[key]=e[key].map(values=>Object.fromEntries(season.fields[key].map((k,j)=>[k,values[j]])));
   }
   e.circuit=season.maps[e.n-1];
  }
  t.ready=true
 }
 colors=[t.color,t.second];
 document.documentElement.style.setProperty('--first',colors[0]);
 document.documentElement.style.setProperty('--second',colors[1]);
 return t
}
const compareBlock=(name,a,b)=>'<div><small>'+name+'</small>'+letter('D1',a)+' – '+letter('D2',b)+'</div>';
const position=v=>/^\d+$/.test(v)?'P'+v:v;
const valid=v=>/^\d+$/.test(v);
const score=(events,key)=>events.reduce((counts,e)=>{
 const [a,b]=e.drivers.map(d=>key==='q'?e.qFinish[d.tag]:e.finish[d.tag][0]);
 if(valid(a)&&valid(b))counts[+(+a>+b)]++;
 return counts
},[0,0]);
function chooseTeam(i){
 team=i;
 $('overview').hidden=i===null;
 teamGrid.classList.toggle('picked',i!==null);
 [...teamGrid.children].forEach((el,j)=>el.setAttribute('aria-pressed',i===j));
 if(i===null){
  document.documentElement.style.removeProperty('--first');
  document.documentElement.style.removeProperty('--second');
  $('landingTitle').textContent='Choose a team';
  $('kicker').textContent=season.year+'   /   Constructors’ standings';
  $('selection').textContent='Choose a team for its season comparison, then select a race flag.';
  $('teamHint').firstElementChild.textContent=season.maps.length+' Grands Prix · '+season.teams.length+' teams · '+season.year+' season';
  return
 }
 const t=loadTeam(i);
 const list=[...new Map(t.events.map(e=>[e.drivers[1].tag,e.drivers[1]])).values()];
 $('kicker').textContent=t.name+'   /   '+season.year+' head-to-head';
 const select=list.length>1?'<select id="lineup" aria-label="Teammate"><option value="">Teammates</option>'+list.map(d=>'<option value="'+d.tag+'">'+d.surname+'</option>').join('')+'</select>':letter('D2',list[0].surname);
 $('landingTitle').innerHTML=letter('D1',t.events[0].drivers[0].surname)+' <span>vs</span> '+select;
 function render(){
  const filter=$('lineup')?.value;
  const events=t.events.filter(e=>!filter||filter===e.drivers[1].tag);
  const shared=events.filter(e=>e.race.length);
  const all=shared.flatMap(e=>e.race).filter(r=>r.Delta!=null);
  const ties=all.filter(x=>x.Delta===0).length;
  $('teamHint').firstElementChild.textContent=events.length+' weekends · '+shared.length+' race comparisons'+(ties?' · '+ties+' tied lap'+(ties>1?'s':''):'')+' · Select a flag or a circuit below';
  $('selection').innerHTML='<div class="compare">'+compareBlock('Qualifying',...score(events,'q'))+compareBlock('Race finishes',...score(shared,'r'))+compareBlock('Faster laps',all.filter(x=>x.Delta>0).length,all.filter(x=>x.Delta<0).length)+'</div><button id="openFirst">'+(events[0].n===1?'Australia':events[0].short)+' →</button>';
  $('openFirst').onclick=()=>openRace(events[0].n);
  overview(t,events)
 }
 if($('lineup'))$('lineup').onchange=render;
 render()
}
function visibility(landing){
 $('landing').hidden=$('year').hidden= !landing;
 picker.hidden=$('detail').hidden=$('home').hidden=$('download').hidden=document.querySelector('nav').hidden=landing;
}
function home(){
 stop();visibility(true);chooseTeam(team);
 showSection(sectionIndex);
 [...flags.children].forEach(el=>el.setAttribute('aria-pressed',false));

 window.scrollTo(0,0)
}
$('home').onclick=home;
function updateResult(){
 const f=data.finish;
 const positions=codes.map(c=>c+' '+position(f[c][0])+' ('+f[c][2]+')').join(' · ');
 const solo=data.race.slice(R.length);
 $('solo').hidden=!solo.length;
 $('solo').innerHTML=solo.map(r=>{
  const t=r.D1Time?'D1':'D2';
  const gap=(label)=>r[t+label]?r[t+label]+' '+(r[t+'To'+label]!=null?sec(r[t+'To'+label])+'s':'+'+r[t+'RearLaps']+'L'):'—';
  return '<div>Lap '+r.Lap+' · '+code(t)+' P'+r[t+'Pos']+' · '+time(r[t+'Time'])+' · '+r[t+'Tyre']+' · Ahead '+gap('Ahead')+' · Behind '+gap('Behind')+' · '+sec(r[t+'ToLead'])+'s to '+r.Leader+'</div>'
 }).join('');
 const noQ=codes.filter(c=>!valid(data.qFinish[c]));
 const qmsg=noQ.length?' No qualifying score for '+noQ.join(' and ')+'. Only valid paired times count.':'';
 if(!R.length){
  $('result').textContent='Race excluded · '+positions+'.'+qmsg;
 }else{
  const changed=tags.some((t,i)=>{
   const result=f[codes[i]],line=data.race[+result[1]-1];
   return +result[0]!==line[t+'Pos']||result[2].endsWith('s')&&!result[2].includes('lap')&&Math.round(parseFloat(result[2])*1000)!==line[t+'ToLead']
  });
  $('result').textContent=(changed||solo.length?'Official finish · '+positions+'. ':'')+(changed?'Charts use timing-line positions and gaps before classification adjustments. ':'')+(solo.length?R.length+' shared laps. Extra laps appear in the lap log.':'')+qmsg;
 }
}
function openRace(n){
 if(team===null){
  $('teamWarning').showModal();
  return
 }
 stop();
 const t=loadTeam(team);
 picker.selectedIndex=team;
 $('summaryPage').hidden=$('rankPage').hidden=true;visibility(false);data=t.events[n-1];Q=data.qualifying;R=data.race.filter(r=>r.Delta!=null);
 codes=data.drivers.map(d=>d.tag);names=data.drivers.map(d=>d.surname);
 document.querySelector('.hero h1').innerHTML=names[0]+' <span>vs</span> '+names[1];
 document.querySelector('.keys').innerHTML=data.drivers.map((d,i)=>'<span class="key"><b class="d'+(i+1)+'">'+d.num+'</b> '+d.name+'</span>').join('');
 $('driver').innerHTML='<option value="">Both drivers</option>'+tags.map(t=>'<option value="'+t+'">'+code(t)+'</option>').join('');
 tags.forEach((t,i)=>$('events').options[4+i].textContent=code(t)+' faster');
 first=1;last=current=R.length;view=0;mode=$('metric').selectedIndex=0;
 [...flags.children].forEach((el,i)=>el.setAttribute('aria-pressed',i+1===n));
 document.title=season.year+' '+data.name+' · '+names.join(' vs ')+' | Pitwall';
 document.querySelector('.hero .eyebrow').innerHTML='<span class="round">'+season.year+' &nbsp; / &nbsp; ROUND '+pad(n)+'</span> · '+data.name;
 document.querySelector('.hero').dataset.caption=data.track+' · '+data.date;
 document.querySelector('.track strong').textContent=data.track;
 document.querySelector('.track p').textContent=data.place;
 document.querySelector('.track small').textContent=data.date+' '+season.year+' · '+data.laps+' laps';
 $('official').innerHTML=['qualifying','pit-stop-summary','race-result'].map((s,i)=>'<a href="'+data.source+s+'">'+['qualifying','pit stops','race result'][i]+'</a>').join(' · ');
 if(season.year===2025&&n===17){
  $('official').innerHTML+=' &middot; <a href="https://www.fia.com/sites/default/files/2025_17_aze_f1_q0_timing_qualifyingsessionsectoranalysis_v01.pdf">FIA qualifying sectors</a>. The circuit outline uses the 2026 Baku layout';
 }
 updateResult();
 nav[0].hidden=nav[2].hidden=!R.length;
 const chosen=Q.findLastIndex(q=>q.DeltaTime!=null);
 qButtons[Math.max(0,chosen)].click();qualTable();
 controls.forEach(s=>s.selectedIndex=0);
 if(R.length){
  const pits=R.filter(r=>r.Event.includes('pit')).map(r=>r.Lap);
  const total=R.length,p=pits.length?Math.min(...pits):total,end=pits.length?Math.max(...pits):total;
  win[1].hidden=p<3||!pits.length;win[2].hidden=pits.length<2;
  ranges=[[1,total],[1,p-1],[p,end],[total-19,total]];
  win[1].textContent='L1–'+(p-1);
  win[2].textContent='Pit cycle';
  win.forEach((el,i)=>el.title='Laps '+ranges[i].join('–'));
  const phases=[...new Set(R.map(r=>r.Phase))];
  $('phase').innerHTML='<option value="">Full race</option>'+phases.map(s=>{
   const laps=R.filter(r=>r.Phase===s);
   return '<option value="'+s+'">'+s.slice(3)+' · '+laps[0].Lap+'–'+laps.at(-1).Lap+'</option>'
  }).join('');
  nav[0].click();win[0].click();
  const tail=R.slice(-20),opening=R.at(-21).Gap,finish=R.at(-1).Gap;
  const net=finish-opening,driver=names[+(net<0)],wins=tail.filter(r=>r.Delta*net>0).length;
  const lead=v=>names[+(v<0)]+' led by <b>'+sec(v)+'s</b>';
  $('recap').innerHTML='<b>Final 20 laps.</b> '+driver+' was quicker on '+wins+' of the last 20 shared laps, gaining <b>'+sec(net)+'s</b>. '+lead(opening)+' after lap '+(total-20)+'. '+lead(finish)+' at the end of lap '+total+'.';
 }else nav[1].click();
 window.scrollTo(0,0)
}
let selectedSession=0;
function updateCircuit(){
 $('circuit').innerHTML=map(view===1?Q[selectedSession]:null)
}
function session(i){
 selectedSession=i;
 if(view===1)updateCircuit();
 const q=Q[i],paired=q.DeltaTime!=null;
 const best=[1,2,3].sort((a,b)=>Math.abs(q['DeltaS'+b])-Math.abs(q['DeltaS'+a]))[0];
 const desc=paired?'The largest difference came in sector '+best+', where '+names[+(q['DeltaS'+best]<0)]+' gained '+sec(q['DeltaS'+best])+'s.':'No valid paired time in '+q.Session+'. '+tags.filter(t=>q[t+'Status']!=='Timed').map(t=>code(t)+' · '+q[t+'Status']).join(' / ');
 $('qSummary').innerHTML='<div class="row"><h2>'+q.Session+' · '+data.track+'</h2><b>'+(paired?mark(q.DeltaTime)+'s faster':'No paired time')+'</b></div>'+tags.map((t,j)=>'<div class="row"><div class="driver '+t.toLowerCase()+'"><span class="pos">'+(q[t+'Status']==='Timed'?'P'+q[t+'Rank']:q[t+'Status']==='DQ'?'DQ':'—')+'</span>'+names[j]+'</div><div class="lapTime">'+(q[t+'Time']?time(q[t+'Time']):'<small>'+q[t+'Status']+'</small>')+'</div></div>').join('')+'<p>'+desc+'</p>';
 $('qGraph').innerHTML=map(q,'qmap')+'<div style="flex:1">'+[1,2,3].map(j=>'<div class="sector">Sector '+j+'<span>'+(paired?q['DeltaS'+j]===0?'Tie':mark(q['DeltaS'+j])+'s':'—')+'</span></div>').join('')+'</div>';
 $('qCaption').textContent=paired?'Track colours show the faster driver in each sector.':'Sector colours require both drivers to set a time.'
}
const qButtons=buttons($('sessions'),session);
function qualTable(){
 $('qTable').innerHTML=Q.map(q=>tags.map(t=>'<tr><td>'+q.Session+'</td><td>'+letter(t,code(t))+'</td><td>'+(q[t+'Status']==='Timed'?'P'+q[t+'Rank']:q[t+'Status']==='DQ'?'DQ':'—')+'</td><td>'+(q[t+'Run']||'—')+'</td>'+['S1','S2','S3','Time'].map(k=>'<td>'+(q[t+k]!=null?(k==='Time'?time:sec)(q[t+k]):k==='Time'?q[t+'Status']:'—')+'</td>').join('')+'</tr>').join('')+'<tr class="delta"><td colspan="4">'+q.Session+' advantage</td>'+['S1','S2','S3','Time'].map(k=>'<td>'+(q['Delta'+k]!=null?q['Delta'+k]===0?'Tie':mark(q['Delta'+k]):'—')+'</td>').join('')+'</tr>').join('');
}
function overview(t,events){
 const rows=events.map(e=>{
  codes=e.drivers.map(d=>d.tag);
  const timed=e.race.filter(r=>r.Event==='Racing'&&r.Delta!=null);
  const head=(a,b)=>letter('D1',a)+' · '+letter('D2',b);
  const qualifying=e.qualifying.map(q=>'<td>'+(q.DeltaTime==null?'—':mark(q.DeltaTime))+'</td>').join('');
  const result=e.race.length?'<td>'+head(...codes.map(c=>position(e.finish[c][0])))+'</td><td>'+(timed.length?mark(timed.reduce((a,r)=>a+r.Delta,0)/timed.length):'—')+'</td>':'<td colspan="2" class="hint">Race excluded</td>';
  return '<tr data-r="'+e.n+'"><td><button>'+pad(e.n)+' &nbsp; '+e.track+' ↗</button></td><td>'+head(...codes)+'</td><td>'+head(...codes.map(c=>position(e.qFinish[c])))+'</td>'+qualifying+result+'</tr>'
 }).join('');
 $('overview').innerHTML='<h2>'+t.name+' · Round by round</h2><p class="hint">Head-to-head scores count pairs of classified results. Margins show the quicker driver in seconds. Mean pace excludes the start, pit laps and interruptions.</p><div class="scroll"><table><thead><tr><th>Open circuit</th><th>Drivers</th><th>Qualifying</th><th>Q1</th><th>Q2</th><th>Q3</th><th>Finish</th><th>Mean pace</th></tr></thead><tbody>'+rows+'</tbody></table></div>';

 $('overview').onclick=e=>{const row=e.target.closest('tr[data-r]');if(row)openRace(+row.dataset.r)}
}
function changeSeason(year){
 stop();
 rankRound=0;compound='';team=null;data=null;R=[];Q=[];filtered=[];ranges=[];
 season=seasons[year];
 $('seasonSwitch').value=String(year);
 flags.style.setProperty('--rounds',season.maps.length);
 flags.setAttribute('aria-label',year+' Grands Prix');
 document.querySelector('#teamHint a').href='https://www.formula1.com/en/results/'+year+'/team';
 $('jolpica').href='https://api.jolpi.ca/ergast/f1/'+year+'/';
 $('overview').replaceChildren();
 flags.innerHTML=season.teams[0].events.map(e=>'<button class="flag" title="'+label(e)+'" aria-label="'+label(e)+'" aria-pressed="false"><img alt="" src="'+season.flags[e.code]+'">'+e.short+'</button>').join('');
 teamGrid.innerHTML=season.teams.map(t=>'<button class="team" data-name="'+t.name+'" style="--team:'+t.color+'" aria-pressed="false" aria-label="'+t.name+', position '+t.rank+', '+t.points+' points"><span class="rk">'+pad(t.rank)+'</span><img alt="" src="'+t.logo+'"><span class="pts">'+t.points+' <small>PTS</small></span><span class="tname">'+t.name+'</span></button>').join('');
 picker.innerHTML=season.teams.map(t=>'<option style="color:'+t.color+';background-color:#181b21">'+t.name+'</option>').join('');
 [...teamGrid.children].forEach((el,i)=>el.onclick=()=>chooseTeam(team===i?null:i));
 [...flags.children].forEach((el,i)=>el.onclick=()=>{if(sectionIndex===2){rankRound=i+1;rankings();return}const keep=sectionIndex===1||team!==null&&!$('detail').hidden&&view===3;openRace(i+1);if(team!==null&&keep)nav[3].click()});
 home()
}
$('seasonSwitch').onchange=e=>changeSeason(e.target.value);
changeSeason(2026);
