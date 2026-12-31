"""Build Pitwall from the 2025 and 2026 local snapshots. Python 3.10+."""
import base64,csv,json,math,os
from pathlib import Path
from collections import defaultdict
from datetime import datetime, timedelta
from statistics import mean
from itertools import accumulate
from fetch import read

ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
from functools import lru_cache

PRIMARY=[63,16,3,1,41,10,87,27,23,14,11]
SLOTS=('D1','D2')
CODES='au cn jp us ca mc es at gb be hu nl it es az my sg us mx br us qa ae'.split()
SHORT='AUS CHN JPN MIA CAN MON BCN AUT GBR BEL HUN NED ITA MAD AZE MYS SGP USA MEX BRA LVG QAT UAE'.split()
TRACKS='Albert Park|Shanghai International|Suzuka|Miami International|Gilles Villeneuve|Circuit de Monaco|Barcelona-Catalunya|Red Bull Ring|Silverstone|Spa-Francorchamps|Hungaroring|Zandvoort|Monza|Madring|Baku City Circuit|Sepang International|Marina Bay|Circuit of the Americas|Hermanos Rodríguez|Interlagos|Las Vegas Strip|Lusail|Yas Marina'.split('|')
TEAMS='Mercedes|Ferrari|Red Bull Racing|McLaren|Racing Bulls|Alpine|Haas F1 Team|Audi|Williams|Aston Martin|Cadillac'.split('|')
class Championship:
 def __init__(self,year):
  self.year=year
  self.raw=ROOT/'raw' if year==2026 else ROOT/'archive2025'/'raw'
  if year==2026:
   self.teams,self.primary,self.codes,self.short,self.tracks=TEAMS,PRIMARY,CODES,SHORT,TRACKS
  elif year==2025:
   self.teams='McLaren|Mercedes|Red Bull Racing|Ferrari|Williams|Racing Bulls|Aston Martin|Haas F1 Team|Kick Sauber|Alpine'.split('|')
   self.primary=[4,63,1,16,23,6,14,87,27,10]
   self.codes='au cn jp bh sa us it mc es ca at gb be hu nl it az sg us mx br us qa ae'.split()
   self.short='AUS CHN JPN BHR KSA MIA IMO MON ESP CAN AUT GBR BEL HUN NED ITA AZE SGP USA MEX BRA LVG QAT UAE'.split()
   self.tracks='Albert Park|Shanghai International|Suzuka|Bahrain International|Jeddah Corniche|Miami International|Imola|Circuit de Monaco|Barcelona-Catalunya|Gilles Villeneuve|Red Bull Ring|Silverstone|Spa-Francorchamps|Hungaroring|Zandvoort|Monza|Baku City Circuit|Marina Bay|Circuit of the Americas|Hermanos Rodríguez|Interlagos|Las Vegas Strip|Lusail|Yas Marina'.split('|')
  else: raise ValueError(year)
  self.colours={a['driver_number']:'#'+a['team_colour'] for a in self.read('drivers1')}

 @lru_cache(None)
 def read(self,name):
  return json.loads((self.raw/(name+'.json')).read_bytes())

 def sessions(self):
  all_sessions=self.read('sessions')
  races=sorted((s for s in all_sessions if s['session_name']=='Race' and not s['is_cancelled']),key=lambda s:s['date_start'])
  result=[]
  for n,r in enumerate(races,1):
   q,=[s for s in all_sessions if s['meeting_key']==r['meeting_key'] and s['session_name']=='Qualifying']
   assert str(r['meeting_key']) in self.read(f'race-result{n}')[0]
   result.append((n,q,r))
  assert len(result)==len(self.tracks)
  return result

 def urlfile(self,file):
  return 'data:image/'+file.split('.')[-1]+';base64,'+base64.b64encode((self.raw/file if (self.raw/file).is_file() else ROOT/'raw'/file).read_bytes()).decode()

 def grid(self):
  table=self.read('standings')['MRData']['StandingsTable']['StandingsLists'][0]
  assert int(table['round'])==len(self.codes)
  return [dict(name=self.teams[i],rank=int(t['position']),points=int(t['points']),color=('#ff565e' if self.teams[i]=='Ferrari' else self.colours[self.primary[i]]),
               second=('#ff565e' if self.teams[i] in ('Red Bull Racing','Williams','Racing Bulls','Alpine') else '#55d5ff'),
               logo=self.urlfile(('colour' if self.teams[i] in ('McLaren','Ferrari','Red Bull Racing','Haas F1 Team','Kick Sauber') else 'badge')+str(i+1)+'.webp'))
          for i,t in enumerate(table['ConstructorStandings'])]

 def qualify(self,n,pair,info):
  url,official=self.read('qualifying%d'%n)
  laps=self.read('fia17' if (self.year,n)==(2025,17) else 'q%d'%n)
  out=[]
  for j in range(3):
   row=dict(info,Session=f'Q{j+1}')
   times=[parse(a[j+4]) for a in official]
   for tag,(number,code) in zip(SLOTS,pair.items()):
    entry=next((a for a in official if a[1]==str(number)),['—']+['']*7)
    value=parse(entry[4+j])
    row[tag+'Time']=value
    row[tag+'Rank']=1+sum(t<value for t in times if t) if value else None
    row[tag+'Status']=('No time' if entry[0]=='—' else entry[0]) if not entry[0].isdigit() else 'Timed' if value else ('No time' if entry[j+4] or not j else 'Did not advance')
    for k in ('Run','S1','S2','S3'):row[tag+k]=None
    if value is None:continue
    matches=[a for a in laps if a['driver_number']==number and round((a['lap_duration'] or 0)*1000)==value]
    # Repeated times across two segments use the corresponding chronological lap.
    assert matches,(self.year,n,j,number,value)
    lap=sorted(matches,key=lambda a:a['lap_number'])[entry[4:4+j].count(entry[4+j])]
    row[tag+'Run']=lap['lap_number']
    for i in (1,2,3):row[tag+'S'+str(i)]=round(1000*lap['duration_sector_'+str(i)])
    assert sum(row[tag+k] for k in ('S1','S2','S3'))==value,(n,tag,j)
   for k in ('Time','S1','S2','S3'):
    row['Delta'+k]=row['D2'+k]-row['D1'+k] if row['D1'+k] and row['D2'+k] and all(row[t+'Status']=='Timed' for t in SLOTS) else None
   out.append(row)
  return out

 @lru_cache(None)
 def circuit(self,n):
  if (self.year,n)==(2025,17):
   # Use the same Baku layout for illustration. Sector times are from the FIA sheet.
   return Championship(2026).circuit(15)
  pts=self.read('map%d'%n)
  lap=min((l for l in self.read('q%d'%n) if l['driver_number']==16 and l['date_start'] and l['lap_duration'] and all(l['duration_sector_'+str(j)] for j in (1,2,3))),key=lambda l:l['lap_duration'])
  start=datetime.fromisoformat(lap['date_start'])
  splits=list(accumulate(lap['duration_sector_'+str(i)] for i in (1,2,3)))
  assert len(pts)>100 and abs((datetime.fromisoformat(pts[0]['date'])-start).total_seconds())<2
  # Rotate to the long axis, then fit uniformly to the diagram.
  xs=[p['x'] for p in pts];ys=[-p['y'] for p in pts]
  mx,my=mean(xs),mean(ys)
  angle=-math.atan2(2*sum((x-mx)*(y-my) for x,y in zip(xs,ys)),sum((x-mx)**2-(y-my)**2 for x,y in zip(xs,ys)))/2
  if n==1:angle=math.radians(-48)
  xy=[(x*math.cos(angle)-y*math.sin(angle),x*math.sin(angle)+y*math.cos(angle)) for x,y in zip(xs,ys)]
  x,y=zip(*xy);cx=(min(x)+max(x))/2;cy=(min(y)+max(y))/2
  factor=min(196/(max(x)-min(x)),96/(max(y)-min(y)))
  sectors=[[],[],[]]
  for (x,y),p in zip(xy,pts):
   pt=[round((x-cx)*factor,1),round((y-cy)*factor,1)]
   t=(datetime.fromisoformat(p['date'])-start).total_seconds()
   j=sum(t>=s for s in splits[:2])
   if j and not sectors[j]:sectors[j-1].append(pt)
   sectors[j].append(pt)
  sectors[-1].append(sectors[0][0])
  return sectors

 def neutral(self,n):
  flags={}
  active=None
  for d in self.read(f'rc{n}'):
   lap=d['lap_number'];msg=d['message']
   if not lap:continue
   if msg in ('VSC DEPLOYED','SAFETY CAR DEPLOYED'):
    if active:
     for k in range(active[0],lap+1):flags[k]=active[1]
    active=(lap,'VSC' if msg.startswith('VSC') else 'SC')
   if active and (msg=='TRACK CLEAR' or d['flag']=='RED' or msg.startswith('RED FLAG') or msg=='CHEQUERED FLAG'):
    for k in range(active[0],lap+1):flags[k]=active[1]
    active=None
   if d['flag']=='RED' or msg.startswith('RED FLAG'):
    flags[lap]='Red flag';flags[lap+1]='Restart'
  if (self.year,n)==(2026,16):flags.update({1:'Delayed start',2:'Restart'})
  if active:
   for k in range(active[0],self.read(f'field{n}')[-1][0]+1):flags[k]=active[1]
  return flags

 def race(self,n,results,pair,info):
  status={a['driver_number']:a for a in self.read(f'rr{n}')}
  if any(r[5] in ['DNF','DNS','DSQ','NC'] for r in results.values()):return []
  if any(num not in status or any(status[num][k] for k in ('dnf','dns','dsq')) for num in pair):return []
  flags=self.neutral(n)
  stops=self.read(f'pit-stop-summary{n}')[1]
  pits={t:[int(a[4]) for a in stops if a[1]==str(num)] for num,t in pair.items()}
  tyres={t:sorted([dict(a) for a in self.read(f'st{n}') if a['driver_number']==num],key=lambda r:r['stint_number']) for num,t in pair.items()}
  for num,t in pair.items():
   out={l['lap_number'] for l in self.read(f'rl{n}') if l['driver_number']==num and l['is_pit_out_lap']}
   for stint in tyres[t][1:]:
    p=stint['lap_start']
    if p in pits[t] and p-1 not in pits[t]:stint['lap_start']+=1
    elif p>1 and p in out and p-1 not in pits[t] and flags.get(p-1)!='Red flag' and flags.get(p)!='Restart' and (self.year,n,p)!=(2026,15,37):
     pits[t].append(p-1)
  field=defaultdict(dict)
  totals=defaultdict(int)
  for lap,pos,d,ms in self.read(f'field{n}'):
   totals[d]+=ms
   assert pos==len(field[lap])+1 and ms>0,(n,lap,pos,d,ms)
   field[lap][d]=(pos,ms,totals[d])
  count=min(int(r[4]) for r in results.values())
  rows=[]
  pit_laps=[v for values in pits.values() for v in values]
  firstpit=min(pit_laps,default=count+1)
  for i,group in sorted(field.items()):
   if i>max(int(r[4]) for r in results.values()):break
   order=list(group)
   assert sorted(order,key=lambda d:group[d][2])==order
   phase='04 Final 20' if i>count-20 else '01 Opening' if i<firstpit else '02 Pit cycle' if i<=max(pit_laps)+1 else '03 Middle'
   row=dict(info,Lap=i,Phase=phase,Leader=order[0],Flag=flags.get(i,''))
   labels=[flags[i]] if i in flags else ['Start'] if i==1 else []
   for slot,t in zip(SLOTS,pair.values()):
    for k in ('Pos','Time','Elapsed','ToLead','Ahead','ToAhead','Behind','ToBehind','Tyre','Stop'):row[slot+k]=None
    row[slot+'RearLaps']=None
    if t not in group:
     assert i>int(results[t][4]),(n,t,i)
     continue
    pos,ms,elapsed=group[t]
    row[slot+'Pos']=pos;row[slot+'Time']=ms;row[slot+'Elapsed']=elapsed
    row[slot+'ToLead']=elapsed-group[order[0]][2]
    for idx,label in [(pos-2,'Ahead'),(pos,'Behind')]:
     if 0<=idx<len(order):
      neighbour=order[idx]
      row[slot+label]=neighbour
      row[slot+'To'+label]=abs(elapsed-group[neighbour][2])
    if not row[slot+'Behind'] and i==int(results[t][4]) and results[t][0].isdigit():
     # The next car may have finished one or more laps down.
     following=[d for d in self.read(f'race-result{n}')[1] if d[0].isdigit() and int(d[0])==int(results[t][0])+1 and d[5].startswith('+') and int(d[4])<i]
     if following:
      row[slot+'Behind']=following[0][2].split()[-1]
      row[slot+'RearLaps']=i-int(following[0][4])
    stint=next(s for s in reversed(tyres[t]) if s['lap_start']<=i)
    row[slot+'Tyre']=stint['compound'].title()
    row[slot+'Stop']='In' if i in pits[t] else 'Out' if i-1 in pits[t] else ''
    if row[slot+'Stop']:labels.append(t+' pit '+row[slot+'Stop'].lower())
   row['Event']=' · '.join(labels) or ('Racing' if i<=count else 'Solo finish')
   row['Gap']=row['D2Elapsed']-row['D1Elapsed'] if i<=count else None
   row['Delta']=row['D2Time']-row['D1Time'] if i<=count else None
   rows.append(row)
  return rows

 def event(self,n,q,r,index):
  meta=self.read('schedule')['MRData']['RaceTable']['Races'][n-1]
  url,classified=self.read(f'race-result{n}')
  team=self.teams[index]
  if (self.year,n,team)==(2025,9,'Aston Martin'):
   # Stroll qualified but withdrew before the Spanish GP.
   driver=next(a for a in self.read('qualifying9')[1] if a[1]=='18')
   classified=classified+[['WD',*driver[1:4],'0','DNS','0']]
  entries=sorted([d for d in classified if d[3]==team],key=lambda d:int(d[1])!=self.primary[index])
  assert len(entries)==2 and int(entries[0][1])==self.primary[index]
  pair={int(a[1]):a[2].split()[-1] for a in entries}
  info=dict(Year=str(self.year),Team=team,Round=n,Track=self.tracks[n-1],Driver1=entries[0][2].split()[-1],Driver2=entries[1][2].split()[-1])
  results=dict(zip(pair.values(),entries))
  laps=self.race(n,results,pair,info)
  qual=self.qualify(n,pair,info)
  qfinish={t:next((a[0] for a in self.read(f'qualifying{n}')[1] if a[1]==str(num)),'—') for num,t in pair.items()}
  drivers=[dict(num=a[1],name=a[2].rsplit(' ',1)[0],surname=a[2].split()[-2],tag=a[2].split()[-1]) for a in entries]
  day=lambda s:(datetime.fromisoformat(s['date_start'])+timedelta(hours=int(s['gmt_offset'].split(':')[0]))).date()
  dates=day(q).strftime('%d').lstrip('0')+'–'+day(r).strftime('%d %B').lstrip('0')
  if day(q).month!=day(r).month:dates=day(q).strftime('%d %b')+' – '+day(r).strftime('%d %b').lstrip('0')
  country=meta['Circuit']['Location']['country']
  city=meta['Circuit']['Location']['locality']
  if city=='Montreal':city='Montréal'
  if (self.year,n)==(2026,16):city='Sepang'
  if (self.year,n)==(2026,14):city='Madrid'
  return dict(year=self.year,n=n,name=meta['raceName'],short=self.short[n-1],code=self.codes[n-1],track=self.tracks[n-1],country=country,
              place=city+', '+country if city!=country else city,date=dates,laps=int(classified[0][4]),source=url.rsplit('/',1)[0]+'/',
              drivers=drivers,qFinish=qfinish,race=laps,qualifying=qual,circuit=self.circuit(n),finish={t:[z[0],z[4],z[5]] for t,z in results.items()})

def parse(t):
 if ':' not in t:return None
 parts=t.split(':')
 return round(sum(float(v)*60**j for j,v in enumerate(reversed(parts)))*1000)

def summary_row(e):
 a,b=[d['tag'] for d in e['drivers']]
 q=e['qFinish'];f=e['finish']
 included=bool(e['race'])
 eligible=all(x.isdigit() for x in q.values())
 return dict(Year=str(e['year']),Team=e['qualifying'][0]['Team'],Round=e['n'],Track=e['track'],Driver1=a,Driver2=b,
             D1Qual=q[a],D2Qual=q[b],D1Finish=f[a][0] if f[a][2].startswith('+') or f[a][0]=='1' else f[a][2],D2Finish=f[b][0] if f[b][2].startswith('+') or f[b][0]=='1' else f[b][2],
             Coverage='Race and qualifying' if included else 'Race excluded',Paired=sum(r['Gap'] is not None for r in e['race']),
             RaceWinner=(a if int(f[a][0])<int(f[b][0]) else b) if included and all(r[0].isdigit() for r in f.values()) else 'Excluded',
             QualWinner=(a if int(q[a])<int(q[b]) else b) if eligible else 'Excluded')

def dataset(year=2026):
 source=Championship(year)
 teams=source.grid()
 for index,team in enumerate(teams):
  team['events']=[source.event(*s,index) for s in source.sessions()]
 return teams

def build():
 years={year:dataset(year) for year in (2026,2025)}
 import analysis_metrics
 corners=[];tyres=[]
 profiles={year:analysis_metrics.enrich(year,Championship(year),teams,corners,tyres) for year,teams in years.items()}
 import field_metrics
 rankings=[]
 for year,teams in years.items():field_metrics.field(Championship(year),teams,profiles[year],rankings)
 import tyre_metrics
 management=[row for year,teams in years.items() for row in tyre_metrics.measure(year,teams,profiles[year])]
 import classification
 standings={year:classification.classify(year,profiles[year]) for year in years}
 scores=[r for _,rows in standings.values() for r in rows]
 events=[e for teams in years.values() for t in teams for e in t['events']]
 rows=[r for e in events for r in e['race']]
 qual=[r for e in events for r in e['qualifying']]
 summary=[summary_row(e) for e in events]
 for name,data in [('qualifying',qual),('race',rows),('season',summary),('corners',corners),('tyre_life',tyres),('driver_rankings',rankings),('tyre_management',management),('season_rankings',scores)]:
  with open(name+'.csv','w',newline='',encoding='utf-8-sig') as f:
   writer=csv.DictWriter(f,fieldnames=list(data[0]));writer.writeheader();writer.writerows(data)
 import report
 unique={t['name']:t for teams in reversed(list(years.values())) for t in teams}
 report.build(rows,qual,summary,list(unique.values()),corners,tyres,rankings,management,scores)
 packed={}
 for year,teams in years.items():
  source=Championship(year)
  season=dict(year=year,standings=standings[year][0],fuelKg=tyre_metrics.BURN_KG[year],fuelPenalty=tyre_metrics.MS_PER_KG,profiles=profiles[year],teams=teams,flags={k:source.urlfile(k+'.png') for k in sorted(set(source.codes))},
              maps=[e['circuit'] for e in teams[0]['events']],fields={})
  for t in teams:
   for e in t['events']:
    e.pop('circuit')
    for key in ('race','qualifying'):
     if not e[key]:continue
     cols=season['fields'].setdefault(key,list(e[key][0]))
     e[key]=[[row[k] for k in cols] for row in e[key]]
  packed[year]=season
 html=Path('dashboard.html.in').read_text(encoding='utf-8')
 Path('Pitwall.html').write_text(html.replace('__CSS__',Path('season.css').read_text(encoding='utf8')).replace('__JS__',Path('tyres.js').read_text(encoding='utf8')+'\n'+Path('rankings.js').read_text(encoding='utf8')+'\n'+Path('performance.js').read_text(encoding='utf8')+'\n'+Path('season.js').read_text(encoding='utf8')).replace('__DATA__',json.dumps(packed,separators=(',',':'))),encoding='utf-8')
 print(len(events),'team weekends',len(rows),'race rows',sum(r['Gap']!=None for r in rows),'pairs')
if __name__=='__main__':build()
