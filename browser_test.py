"""Optional UI regression test using Playwright and Edge on Windows."""
import sys
from pathlib import Path
sys.path.insert(0,'../ferrari-test-lib')
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(channel='msedge',headless=True,args=['--disable-background-networking'])
 page=b.new_page(viewport={'width':1440,'height':960},accept_downloads=True)
 page.set_default_timeout(5000)
 errors=[]
 page.on('pageerror',lambda err:(errors.append(str(err)),print(err)))
 page.goto(Path("Pitwall.html").resolve().as_uri())
 def snap(n):
  page.wait_for_timeout(420)
  if '--screens' in sys.argv:page.screenshot(path='../all'+str(n)+'.png')
 teams=page.locator('.team');flags=page.locator('.flag')
 assert teams.count()==11 and flags.count()==23
 for attempt in range(2):
  flags.first.click()
  assert page.locator('#teamWarning').is_visible() and page.locator('#detail').is_hidden()
  page.locator('#teamWarning button').click()
  teams.nth(2).click()
  if not attempt:teams.nth(2).click()
 assert page.evaluate("Array.from(picker.options).every((o,i)=>{const x=season.teams[i].color;return getComputedStyle(o).color==='rgb('+x.slice(1).match(/../g).map(v=>parseInt(v,16)).join(', ')+')'})")
 snap(1)
 page.select_option('#lineup',value='LAW')
 assert page.locator('#overview > .scroll tbody tr').count()==3
 page.locator('#openFirst').click()
 assert 'Lawson' in page.locator('.hero h1').inner_text()
 flags.nth(2).click();snap(2)
 page.select_option('#teamSwitch',index=3);snap(3)
 page.select_option('#teamSwitch',index=1);flags.first.click()
 assert '0.121' in page.locator('#stats').inner_text()
 page.locator('#chase').click()
 assert '5.602' in page.locator('#stats').inner_text()
 with page.expect_download() as d:page.locator('#download').click()
 assert len(d.value.path().read_text(encoding='utf8').splitlines())==21
 assert page.input_value('#seasonSwitch')=='2026'
 for year,nt,nf in [('2026',11,23),('2025',10,24)]:
  if year=='2025':
   page.set_viewport_size({'width':1440,'height':960})
   page.select_option('#seasonSwitch',year)
   assert page.locator('#detail').is_hidden() and page.locator('.team[aria-pressed=true]').count()==0
   assert teams.count()==nt and flags.count()==nf
   assert 'Kick Sauber' in teams.nth(8).inner_text() and 'BHR' in flags.nth(3).inner_text()
   assert page.evaluate("Array.from(document.querySelectorAll('#flags img,#teamGrid img')).every(i=>i.naturalWidth)")
   snap(6)
   flags.first.click()
   assert page.locator('#teamWarning').is_visible()
   page.locator('#teamWarning button').click()
   teams.nth(3).click()
   assert page.locator('#overview > .scroll tbody tr').count()==24
   flags.nth(16).click()
   page.locator('nav button').nth(1).click()
   snap(7)
   with page.expect_download() as d:page.locator('#download').click()
   assert '2025-R17' in d.value.suggested_filename
  if year=='2025':
   page.select_option('#teamSwitch',index=3)
   flags.nth(3).click()
   page.locator('nav button').nth(3).click()
   snap(9)
   page.locator('#chooseRun').scroll_into_view_if_needed()
   snap(10)
   with page.expect_download() as d:page.locator('#download').click()
   assert 'performance.csv' in d.value.suggested_filename
   page.locator('#home').click()
   page.locator('#year button').nth(1).click()
   assert page.locator('#landing').is_hidden()
   page.locator('.season-metrics').scroll_into_view_if_needed()
   snap(11)
   page.locator('.season-metrics tr[data-r] button').first.click()
   assert page.locator('#performance').is_visible()
  page.locator('#home').click()
  page.locator('#year button').first.click()
  page.locator('#year button').nth(2).click()
  assert page.locator('#rankPage').is_visible() and page.locator('#landing').is_hidden()
  assert page.locator('#paceMode').input_value()=='Green laps'
  snap(12)
  for tyre in ['Soft','Medium','Hard','Intermediate','Wet','Unknown','']:
   page.select_option('#rankCompound',value=tyre)
   for metric in range(3):
    page.locator('.rankLeaders button').nth(metric).click()
    assert page.evaluate('''()=>{
     const shown=[...document.querySelectorAll('.rankBoard tbody tr')].map(row=>row.dataset.entry);
     const ranked=driverList().filter(d=>d.classification[rankSort][0]!=null);
     const top=ranked.sort((a,b)=>(a.classification[rankSort][1]-b.classification[rankSort][1])*(rankSort===0?-1:1))[0];
     if(ranked.length!==document.querySelectorAll('.rankBoard > .scroll tbody tr').length)return false;
     return (!top||shown[0]===top.id)&&driverList().every(d=>d.laps===d.events.reduce((n,[i,g])=>n+g.rows.filter(r=>(!compound||r[4]===compound)&&(!rankGreen||!r[6])).length,0))
    }'''
    )
  page.select_option('#paceMode',index=0)
  page.select_option('#paceMode',index=1)
  page.locator('[data-focus="corners"]').click()
  assert page.locator('.rankLeaders').inner_text().lower().find('low speed')>=0
  page.locator('[data-focus="tyres"]').click()
  page.locator('[data-driver="VER"]').click()
  assert page.locator('#driverContent').inner_text().find('Direct comparisons')>=0
  page.locator('#closeDriver').click()
  page.evaluate("""()=>{for(let n=0;n<=season.maps.length;n++){
    rankRound=n;
    for(let k=0;k<4;k++){
     rankSession=k;
     rankSort=k;
     rankings();
     const board=$('rankPage');
     if(!n){
      for(const d of driverList()){
       const row=board.querySelector('[data-entry="'+d.id+'"]');
       if(!row||!!row.closest('#unranked')!==(d.classification[rankSort][0]==null))throw Error('eligibility '+d.id);
       if(d.classification[rankSort][0]==null&&row.cells[0].textContent.trim()!=='—')throw Error('ineligible rank '+row.cells[0].outerHTML);
      }
      if(k===2&&season.year===2026){
       if(!board.querySelector('#unranked [data-entry="ALB"]').textContent.includes('Needs 5 rounds'))throw Error('Q3 minimum');
       if(!board.querySelector('button[data-sort="2"] strong').textContent.includes('ANT'))throw Error('Q3 high winner');
      }
      if(k===3&&season.year===2026&&!board.querySelector('button[data-sort="0"] strong').textContent.includes('HUL'))throw Error('relative winner');
     }
     if(n && board.querySelectorAll('tbody tr').length!==season.teams.length*2)throw Error('missing drivers '+n);
     if(/NaN|undefined|null|Infinity/.test(board.innerText))throw Error('ranking '+n+'/'+k);
     if(n){
      raceTyres=false;rankSort=2;rankings();
      if(driverList().filter(d=>d.values[2][0]!=null).length<2)throw Error('high speed '+n+' '+k);
      raceTyres=true;
     }
     if(n && k===3 && !driverList().some(d=>d.used>0))throw Error('no speed '+n);
    }
   }rankRound=0;rankSort=0;rankings()}""")
  flags.first.click()
  assert page.locator('#rankPage tbody tr').count()==2*nt
  for k in range(4):
   page.locator('#rankSessions button').nth(k).click()
   assert page.locator('#rankPage tbody tr').count()==2*nt
  page.locator('[data-driver="HAM"]').click()
  assert page.locator('#driverDetail').is_visible()
  snap(13)
  page.locator('#backSeason').click()
  page.locator('#closeDriver').click()
  with page.expect_download() as d:page.locator('#rankExport').click()
  assert 'rankings.csv' in d.value.suggested_filename
  header=d.value.path().read_text(encoding='utf8').splitlines()[0]
  for field in ('RelativeSecondsPer10','RelativeAdjusted','RelativeWeight','RelativeCoverage','RelativeRank'):assert field in header
  for width in (360,390,680,768,900,1000,1440):
   page.set_viewport_size({'width':width,'height':900})
   assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),width
   if width==390:snap(14)
  page.locator('#year button').first.click()
  flags.first.click()
  for width in (360,390,680,768,900,1000,1440):
   page.set_viewport_size({'width':width,'height':900})
   page.select_option('#teamSwitch',index=2)
   page.locator('#home').click()
   if width==390:snap(4)
   flags.nth(2).click()
   if width==390:snap(5 if year=="2026" else 8)
   failures=page.evaluate("""()=>{let failures=[];
    for(let i=0;i<season.teams.length;i++){
     team=i;home();if(document.documentElement.scrollWidth>innerWidth)failures.push([i,'home']);
     openRace(9);
     for(const el of nav){
      if(el.hidden)continue;el.click();
      if(document.documentElement.scrollWidth>innerWidth)failures.push([i,el.textContent])
     }
    }return failures}""")
   assert not failures,(width,failures)
  for i in range(nt):
   counts=page.evaluate("""i=>{
    const check=(cond,info)=>{if(!cond)throw Error(i+' '+data.n+' '+info)};
    team=i;home();let races=0,paired=0;
    const verifyMap=(q=null)=>{
     for(const selector of q?['#circuit','#qGraph']:['#circuit']){
      const lines=document.querySelectorAll(selector+' polyline');
      check(lines.length===3,'sector count');
      lines.forEach((line,j)=>{
       const a=q?.['D1S'+(j+1)],b=q?.['D2S'+(j+1)];
       const expected=q?.DeltaTime==null||a===b?'#a1aaba':a<b?colors[0]:colors[1];
       check(line.getAttribute('stroke')===expected,selector+' sector '+j);
      });
     }
    };
    for(const f of flags.children){
     f.click();
     check(picker.selectedIndex===i,'team switch');
     check(data.drivers.every(d=>document.querySelector('.hero').innerText.includes(d.name)),'lineup');
     if(R.length){
      verifyMap();races++;paired+=R.length;
      for(const el of win){
       if(el.hidden) continue;el.click();
       for(let j=0;j<5;j++){
        $('metric').selectedIndex=j;$('metric').onchange({target:$('metric')});
        check(!/NaN|undefined|Infinity/.test($('chart').innerHTML),'bad chart '+j+' '+first+' '+last);
       }
      }
      nav[2].click();verifyMap();check($('log').tBodies[0].rows.length===2*R.length,'lap count');
      check(!/NaN|undefined|null/.test($('log').innerText),'invalid lap');
      $('driver').selectedIndex=1;logRows();check($('log').tBodies[0].rows.length===R.length,'driver filter');
     }else check(nav[0].hidden&&nav[2].hidden,'excluded');
     nav[1].click();
     for(const el of qButtons){el.click();verifyMap(Q[qButtons.indexOf(el)]);check(!/NaN|undefined|null/.test($('quali').innerText),'invalid qualifying')}
    }
     nav[3].click();
     for(const b of $('speedTabs').children){b.click();check(!/NaN|undefined|null|Infinity/.test($('cornerPanel').innerText),'bad corner')}
     if($('chooseRun'))for(const opt of $('chooseRun').options){plotLife(opt.value);check(!/NaN|undefined|null|Infinity/.test($('lifeGraph').innerHTML),'bad stint')}
    if(R.length){nav[0].click();verifyMap()}
    return [picker.value,races,paired]
   }""",i)
   print(counts,flush=True)
 page.select_option('#seasonSwitch','2026')
 assert teams.count()==11 and flags.count()==23 and 'Mercedes' in teams.first.inner_text()
 assert page.locator('#detail').is_hidden() and page.locator('.flag[aria-pressed=true]').count()==0
 page.locator('#year button').nth(2).click()
 flags.first.click()
 assert page.locator('#teamWarning').is_hidden() and page.locator('#rankPage').is_visible()
 page.select_option('#seasonSwitch','2025')
 assert page.locator('#rankPage').is_visible()
 flags.nth(1).click()
 assert 'DSQ' in page.locator('tr[data-entry="HAM"]').inner_text()
 page.reload()
 assert page.input_value('#seasonSwitch')=='2026'
 assert not errors,errors
 b.close()
