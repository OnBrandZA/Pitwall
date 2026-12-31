"""Calculate per-lap corner minima for every car in the timed field."""
from corner_profiles import CACHE,trace,minima
from pathlib import Path
import numpy as np
from datetime import datetime
import build,json,gzip,sys
from collections import defaultdict
from statistics import median
OUT=Path('race_profiles')
def compute(c,n,r):
 dest=OUT/f'{c.year}-{n}.json'
 if dest.exists() and '--force' not in sys.argv:return
 ref_file=Path('reference')/dest.name
 if not ref_file.exists():return
 races=c.read(f'race-result{n}')[1]
 numbers={int(x[1]):x[2].split()[-1] for x in races}
 telemetry=list(CACHE.glob(str(r['session_key'])+'-*.gz'))
 actual={x[2] for x in c.read(f'field{n}')}
 covered=set()
 for p in telemetry:
  _,lo,hi=map(int,p.stem.split('-'))
  covered.update(tag for num,tag in numbers.items() if lo<=num<=hi)
 if actual-covered:
  print(dest.stem,'awaiting',len(actual-covered),flush=True);return
 samples=defaultdict(list)
 for p in telemetry:
  for num,t,v in json.loads(gzip.decompress(p.read_bytes())):
   if num in numbers:samples[numbers[num]].append((t,v))
 clock={(numbers.get(x['driver_number']),x['lap_number']):round(datetime.fromisoformat(x['date_start']).timestamp()*1000)
        for x in c.read(f'rl{n}') if x['date_start']}
 elapsed=defaultdict(int);offsets=defaultdict(list);laps=defaultdict(list)
 for lap,pos,tag,ms in c.read(f'field{n}'):
  if (tag,lap) in clock and lap>1:offsets[tag].append(clock[tag,lap]-elapsed[tag])
  laps[tag].append((lap,elapsed[tag],ms))
  elapsed[tag]+=ms
 epoch=median([x for seq in offsets.values() for x in seq])
 profile=json.loads((Path('profiles')/dest.name).read_bytes())
 ref=np.array(json.loads(ref_file.read_bytes())['ref'],dtype=float)
 grid=np.arange(len(ref))*5
 shapes=np.stack([np.roll(ref,i) for i in range(-30,31)])[:,::4]
 length=profile['length']
 results={};total=0
 for tag,stream in laps.items():
  result=[];results[tag]=result
  seq=np.array(sorted(set(samples[tag]))).T
  origin=median(offsets[tag]) if offsets[tag] else epoch
  for lap,prior,ms in stream:
   total+=1
   start=clock.get((tag,lap),origin+prior)
   if abs(start-origin-prior)>1200:start=origin+prior
   a=trace(seq,start,ms,True) if len(seq) and ms<300000 else None
   row=[]
   if a:
    d,v,t=a
    if .94*length<d[-1]<1.06*length:
     d=d*length/d[-1]
     curve=np.interp(grid[::4],d,v)
     # Allow slower race pace while matching the locations of braking zones.
     gain=curve.mean()/ref.mean()
     errors=np.mean(abs(shapes*gain-curve),axis=1)
     shift=int(np.argmin(errors))-30
     if min(errors)<30:
      row=minima(d-shift*5,v,t,profile['zones'],profile.get('bends',[]))
      if not any(row):row=[]
   result.append(row)
 dest.write_text(json.dumps(results,separators=(',',':')))
 print(dest.stem,sum(bool(a) for seq in results.values() for a in seq),total,'laps with speed',flush=True)
if __name__=='__main__':
 OUT.mkdir(exist_ok=True)
 for y in (2026,2025):
  source=build.Championship(y)
  for n,q,r in source.sessions():compute(source,n,r)
