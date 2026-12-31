"""Independent stint trends. Times and rates are ms and ms per ten tyre laps."""
from statistics import median
from collections import defaultdict
from itertools import combinations
from analysis_metrics import trend

# Transparent scenarios, not measured fuel loads.
BURN_KG={2025:100,2026:70}
MS_PER_KG=30
MAX_AGE_GAP=3
MIN_PEERS=2

def fuel_adjustment(year,race_laps):
 return round(10*BURN_KG[year]*MS_PER_KG/race_laps)

def matched(a,b):
 """Positive slope of B minus A means A is retaining more pace."""
 points=[(lap,lap,b[lap][2]-a[lap][2]) for lap in sorted(a.keys()&b.keys())
         if abs(a[lap][5]-b[lap][5])<=MAX_AGE_GAP]
 score=trend(points)
 if score is None:return None
 return score,len(points),round(median(x[2] for x in points))

def measure(year,teams,profiles):
 table=[]
 for index,p in enumerate(profiles):
  event=teams[0]['events'][index]
  adj=fuel_adjustment(year,event['laps'])
  p['fuelMs10']=adj
  stints={}
  for tag,g in p['grid'].items():
   g['tyres']={}
   for row in g['rows']:
    stints.setdefault((tag,row[3]),[]).append(row)
  for green in (False,True):
   samples={key:{r[0]:r for r in rows if r[5]!=None and not (green and r[6])}
            for key,rows in stints.items()}
   peers=defaultdict(lambda:defaultdict(list))
   for a,b in combinations(stints,2):
    compound=stints[a][0][4]
    if a[0]==b[0] or compound=='Unknown' or compound!=stints[b][0][4]:continue
    pair=matched(samples[a],samples[b])
    if pair is None:continue
    delta,n,gap=pair
    peers[a][b[0]].append((delta,n,gap))
    peers[b][a[0]].append((-delta,n,-gap))
   for (tag,no),rows in stints.items():
    key=tag,no
    g=p['grid'][tag]
    compound=rows[0][4]
    raw=trend([(r[5],r[0],r[2]) for r in samples[key].values()])
    fuel=raw+adj if raw!=None else None
    comparisons={driver:[round(median(x[0] for x in pairs)),sum(x[1] for x in pairs),round(median(x[2] for x in pairs))]
                 for driver,pairs in peers[key].items()}
    relative=round(median(v[0] for v in comparisons.values())) if len(comparisons)>=MIN_PEERS else None
    g['tyres'].setdefault(no,dict(compound=compound,modes=[]))['modes'].append(
         dict(values=[relative,raw,fuel],peers=comparisons,count=len(samples[key])))
    table.append(dict(Year=str(year),Round=index+1,Track=event['track'],Team=teams[g['team']]['name'],
        Driver=tag,SeasonStarts=g['starts'],Stint=no,Compound=compound,Sample='Green' if green else 'All timed',
        FirstLap=rows[0][0],LastLap=rows[-1][0],Laps=len(samples[key]),Peers=len(comparisons),
        RelativeMs10=relative,RawMs10=raw,FuelAdjustedMs10=fuel,AdjustmentMs10=adj))
 return table

