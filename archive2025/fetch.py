"""Optional download of missing cache files. The bundled snapshot builds offline."""
import time, json, sys
from pathlib import Path
from urllib.request import Request,urlopen
from concurrent.futures import ThreadPoolExecutor
J='https://api.jolpi.ca/ergast/f1/2025/'
O='https://api.openf1.org/v1/'
F='https://www.formula1.com/en/'
def get(name,url,delay=0):
 p=Path('raw')/name
 if not p.exists():
  time.sleep(delay)
  try:
   with urlopen(Request(url,headers={'User-Agent':'PitwallLocal/1.0','Accept-Encoding':'identity'}),timeout=28) as r:content=r.read()
   if name.endswith('.json'):json.loads(content)
   p.write_bytes(content)
   print(name,len(content),flush=True)
  except Exception as e:print(name,e,flush=True);return
 return json.loads(p.read_bytes()) if name.endswith('.json') else p.read_bytes()
def meta():
 for a,b in [('sessions',O+'sessions?year=2025'),('meetings',O+'meetings?year=2025'),('schedule',J),('standings',J+'constructorstandings/')]:get(a+'.json',b,.6)
def site():
 for a,b in [('order','results/2025/team'),('calendar','results/2025/races')]:get(a+'.html',F+b,1)
if __name__=='__main__' and 'meta' in sys.argv:
 with ThreadPoolExecutor(2) as pool:list(pool.map(lambda f:f(),[meta,site]))

def read(name):
 return json.loads(Path('raw',name+'.json').read_bytes())
def sessions():
 data=read("sessions")
 return [(n+1,q,r) for n,r in enumerate(sorted([s for s in data if s["session_name"]=="Race" and not s["is_cancelled"]],key=lambda s:s["date_start"])) for q in data if q["meeting_key"]==r["meeting_key"] and q["session_name"]=="Qualifying"]
def flags():
 for code in 'au cn jp us ca mc es at gb be hu nl it az my sg mx br qa ae'.split():
  get(code+'.png','https://flagcdn.com/w160/'+code+'.png',.4)

def database():
 info=get('dump.json','https://api.jolpi.ca/data/dumps/download/')
 if info:
  print(info['delayed_dumps']['csv'])
  url=info['delayed_dumps']['csv']['download_url']
  assert url.startswith('https://api.jolpi.ca/data/dumps/download/')
  get('bulk.zip',url)
def more():
 get('drivers1.json',O+'drivers?session_key='+str(sessions()[0][2]['session_key']),2.2)
 for prefix,endpoint in [('q','laps'),('rr','session_result'),('st','stints'),('rc','race_control'),('rl','laps')]:
  for n,q,r in sessions():
   if not get(prefix+str(n)+'.json',O+endpoint+'?session_key='+str((q if prefix=='q' else r)['session_key']),2.15):
    time.sleep(15)
def official():
 from bs4 import BeautifulSoup
 s=BeautifulSoup(Path('raw/calendar.html').read_bytes(),'html.parser')
 for a in ['pit-stop-summary','qualifying','race-result']:
  for n,t in enumerate(s.select('tbody tr'),1):
   url='https://www.formula1.com'+t.a['href'].replace('race-result',a)
   p=Path('raw',a+str(n)+'.json')
   if p.exists():continue
   try:
    time.sleep(.8)
    page=BeautifulSoup(urlopen(url,timeout=20).read(),'html.parser')
    rows=[[c.get_text(' ',strip=True) for c in row.select('td')] for row in page.select('tbody tr')]
    assert rows
    p.write_text(json.dumps([url,rows]))
   except Exception as e:print(n,a,e,flush=True)
if __name__=='__main__' and 'refresh' in sys.argv:
 from assets import badges,maps
 from extract import extract
 Path('raw').mkdir(exist_ok=True)
 meta()
 site()
 database()
 if not Path("raw/field23.json").exists():extract()
 official()
 flags()
 badges()
 more()
 maps()
