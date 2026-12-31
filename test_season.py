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

    def test_performance(self):
        from analysis_metrics import trend
        self.assertEqual(trend([[a,a,80000+50*a] for a in range(6)]),500)
        self.assertIsNone(trend([[a,a,81000] for a in range(5)]))
        seasons=json.JSONDecoder().raw_decode(file('Pitwall.html').split('const seasons=',1)[1])[0]
        for year,s in seasons.items():
            self.assertEqual(len(s['profiles']),len(s['maps']))
            for t in s['teams']:
                for e,p in zip(t['events'],s['profiles'],strict=True):
                    self.assertTrue(p['zones'])
                    if not e['race']:self.assertFalse(e['runs'])
                    for m in e['matches']:
                        a,b=[e['runs'][i] for i in m['indices']]
                        self.assertEqual(a['compound'],b['compound'])
                        self.assertGreaterEqual(len(m['ages']),6)
                        self.assertEqual(m['rates'],[trend([x for x in r['points'] if x[0] in m['ages']]) for r in (a,b)])
                    if e['comparison'] is None:continue
                    laps=p['laps'][e['comparison']]
                    for j,band in enumerate(e['bands']):
                        if not band:continue
                        pairs=[(v,w) for (d,k,r),v,w in zip(p['zones'],*(laps[a['tag']] for a in e['drivers']),strict=True) if k==j and v and w]
                        self.assertTrue(pairs)
                        for i in [0,1]:
                            self.assertAlmostEqual(band[i],sum(a[i] for a in pairs)/len(pairs),delta=.0051)
    def test_full_grid(self):
        seasons=json.JSONDecoder().raw_decode(file('Pitwall.html').split('const seasons=',1)[1])[0]
        rows=list(csv.DictReader(file("driver_rankings.csv").splitlines()))
        self.assertEqual(len(rows),493*2*4)
        for year,season in seasons.items():
            src=build.Championship(int(year))
            for n,p in enumerate(season['profiles'],1):
                self.assertEqual(len(p["grid"]),2*len(season['teams']))
                self.assertTrue(any(g['sessions'][3][0] and any(g['sessions'][3][0]) for g in p["grid"].values()),(year,n))
                self.assertTrue(all(b==2 and v>=200 for d,b,v in p['zones'] if d in p['bends']))
                for k in range(4):
                    self.assertGreaterEqual(sum(g['sessions'][k][1][2][0] is not None for g in p['grid'].values()),2,(year,n,k))
                for g in p['grid'].values():
                    for row in g['rows']:
                        if row[7]:self.assertEqual(len(row[7]),len(p['zones']))
                original=src.read(f'field{n}')
                self.assertEqual(sorted(original),sorted([r[0],r[1],tag,r[2]] for tag,g in p["grid"].items() for r in g['rows']))
                for tag,g in p['grid'].items():
                    self.assertEqual(len(g['sessions']),4)
                    for k,session in enumerate(g['sessions']):
                        self.assertEqual(len(session[1]),3)
                        for i,v in enumerate(session[0]):
                            if v is None:continue
                            self.assertTrue(0<v<=400)
                            if k<3 and tag in p['laps'][k]:self.assertEqual(v,p['laps'][k][tag][i])
        dq=seasons["2025"]["profiles"][1]["grid"]["HAM"]
        self.assertEqual(dq["status"],"DSQ")
        self.assertEqual(len(dq["rows"]),56)
        self.assertTrue(any(dq["sessions"][3][0]))
        self.assertFalse(seasons['2025']['teams'][3]['events'][1]['race'])
        aus=seasons['2026']['profiles'][0]['grid']
        self.assertEqual(len(aus['HAD']['rows']),10)
        self.assertEqual(aus['PIA']['rows'],[])
        self.assertEqual(aus['PIA']['status'],'DNS')
    def test_management(self):
        from tyre_metrics import matched, fuel_adjustment
        def fixture(delta,age):
            return {i:[i,1,80000+i*delta,1,"Hard",i+age] for i in range(1,9)}
        self.assertEqual(matched(fixture(0,1),fixture(30,2))[0],300)
        self.assertEqual(matched(fixture(30,2),fixture(0,1))[0],-300)
        self.assertIsNone(matched(fixture(30,1),fixture(0,5)))
        self.assertEqual(fuel_adjustment(2025,60),500)
        self.assertEqual(fuel_adjustment(2026,60),350)
        seasons=json.JSONDecoder().raw_decode(file('Pitwall.html').split('const seasons=',1)[1])[0]
        count=0
        for season in seasons.values():
            for p in season['profiles']:
                for tag,g in p['grid'].items():
                    for no,t in g['tyres'].items():
                        for mode in t['modes']:
                            count+=1
                            rel,raw,fuel=mode['values']
                            self.assertEqual(fuel,raw+p['fuelMs10'] if raw!=None else None)
                            self.assertEqual(rel!=None,len(mode['peers'])>=2)
                            self.assertNotIn(tag,mode['peers'])
                            for other,(score,laps,gap) in mode['peers'].items():
                                self.assertGreaterEqual(laps,6)
                                self.assertIn(t['compound'],[v['compound'] for v in p['grid'][other]['tyres'].values()])
        self.assertEqual(count,len(list(csv.DictReader(file('tyre_management.csv').splitlines()))))
    def test_classification(self):
        from classification import assess,classify
        for session,n in [('Q1',10),('Q2',7),('Q3',5),('Race',10),('Tyres',5)]:
            self.assertTrue(assess(10,session,n-1,30,'')[2])
            self.assertTrue(assess(9,session,n,30,'')[2])
            self.assertFalse(assess(10,session,n,30,'')[2])
        for rounds,stints,level in [(2,8,'Insufficient'),(3,4,'Insufficient'),(3,5,'Limited'),(5,8,'Moderate'),(9,15,'High')]:
            self.assertEqual(assess(10,'Tyres',rounds,stints,'Soft')[1],level)
        def sample(delta):
            return dict(starts=10,tyres={},sessions=[[[],[[150,delta,3]]*3]]*4)
        profiles=[dict(grid=dict(A=sample(2),B=sample(2),C=sample(1),D=sample(3 if i==0 else None))) for i in range(10)]
        q3=classify(2026,profiles)[0]['Q3']
        self.assertEqual([q3[tag][0][0] for tag in 'ABCD'],[1,1,3,None])
        self.assertAlmostEqual(q3['A'][0][1],4/3)

    def test_season_scores(self):
        from statistics import median
        from collections import defaultdict
        groups=defaultdict(list)
        for row in csv.DictReader(file('season_rankings.csv').splitlines()):
            groups[tuple(row[k] for k in ('Year','Session','Metric','Sample','Compound'))].append(row)
        self.assertEqual(len(groups),2*(4+2*7)*3)
        for (_,session,metric,_,compound),group in groups.items():
            ranked=[r for r in group if r['Place']]
            lower=session=='Tyres' and metric!='Relative management'
            base=median(float(r['Measured']) for r in ranked) if lower and ranked else 0
            for r in group:
                n=int(r['Rounds'] if compound=='All' else r['Stints'])
                self.assertEqual(int(r['Observations']),n)
                self.assertEqual(bool(r['Place']),r['Coverage']!='Insufficient')
                if not r['Place']:continue
                self.assertAlmostEqual(float(r['Adjusted']),base+(float(r['Measured'])-base)*n/(n+5))
                self.assertEqual(int(r['Place']),1+sum((float(a['Adjusted'])-float(r['Adjusted']))*(1 if lower else -1)<0 for a in ranked))
        results={r['Driver']:r for r in groups['2026','Q3','High speed','N/A','All']}
        self.assertEqual((results['ALB']['Rounds'],results['ALB']['Place']),('1',''))
        self.assertEqual((results['ANT']['Rounds'],results['ANT']['Place']),('21','1'))

    def test_power_bi(self):
        import analysis_metrics
        corners=[];tyres=[]
        for y,teams in [(2026,self.teams),(2025,self.archive)]:
            analysis_metrics.enrich(y,build.Championship(y),teams,corners,tyres)
        folders=[Path('.')]+[Path('TeamReports',t['name']) for t in self.teams]+[Path('TeamReports','Kick Sauber')]
        for folder in folders:
            model=json.loads(file(folder/'Pitwall.SemanticModel/model.bim'))['model']
            tables={t['name']:t for t in model['tables']}
            for key,data in [('Season',self.summary),('Race',[r for r in self.rows if r['Gap']!=None]),('Intervals',report.timing_rows(self.rows)),('Qualifying',self.qual),('Corners',corners),('Tyres',tyres)]:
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
            self.assertEqual(slicers,["'2025'" if folder.name=='Kick Sauber' else "'2026'"]*(9 if folder==Path(".") else 6))
if __name__=='__main__':unittest.main()
