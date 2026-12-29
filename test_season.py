"""Offline checks for every roster, timing row and generated report."""
from pathlib import Path
import csv,json,re,unittest
import build,report

def file(name):
    return Path(name).read_text(encoding='utf-8-sig')

class Season(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.teams=build.dataset()
        cls.archive=build.dataset(2025)
        cls.events=[e for t in cls.teams+cls.archive for e in t['events']]
        cls.rows=[r for e in cls.events for r in e['race']]
        cls.qual=[q for e in cls.events for q in e['qualifying']]
        cls.summary=[build.summary_row(e) for e in cls.events]

    def test_coverage(self):
        self.assertEqual(len(self.events),493)
        self.assertEqual(sum(bool(e['race']) for e in self.events),351)
        self.assertEqual(sum(r['Delta']!=None for r in self.rows),20859)
        self.assertEqual(len(report.timing_rows(self.rows)),41782)
        self.assertEqual(sum(r['DeltaTime']!=None for r in self.qual),932)
        for i,t in enumerate(self.teams):
            self.assertEqual(t['second'],'#ff565e' if i in (2,4,5,8) else '#55d5ff')
            for e in t['events']:
                self.assertEqual(len(e['drivers']),2)
                self.assertEqual(len(e['qualifying']),3)
                for d in e['drivers']:
                    self.assertIn(d['num'],[r[1] for r in build.read('race-result%d'%e['n'])[1] if r[3]==t['name']])
                flags=build.read('rr%d'%e['n'])
                invalid=any(x[k] for x in flags if str(x['driver_number']) in [d['num'] for d in e['drivers']] for k in ('dnf','dns','dsq'))
                self.assertEqual(bool(e['race']),not invalid)
        self.assertEqual([e['drivers'][1]['tag'] for e in self.teams[2]['events'][10:15]],['HAD','LAW','LAW','LAW','HAD'])
        self.assertEqual([e['drivers'][1]['tag'] for e in self.teams[6]['events'][17:]],['OCO','HIR','CAM','CAM','CAM','CAM'])

    def test_archive(self):
        self.assertEqual(len(self.archive),10)
        self.assertEqual(self.archive[8]['name'],'Kick Sauber')
        self.assertEqual([e['drivers'][1]['tag'] for e in self.archive[2]['events'][:3]],['LAW','LAW','TSU'])
        for team in self.archive:
            self.assertEqual(len(team['events']),24)
            for e in team['events']:
                self.assertEqual(e['year'],2025)
                self.assertEqual(len(e['qualifying']),3)
                self.assertEqual(len(e['drivers']),2)
                if e['race']:
                    self.assertTrue(all(x[2] not in ('DNF','DNS','DQ','DSQ') for x in e['finish'].values()))
        self.assertFalse(self.archive[6]['events'][8]['race'])
        self.assertTrue(self.archive[6]['events'][8]['qualifying'][0]['D2Time'])
        self.assertEqual(sum(q[d+'Time'] is not None for t in self.archive for q in t['events'][16]['qualifying'] for d in build.SLOTS),41)

    def test_qualifying(self):
        for r in self.qual:
            for t in build.SLOTS:
                if r[t+'Time'] is not None:
                    self.assertEqual(r[t+'Time'],sum(r[t+k] for k in ('S1','S2','S3')))
            if r['DeltaTime'] is not None:
                self.assertEqual(r['DeltaTime'],sum(r['Delta'+k] for k in ('S1','S2','S3')))
                self.assertEqual(r['DeltaTime'],r['D2Time']-r['D1Time'])
        self.assertEqual([q['D1Run'] for q in self.teams[6]['events'][18]['qualifying'][:2]],[11,14])

    def test_races(self):
        for e in self.events:
            if not e['race']:continue
            gap=0
            for r in e['race']:
                if r['Delta'] is not None:
                    gap+=r['Delta']
                    self.assertEqual(gap,r['Gap'])
                    self.assertEqual(gap,r['D2ToLead']-r['D1ToLead'])
                for t in build.SLOTS:
                    if r[t+'Time'] is None:continue
                    self.assertEqual(r[t+'Pos']==1,r[t+'ToLead']==0)
                    self.assertEqual(r[t+'Pos']==1,r[t+'Ahead'] is None)
                    if r[t+'Behind'] in e['finish'] and r['Delta'] is not None:
                        self.assertEqual(r[t+'ToBehind'],abs(gap))
            for t,d in zip(build.SLOTS,e['drivers']):
                pos,laps,result=e['finish'][d['tag']]
                self.assertEqual(sum(row[t+'Time']!=None for row in e['race']),int(laps))
                line=e['race'][int(laps)-1]
                if pos=='1':self.assertEqual(build.parse(result),line[t+'Elapsed'])
                elif 'lap' not in result:
                    adjustment=round(float(result[1:-1])*1000)-line[t+'ToLead']
                    if (e['year'],e['n'],d['tag']) in [(2025,4,'LAW'),(2025,15,'ANT')]:
                        # Both drivers received separate 5 and 10 second penalties.
                        self.assertEqual(adjustment,15000)
                    else:
                        self.assertIn(adjustment,(0,5000,10000,20000,30000))
    def test_ferrari(self):
        events=self.teams[1]['events']
        self.assertEqual([e['n'] for e in events if not e['race']],[6,7,13,14])
        self.assertEqual([q['DeltaTime'] for q in events[0]['qualifying']],[-415,564,151])
        self.assertEqual(events[0]['race'][-1]['Gap'],625)
        self.assertEqual(sum(r['Delta']<0 for r in events[0]['race'][-20:]),17)
        self.assertEqual(sum(r['Delta'] is not None and r['Delta']>0 for e in events for r in e['race']),588)

    def test_offline_exports(self):
        seasons=json.JSONDecoder().raw_decode(file('Pitwall.html').split('const seasons=',1)[1])[0]
        for year,teams in [('2026',self.teams),('2025',self.archive)]:
            season=seasons[year]
            for actual,expected in zip(season['teams'],teams,strict=True):
                for e,source in zip(actual['events'],expected['events'],strict=True):
                    for k in ['race','qualifying']:
                        self.assertEqual([dict(zip(season['fields'][k],x,strict=True)) for x in e[k]],source[k])
        for stem,rows in [('race',self.rows),('season',self.summary),('qualifying',self.qual)]:
            self.assertEqual(list(csv.DictReader(file(stem+'.csv').splitlines())),[{k:'' if v is None else str(v) for k,v in r.items()} for r in rows])

    def test_power_bi(self):
        folders=[Path('.')]+[Path('TeamReports',t['name']) for t in self.teams]+[Path('TeamReports','Kick Sauber')]
        for folder in folders:
            model=json.loads(file(folder/'Pitwall.SemanticModel/model.bim'))['model']
            tables={t['name']:t for t in model['tables']}
            for key,data in [('Season',self.summary),('Race',[r for r in self.rows if r['Gap']!=None]),('Intervals',report.timing_rows(self.rows)),('Qualifying',self.qual)]:
                table=tables[key]
                cols=[c['name'] for c in table['columns']]
                lines=table['partitions'][0]['source']['expression']
                actual=[json.loads('['+s.strip().rstrip(',')[1:-1]+']') for s in lines if s.strip().startswith('{')]
                self.assertEqual(actual,[[r[k] for k in cols] for r in data if folder==Path('.') or r['Team']==folder.name])
                for m in table['measures']:
                    self.assertNotIn('SED1',m['expression'])
                    for column in re.findall(r"'"+key+r"'\[([^\]]+)\]",m['expression']):self.assertIn(column,cols)
            slicers=[]
            for visual in (folder/'Pitwall.Report').rglob('visual.json'):
                spec=json.loads(file(visual))['visual']
                if spec['visualType']=='slicer' and 'objects' in spec:
                    selection=spec['objects']['general'][0]['properties']['filter']['filter']
                    slicers.append(selection['Where'][0]['Condition']['In']['Values'][0][0]['Literal']['Value'])
                for role in spec['query']['queryState'].values():
                    for p in role['projections']:
                        kind,f=next(iter(p['field'].items()))
                        table=tables[f['Expression']['SourceRef']['Entity']]
                        self.assertIn(f['Property'],[item['name'] for item in table[kind.lower()+'s']])
            self.assertEqual(slicers,["'2025'" if folder.name=='Kick Sauber' else "'2026'"]*4)
if __name__=='__main__':unittest.main()
