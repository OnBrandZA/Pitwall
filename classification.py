"""Season results only. No eligibility gate on individual weekends."""
from collections import defaultdict
from statistics import median,mean

K=5
MINIMUM={'Q1':10,'Q2':7,'Q3':5,'Race':10,'Tyres':5}
COMPOUNDS=['','Soft','Medium','Hard','Intermediate','Wet','Unknown']
SESSIONS=('Q1','Q2','Q3','Race')
CORNERS=['Low speed','Medium speed','High speed']
TYRES=['Relative management','Raw pace change','Fuel-corrected estimate']

def assess(starts,session,rounds,stints,compound):
 n=stints if compound else rounds
 if starts<10:reason='Fewer than 10 starts'
 elif compound and rounds<3:reason='Needs 3 races'
 elif n<MINIMUM[session]:reason=f"Needs {MINIMUM[session]} "+('stints' if compound else 'rounds')
 else:reason=''
 label='Insufficient' if reason else 'High' if n>=15 else 'Moderate' if n>=8 else 'Limited'
 return n,label,reason

def classify(year,profiles,k=K):
 drivers=defaultdict(list)
 for p in profiles:
  for tag,g in p['grid'].items():drivers[tag].append(g)
 output=[];lookup={}
 configs=[(s,0,'') for s in SESSIONS]+[('Tyres',mode,c) for mode in (0,1) for c in COMPOUNDS]
 for session,mode,c in configs:
  tyre=session=='Tyres'
  key=f'T{mode}{c}' if tyre else session
  lookup[key]={tag:[] for tag in drivers}
  for j,label in enumerate(TYRES if tyre else CORNERS):
   rows=[]
   for tag,events in drivers.items():
    vals=[];stints=0
    for g in events:
     if tyre:
      runs=[t['modes'][mode]['values'][j] for t in g['tyres'].values() if not c or t['compound']==c]
      good=[v for v in runs if v is not None]
      stints+=len(good)
      if good:vals.append(median(good)/1000)
     else:
      v=g['sessions'][SESSIONS.index(session)][1][j][1]
      if v is not None:vals.append(v)
    raw=(median if tyre else mean)(vals) if vals else None
    starts=events[0]['starts']
    n,level,reason=assess(starts,session,len(vals),stints,c)
    rows.append(dict(Year=str(year),Session=session,Metric=label,Sample=('Green' if mode else 'All timed') if tyre else 'N/A',
      Compound=c or 'All',Driver=tag,Starts=starts,Rounds=len(vals),Stints=stints if tyre else None,
      Observations=n,Coverage=level,Reason=reason or 'Eligible',Measured=raw))
   eligible=[r for r in rows if r['Coverage']!='Insufficient']
   base=median(r['Measured'] for r in eligible) if tyre and j>0 and eligible else 0
   for r in rows:
    n=r['Observations']
    w=n/(n+k)
    score=base+(r['Measured']-base)*w if r['Measured'] is not None else None
    r.update(Baseline=base,Weight=w,Adjusted=round(score,9) if score is not None else None,Place=None)
   eligible.sort(key=lambda x:x['Adjusted'],reverse=not (tyre and j>0))
   for i,r in enumerate(eligible):
    r['Place']=eligible[i-1]['Place'] if i and eligible[i-1]['Adjusted']==r['Adjusted'] else i+1
   for r in rows:
    lookup[key][r['Driver']].append([r[x] for x in ('Place','Adjusted','Observations','Coverage','Reason','Rounds','Stints','Weight','Baseline')])
   output.extend(rows)
 return lookup,output

