"""Reduce the speed cache to minima on classified qualifying laps. Requires numpy."""
import json,gzip,sys
from pathlib import Path
from collections import defaultdict
from datetime import datetime
import numpy as np
import build
from bends import add_bends,bend_minimum
CACHE=Path('../pitwall-speed-cache')
OUT=Path('profiles')
def trace(samples,start,duration,race=False):
 t,v=samples
 end=start+duration
 if t[0]>start or t[-1]<end:return
 i,j=np.searchsorted(t,[start,end])
 ts=np.r_[start,t[i:j],end]
 vs=np.r_[np.interp(start,t[max(0,i-1):i+1],v[max(0,i-1):i+1]),v[i:j],np.interp(end,t[j-1:j+1],v[j-1:j+1])]
 if np.max(np.diff(ts))>2200 or (not race and vs.min()<30) or vs.max()>400:return
 dist=np.r_[0,np.cumsum(np.diff(ts)*(vs[1:]+vs[:-1])/7200)]
 return dist,vs,ts
def minima(d,v,t,zones,bends=()):
 result=[]
 original=[z for z in zones if z[0] not in bends]
 for center,band,speed in zones:
  if center in bends:
   result.append(bend_minimum(d,v,t,center));continue
  radius=min(75,min([abs(center-z[0])*.48 for z in original if center!=z[0]]+[75]))
  ids=np.flatnonzero(abs(d-center)<=radius)
  value=None
  if len(ids)>=3:
   j=ids[np.argmin(v[ids])]
   if 0<j<len(v)-1 and abs(d[j]-center)<radius*.96 and max(t[j]-t[j-1],t[j+1]-t[j])<=850 and v[j]>0:
    value=int(v[j])
  result.append(value)
 return result

def compute(c,n,q,reference=False):
 paths=list(CACHE.glob(str(q['session_key'])+'-*.gz'))
 if not paths:return
 source=defaultdict(list)
 for p in paths:
  for num,t,v in json.loads(gzip.decompress(p.read_bytes())):source[num].append((t,v))
 special=(c.year,n)==(2025,17)
 laps=c.read('fia17' if special else f'q{n}')
 starts=c.read('baku_starts') if special else {}
 profiles={}
 missing=[]
 for driver in c.read(f'qualifying{n}')[1]:
  num=int(driver[1])
  if not reference and not driver[0].isdigit():continue
  for k,clock in enumerate(driver[4:7]):
   duration=build.parse(clock)
   if not duration:continue
   matches=sorted([l for l in laps if l['driver_number']==num and round((l['lap_duration'] or 0)*1000)==duration],key=lambda a:a['lap_number'])
   lap=matches[driver[4:4+k].count(clock)]
   start=starts.get(f'{num}-{duration}') if special else round(datetime.fromisoformat(lap['date_start']).timestamp()*1000) if lap['date_start'] else None
   if len(source[num])==0:
    missing.append(num);continue
   if type(source[num])==list:source[num]=tuple(np.array(sorted(set(source[num]))).T)
   profile=trace(source[num],start,duration) if start else None
   if profile:profiles[driver[2].split()[-1],k]=profile
 if missing:
  print(c.year,n,'missing',set(missing),flush=True);return
 if len(profiles)<5:print(c.year,n,'insufficient');return
 length=np.median([d[-1] for d,v,t in profiles.values()])
 grid=np.arange(0,length,5)
 curves={key:(d*length/d[-1],v,t) for key,(d,v,t) in profiles.items() if abs(d[-1]-length)<length*.025}
 ranked={d[2].split()[-1] for d in c.read(f"qualifying{n}")[1] if d[0].isdigit()}
 refs=[np.interp(grid,d,v) for (driver,k),(d,v,t) in curves.items() if k==0 and (not reference or driver in ranked)]
 if len(refs)<5:return
 ref=np.median(refs,axis=0)
 # Align the integrated speed traces to the Q1 field shape. Lap clocks can be offset.
 aligned={}
 for key,(d,v,t) in curves.items():
  profile=np.interp(grid,d,v)
  error,shift=min((np.mean(abs(np.roll(profile,j)-ref)),j) for j in range(-60,61))
  if error>19:continue
  aligned[key]=(d+shift*5,v,t)
 curves=aligned
 if reference:
  dest=Path("reference")
  dest.mkdir(exist_ok=True)
  profile=json.loads((OUT/f"{c.year}-{n}.json").read_bytes())
  for (driver,k),(d,v,t) in curves.items():
   if driver in ranked:continue
   profile['laps'][k][driver]=minima(d,v,t,profile['zones'],profile.get('bends',[]))
  extra=[{tag:vals for tag,vals in laps.items() if tag not in ranked} for laps in profile['laps']]
  (dest/f"{c.year}-{n}.json").write_text(json.dumps(dict(ref=np.rint(ref).astype(int).tolist(),extra=extra),separators=(',',':')))
  return
 # Local lows separated by a clear speed recovery on both sides.
 candidates=[]
 for i in range(8,len(grid)-8):
  if ref[i]!=min(ref[i-8:i+9]) or ref[i]>300:continue
  prominence=min(max(ref[max(i-40,0):i]),max(ref[i+1:i+41]))-ref[i]
  if prominence>=12:candidates.append((prominence,i))
 zones=[]
 for _,i in sorted(candidates,reverse=True):
  if all(abs(i-j)>=20 for j in zones):zones.append(i)
 zones.sort()
 out={'length':round(float(length)),'zones':[],'laps':[{}, {}, {}]}
 for z,i in enumerate(zones):
  center=grid[i]
  radius=min(75,min([abs(center-grid[j])*.48 for j in zones if i!=j]+[75]))
  values={}
  for key,(d,v,t) in curves.items():
   idx=np.flatnonzero(abs(d-center)<=radius)
   if len(idx)<3:continue
   j=idx[np.argmin(v[idx])]
   if j==0 or j==len(v)-1 or abs(d[j]-center)>radius*.96:continue
   if max(t[j]-t[j-1],t[j+1]-t[j])>850:continue
   values[key]=int(v[j])
  first=[x for (driver,k),x in values.items() if k==0]
  if len(first)<len(refs)*.5:continue
  speed=float(np.median(first))
  values={key:val for key,val in values.items() if abs(val-speed)<=40}
  out['zones'].append([int(center),0 if speed<120 else 1 if speed<200 else 2,speed])
  for key in curves:
   driver,k=key
   out['laps'][k].setdefault(driver,[]).append(values.get(key))
 add_bends(out,c,n,curves,ref,ranked)
 print(c.year,n,out['length'],len(out['zones']),len(curves),[len(x) for x in out['laps']],flush=True)
 if out['zones']:
  (OUT/f'{c.year}-{n}.json').write_text(json.dumps(out,separators=(',',':')))
if __name__=='__main__':
 OUT.mkdir(exist_ok=True)
 for year in [2026,2025]:
  c=build.Championship(year)
  for n,q,r in c.sessions():
   if '--reference' in sys.argv:compute(c,n,q,True)
   elif '--force' in sys.argv or not (OUT/f'{year}-{n}.json').exists():compute(c,n,q)

