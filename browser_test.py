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
 assert page.locator('#overview tbody tr').count()==3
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
   assert page.locator('#overview tbody tr').count()==24
   flags.nth(16).click()
   page.locator('nav button').nth(1).click()
   snap(7)
   with page.expect_download() as d:page.locator('#download').click()
   assert '2025-R17' in d.value.suggested_filename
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
    if(R.length){nav[0].click();verifyMap()}
    return [picker.value,races,paired]
   }""",i)
   print(counts,flush=True)
 page.select_option('#seasonSwitch','2026')
 assert teams.count()==11 and flags.count()==23 and 'Mercedes' in teams.first.inner_text()
 assert page.locator('#detail').is_hidden() and page.locator('.flag[aria-pressed=true]').count()==0
 page.select_option('#seasonSwitch','2025')
 page.reload()
 assert page.input_value('#seasonSwitch')=='2026'
 assert not errors,errors
 b.close()
