"""Cache OpenF1 qualifying and race car speed samples locally, with bounded query sizes."""
from pathlib import Path
import requests, time, gzip, json, threading, concurrent.futures
from datetime import datetime
import build,sys
CACHE=Path('../pitwall-speed-cache')
lock=threading.Lock()
last=0
def get(key,nums):
 global last
 path=CACHE/f'{key}-{nums[0]}-{nums[-1]}.gz'
 if path.exists():return
 url=f'https://api.openf1.org/v1/car_data?session_key={key}&driver_number%3E{nums[0]-1}&driver_number%3C{nums[-1]+1}'
 for attempt in range(3):
  with lock:
   time.sleep(max(0,last+2.7-time.monotonic()));last=time.monotonic()
  try:
   r=requests.get(url,timeout=65)
   if r.status_code==429:
    time.sleep(max(60,int(r.headers.get('Retry-After',60))))
    continue
   if r.status_code==422 and len(nums)>1:
    m=len(nums)//2
    get(key,nums[:m]);get(key,nums[m:]);return
   if r.status_code==404: print(key,'missing',flush=True);return
   r.raise_for_status()
   data=[[d['driver_number'],round(datetime.fromisoformat(d['date']).timestamp()*1000),d['speed']] for d in r.json() if d['speed'] is not None]
   path.write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),1))
   print(path.name,len(data),flush=True);return
  except Exception as e:
   print(key,str(e)[:95],flush=True);time.sleep(8*(attempt+1))
if __name__=='__main__':
 CACHE.mkdir(exist_ok=True)
 with concurrent.futures.ThreadPoolExecutor(5) as pool:
  jobs=[]
  for year in [2026,2025]:
   c=build.Championship(year)
   for n,q,r in c.sessions():
    if '--race' in sys.argv:
     racing={a[2] for a in c.read(f"field{n}")}
     numbers=sorted({int(d[1]) for d in c.read('race-result%d'%n)[1] if d[2].split()[-1] in racing})
     groups=(len(numbers)+5)//6 if year==2025 and n>1 else (len(numbers)+6)//7
     for i in range(groups):
      group=numbers[i*len(numbers)//groups:(i+1)*len(numbers)//groups]
      jobs.append(pool.submit(get,r['session_key'],group))
     continue
    numbers=sorted({int(d[1]) for d in c.read('qualifying%d'%n)[1] if any(':' in x for x in d[4:7])})
    for i in range(0,len(numbers),9):jobs.append(pool.submit(get,q['session_key'],numbers[i:i+9]))
  for j in jobs:j.result()
