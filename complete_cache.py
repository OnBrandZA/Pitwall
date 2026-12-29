"""Fill gaps in the original Ferrari-only source cache."""
from fetch import get,read,sessions,O
from bs4 import BeautifulSoup
from urllib.request import urlopen
from pathlib import Path
import json,time
if __name__=='__main__':
 for n,q,r in sessions():
  key=str(r['session_key'])
  if n in (1,14,20,23):
   get(f'drivers{n}.json',O+'drivers?session_key='+key,2.2)
  for prefix,endpoint in [('st','stints'),('rc','race_control'),('rl','laps')]:
   get(f'{prefix}{n}.json',O+endpoint+'?session_key='+key,2.2)
  path=Path('raw',f'pit-stop-summary{n}.json')
  if not path.exists():
   url=read('race-result%d'%n)[0].rsplit('/',1)[0]+'/pit-stop-summary'
   page=BeautifulSoup(urlopen(url,timeout=25).read(),'html.parser')
   rows=[[c.get_text(' ',strip=True) for c in row.select('td')] for row in page.select('tbody tr')]
   assert rows
   path.write_text(json.dumps([url,rows]))
