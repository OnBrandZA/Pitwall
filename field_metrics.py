"""Independent driver observations. No teammate or finishing-status gate."""
from collections import defaultdict
from pathlib import Path
from statistics import median,mean
import json
from analysis_metrics import BANDS,trend

def observed(values,fn=median):
 values=[v for v in values if v is not None]
 return fn(values) if values else None

def field(source,teams,profiles,export):
 starts=defaultdict(int)
 for t in teams:
  for event in t['events']:
   for tag,result in event['finish'].items():
    if result[2]!='DNS':starts[tag]+=1
 for n,p in enumerate(profiles,1):
  stem=f'{source.year}-{n}.json'
  cached=Path('race_profiles')/stem
  speed=json.loads(cached.read_bytes())
  extra=json.loads((Path('reference')/stem).read_bytes())['extra']
  full=[dict(**s,**x) for s,x in zip(p['laps'],extra)]+[{}]
  fl=source.neutral(n)
  results={a['driver_number']:a for a in source.read(f'rr{n}')}
  laps=defaultdict(list)
  for i,pos,tag,ms in source.read(f'field{n}'):laps[tag].append((i,pos,ms))
  pits=defaultdict(set)
  for a in source.read(f'pit-stop-summary{n}')[1]:pits[int(a[1])].add(int(a[4]))
  tyres=defaultdict(list)
  for s in source.read(f'st{n}'):tyres[s['driver_number']].append(s)
  p['grid']={}
  for ti,team in enumerate(teams):
   e=team['events'][n-1]
   for side,d in enumerate(e['drivers']):
    tag=d['tag'];num=int(d['num'])
    st=sorted(tyres[num],key=lambda a:a['stint_number'])
    rows=[];by=defaultdict(list);vals=speed.get(tag,[])
    assert len(vals)==len(laps[tag]),(n,tag)
    for ix,(i,pos,ms) in enumerate(laps[tag]):
     s=next((a for a in reversed(st) if a['lap_start']<=i),None)
     age=i-s['lap_start']+1+s['tyre_age_at_start'] if s else None
     sn=s['stint_number'] if s else 0
     compound=s['compound'].title() if s else 'Unknown'
     note=fl.get(i) or ('Start' if i==1 else 'Pit in' if i in pits[num] else 'Pit out' if i-1 in pits[num] else 'Restart' if i-1 in fl else '')
     rows.append([i,pos,ms,sn,compound,age,note,vals[ix] if vals else []])
     if s:by[sn].append([age,i,ms,note])
    runs=[]
    for sn,series in by.items():
     green=[x for x in series if not x[3]]
     runs.append([sn,trend(series),trend(green)])
    full[3][tag]=[observed(row[7][i] for row in rows if row[7]) for i in range(len(p['zones']))]
    result=e['finish'][tag]
    status=result[2] if result[2] in ('DNF','DSQ','DNS','DQ','NC') else result[0]
    if results.get(num,{}).get('dnf') and status.isdigit():status+=' (DNF)'
    data=dict(starts=starts[tag],name=d['name'],team=ti,status=status,qual=e['qFinish'][tag],rows=rows,runs=runs,
       times=[x['D'+str(side+1)+'Time'] for x in e['qualifying']],sessions=[])
    p['grid'][tag]=data
  assert not set(laps)-p['grid'].keys()
  for k,group in enumerate(full):
   ref=[observed(a[i] for a in group.values()) for i in range(len(p['zones']))]
   for tag,g in p['grid'].items():
    values=group.get(tag,[])
    stats=[]
    out=dict(Year=str(source.year),Round=n,Track=e['track'],Session=['Q1','Q2','Q3','Race'][k],
        Team=teams[g['team']]['name'],Driver=tag,SeasonStarts=starts[tag],DriverName=g['name'],Result=g['status'] if k==3 else g['qual'],
        Laps=len(g['rows']) if k==3 else None,TimeMs=g['times'][k] if k<3 else None)
    for b,label in enumerate(BANDS):
     ids=[i for i,v in enumerate(values) if v!=None and p['zones'][i][1]==b]
     raw=round(mean(values[i] for i in ids),3) if ids else None
     diff=round(mean(values[i]-ref[i] for i in ids),3) if ids else None
     stats.append([raw,diff,len(ids)])
     out[label+'Kmh']=raw
     out[label+'Delta']=diff
    g['sessions'].append([values,stats])
    for j,key in [(1,'AllMs10'),(2,'GreenMs10')]:
     rate=observed(s[j] for s in g['runs']) if k==3 else None
     out[key]=round(rate) if rate is not None else None
    export.append(out)

