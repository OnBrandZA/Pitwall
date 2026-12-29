"""Extract the 2025 field from the public Jolpica CSV archive."""
import csv,io,zipfile,json
from pathlib import Path
from collections import defaultdict
def extract():
 with zipfile.ZipFile('../raw/bulk.zip') as z:
  def db(t):
   with z.open('formula_one_'+t+'.csv') as fp:
    yield from csv.DictReader(io.TextIOWrapper(fp,encoding="utf8"))
  rounds={r['id']:int(r['number']) for r in db('round') if r['date'].startswith('2025') and r['is_cancelled']=='f'}
  sessions={s['id']:rounds[s['round_id']] for s in db('session') if s['round_id'] in rounds and s['type']=='R'}
  drivers={d['id']:d['abbreviation'] for d in db('driver')}
  teams={t['id']:drivers[t['driver_id']] for t in db('teamdriver')}
  entries={r['id']:teams[r['team_driver_id']] for r in db('roundentry') if r['round_id'] in rounds}
  ids={e['id']:(sessions[e['session_id']],entries[e['round_entry_id']]) for e in db('sessionentry') if e['session_id'] in sessions}
  laps=defaultdict(list)
  for a in db('lap'):
   if a['session_entry_id'] in ids and a['number']:
    n,code=ids[a['session_entry_id']]
    if not a['time'] or not a['position']:
     print('missing',n,code,a);continue
    h,m,s=a['time'].split(':')
    laps[n].append([int(a['number']),int(a['position']),code,(int(h)*3600+int(m)*60)*1000+round(float(s)*1000)])
  assert len(laps)==24
  for n,rows in laps.items():
   Path('raw/field%d.json'%n).write_text(json.dumps(sorted(rows),separators=(',',':')))
if __name__=='__main__':extract()
