from fetch import *
from datetime import datetime,timedelta
def timing():
 meta()
 ss=sessions()
 print('Races',len(ss),flush=True)
 get('drivers1.json',O+'drivers?session_key='+str(ss[0][2]['session_key']),2)
 for prefix,ep in [('q','laps'),('st','stints'),('rc','race_control'),('maps','location'),('rr','session_result'),('rl','laps')]:
  for n,q,r in ss:
   key=(q if prefix in ('q','maps') else r)['session_key']
   url=O+ep+'?session_key='+str(key)
   name=prefix+str(n)+'.json'
   if prefix=='maps':
    if not Path('raw/q%d.json'%n).exists():continue
    lap=min((l for l in read('q'+str(n)) if l['driver_number']==16 and l['lap_duration'] and l['date_start'] and all(l['duration_sector_'+str(j)] for j in (1,2,3))),key=lambda l:l['lap_duration'])
    dt=datetime.fromisoformat(lap['date_start']).replace(tzinfo=None)
    url+="&driver_number=16&date%3E"+dt.isoformat()+'&date%3C'+(dt+timedelta(seconds=lap['lap_duration'])).isoformat()
    name='map%d.json'%n
   t=time.time()
   if not get(name,url):
    time.sleep(6);get(name,url)
   if time.time()-t>.08:time.sleep(max(.15,2.08-(time.time()-t)))
def results():
 site()
 official()
def newflags():
 for code in ['bh','sa']:get(code+'.png','https://flagcdn.com/w160/'+code+'.png',.5)
if __name__=='__main__':
 with ThreadPoolExecutor(3) as pool:list(pool.map(lambda f:f(),[timing,results,newflags]))
