"""Transparent paired comparisons, in km/h and milliseconds."""
from statistics import median, mean
from pathlib import Path
import json
BANDS=['Low','Medium','High']

def trend(points):
 # Theil-Sen slope per ten laps of tyre age. Each point is [age, race lap, ms].
 if len(points)<6:return None
 return round(10*median((y[2]-x[2])/(y[0]-x[0]) for i,x in enumerate(points) for y in points[i+1:]))

def stints(source,e):
 if not e['race']:return [],[],None
 runs=[]
 for j,driver in enumerate(e['drivers']):
  slot='D'+str(j+1)
  st=sorted([s for s in source.read('st%d'%e['n']) if s['driver_number']==int(driver['num'])],key=lambda s:s['stint_number'])
  for i,s in enumerate(st):
   start=s['lap_start']
   end=min(s['lap_end'],st[i+1]['lap_start']-1 if i+1<len(st) else len(e['race']))
   if end<start:continue
   pts=[[s['tyre_age_at_start']+r['Lap']-start+1,r['Lap'],r[slot+'Time']] for r in e['race']
        if start<=r['Lap']<=end and r['Lap']>1 and not r['Flag'] and not r[slot+'Stop'] and r['Delta'] is not None and (r['Lap']==1 or not e['race'][r['Lap']-2]['Flag'])]
   runs.append(dict(side=j,no=s['stint_number'],compound=s['compound'].title(),start=start,end=end,points=pts,rate=trend(pts)))
 candidates=[]
 for i,a in enumerate(runs):
  for j,b in enumerate(runs):
   if a['side']!=0 or b['side']!=1 or a['compound']!=b['compound'] or a['compound']=='Unknown':continue
   ages=set(x[0] for x in a['points'])&set(x[0] for x in b['points'])
   if len(ages)<6 or min(a['end'],b['end'])-max(a['start'],b['start'])<5:continue
   rates=[trend([x for x in run['points'] if x[0] in ages]) for run in (a,b)]
   candidates.append((len(ages),i,j,rates,sorted(ages)))
 matches=[];used=set()
 for count,i,j,rates,ages in sorted(candidates,reverse=True):
  if i in used or j in used:continue
  used.update([i,j]);matches.append(dict(indices=[i,j],ages=ages,rates=rates))
 pace=[round(mean(m['rates'][j] for m in matches)) for j in range(2)] if matches else None
 return runs,matches,pace

def paired(profile,drivers,k):
 laps=profile['laps'][k]
 a,b=[laps.get(tag,[]) for tag in drivers]
 return [[i,x,y] for i,(x,y) in enumerate(zip(a,b)) if x!=None and y!=None]

def enrich(year,source,teams,corners,tyres):
 profiles=[]
 for n in range(1,len(source.codes)+1):
  path=Path('profiles')/f'{year}-{n}.json'
  profile=json.loads(path.read_text()) if path.exists() else dict(zones=[],laps=[{},{},{}])
  profiles.append(profile)
  for t in teams:
   e=t['events'][n-1]
   drivers=[d['tag'] for d in e['drivers']]
   meta=dict(Year=str(year),Team=t['name'],Round=n,Track=e['track'],Driver1=drivers[0],Driver2=drivers[1])
   e['runs'],e['matches'],e['pace']=stints(source,e)
   for m in e['matches']:
    a,b=[e['runs'][i] for i in m['indices']]
    tyres.append(dict(**meta,Compound=a['compound'],Stint1=a['no'],Stint2=b['no'],Ages=len(m['ages']),AgeFrom=m['ages'][0],AgeTo=m['ages'][-1],Rate1=m['rates'][0],Rate2=m['rates'][1]))
   k=next((i for i in (2,1,0) if e['qualifying'][i]['DeltaTime']!=None and paired(profile,drivers,i)),None)
   e['comparison']=k
   e['bands']=[None]*3
   if k is None:continue
   pairs=paired(profile,drivers,k)
   for i,x,y in pairs:
    distance,band,ref=profile['zones'][i]
    corners.append(dict(**meta,Session=f'Q{k+1}',Zone=i+1,Metres=distance,Band=BANDS[band],Speed1=x,Speed2=y))
   for band in range(3):
    group=[(x,y) for i,x,y in pairs if profile['zones'][i][1]==band]
    if group:e['bands'][band]=[round(mean(col),2) for col in zip(*group)]
 return profiles

