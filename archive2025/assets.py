from fetch import *
import re
from datetime import datetime,timedelta
def badges():
 order=Path("raw/order.html").read_text(encoding="utf8")
 urls=list(dict.fromkeys(re.findall('https://media.formula1.com/image/upload/c_lfill,w_64/q_auto/v[0-9]+/common/f1/2025/[a-z0-9]+/2025[a-z0-9]+logowhite.webp',order)))
 assert len(urls)==10
 for n,url in enumerate(urls,1):
  url=url.replace('w_64','w_256')
  get('badge%d.webp'%n,url,.45)
  get('colour%d.webp'%n,url.replace('logowhite','logo'),.45)
def maps():
 for n,q,r in sessions():
  laps=read('q'+str(n))
  a=min((l for l in laps if l['driver_number']==16 and l['lap_duration'] and l['date_start'] and all(l['duration_sector_'+str(j)] for j in (1,2,3))),key=lambda l:l['lap_duration'])
  dt=datetime.fromisoformat(a['date_start']).replace(tzinfo=None)
  url=O+"location?session_key="+str(q['session_key'])+"&driver_number=16&date%3E"+dt.isoformat()+'&date%3C'+(dt+timedelta(seconds=a['lap_duration'])).isoformat()
  if not get('map%d.json'%n,url,4):time.sleep(18)
if __name__=='__main__':
 with ThreadPoolExecutor(2) as pool:list(pool.map(lambda f:f(),[badges,maps]))
