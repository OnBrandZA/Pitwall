"""Create a portable PBIP, native PBIR visuals, an import model and readable DAX."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/"
REPORT = "Pitwall.Report/"
MODEL = "Pitwall.SemanticModel/"
DEF = REPORT + "definition/"
PAGES = DEF + "pages/"
IDS = [f"{i:020x}" for i in range(1001,1005)]
FORMATS = {"int":"0","sec":"0.000","signed":"+0.000;-0.000;0.000","text":""}


def save(path, data, schema=None):
    path = ROOT / path
    path.parent.mkdir(exist_ok=True,parents=True)
    if schema:
        data = {"$schema":SCHEMA+schema+"/schema.json",**data}
    path.write_text(json.dumps(data, indent=2,ensure_ascii=False)+"\n",encoding="utf-8")


def timing_rows(race):
    out = []
    for r in race:
        for tag in ("D1","D2"):
            if r[tag+"Time"] is None: continue
            row = {k:r[k] for k in ("Year","Team","Round","Track","Lap","Phase","Event","Leader")}
            row["Driver"] = r["Driver"+tag[-1]]
            row["Seat"] = tag
            for k in ("Pos","Time","Tyre","Ahead","ToAhead","Behind","ToBehind","RearLaps","ToLead"):
                row[k] = r[tag+k]
            out.append(row)
    return out


def measures():
    race = {
        "Laps compared": ("COUNTROWS('Race') + 0","int"),
        "D1 quicker": ("COUNTROWS(FILTER('Race', 'Race'[Delta] > 0)) + 0","int"),
        "D2 quicker": ("COUNTROWS(FILTER('Race', 'Race'[Delta] < 0)) + 0","int"),
        "D2 gain (s)": ("-DIVIDE(SUM('Race'[Delta]), 1000)","signed"),
        "Gap at line (s)": ("VAR EndLap = MAX('Race'[Lap])\nRETURN IF(HASONEVALUE('Race'[Year]) && HASONEVALUE('Race'[Track]) && HASONEVALUE('Race'[Team]), DIVIDE(CALCULATE(MAX('Race'[Gap]), 'Race'[Lap] = EndLap), 1000))","signed"),
        "Lap advantage D1 (s)": ("DIVIDE(AVERAGE('Race'[Delta]), 1000)","signed"),
        "Faster driver": ('''VAR Diff = SUM('Race'[Delta])
RETURN IF(NOT ISBLANK(Diff), SWITCH(TRUE(), Diff > 0, "D1", Diff < 0, "D2", "Tie"))''',"text"),
        "D2 gain racing laps (s)": ('''CALCULATE([D2 gain (s)], KEEPFILTERS('Race'[Event] = "Racing"))''',"signed")
    }
    timing = {}
    qual = {
        "Sessions won D1": ("COUNTROWS(FILTER('Qualifying', 'Qualifying'[DeltaTime] > 0)) + 0","int"),
        "Sessions won D2": ("COUNTROWS(FILTER('Qualifying', 'Qualifying'[DeltaTime] < 0)) + 0","int")
    }
    for tag in ("D1","D2"):
        race[tag+" pace (s)"] = (f"DIVIDE(AVERAGE('Race'[{tag}Time]), 1000)","sec")
        race[tag+" to first (s)"] = (f"DIVIDE(AVERAGE('Race'[{tag}ToLead]), 1000)","sec")
        race[tag+" position"] = (f"SELECTEDVALUE('Race'[{tag}Pos])","int")
        for suffix in ("Time","S1","S2","S3"):
            lab = "lap" if suffix=="Time" else suffix
            qual[tag+" "+lab+" (s)"] = (f"DIVIDE(SELECTEDVALUE('Qualifying'[{tag}{suffix}]), 1000)","sec")
            qual[lab.capitalize()+" margin (s)"] = (f"IF(ISINSCOPE('Qualifying'[Track]) && NOT ISINSCOPE('Qualifying'[Session]), BLANK(), DIVIDE(AVERAGE('Qualifying'[Delta{suffix}]), 1000))","signed")
        qual[tag+" classified"] = (f'''VAR T = SELECTEDVALUE('Qualifying'[{tag}Time])
RETURN IF(NOT ISBLANK(T), FORMAT(INT(T / 60000), "0") & ":" & FORMAT(MOD(T, 60000) / 1000, "00.000"))''',"text")
    for k,name in [("Time","Lap (s)"),("ToAhead","Front (s)"),("ToBehind","Rear (s)"),("ToLead","Leader (s)")]:
        timing[name] = (f"DIVIDE(SELECTEDVALUE('Intervals'[{k}]), 1000)","sec")
    timing["Mean lap (s)"] = ("DIVIDE(AVERAGE('Intervals'[Time]), 1000)","sec")
    timing["Best lap (s)"] = ("DIVIDE(MIN('Intervals'[Time]), 1000)","sec")

    race['Selected drivers'] = ("SELECTEDVALUE('Race'[Driver1], \"D1\") & \" vs \" & SELECTEDVALUE('Race'[Driver2], \"D2\")","text")
    race['Laps tied']=("COUNTROWS(FILTER('Race', 'Race'[Delta] == 0)) + 0","int")
    overview={}
    for t in ('D1','D2'):
        for field,key in [('RaceWinner','races ahead'),('QualWinner','qualifying wins')]:
            overview[t+' '+key]=(f"""COUNTROWS(FILTER('Season', 'Season'[{field}] = 'Season'[Driver{t[-1]}])) + 0""","int")
    overview['Shared laps']=("SUM('Season'[Paired])","int")
    return dict(Race=race,Intervals=timing,Qualifying=qual,Season=overview)


def make_table(name,rows,metrics):
    fields = {k:("string" if any(isinstance(r[k],str) for r in rows) else "int64") for k in rows[0]}
    columns=[dict(name=k,dataType=t,sourceColumn=k,summarizeBy="none") for k,t in fields.items()]
    types=", ".join(k+("=nullable text" if t=="string" else "=Int64.Type") for k,t in fields.items())
    def literal(v):
        if v is None: return "null"
        if isinstance(v,str): return '"'+v.replace('"','""')+'"'
        return str(v)
    lines=["    {"+", ".join(literal(r[k]) for k in fields)+"}" for r in rows]
    expression="let\n  Source = #table(type table ["+types+"], {\n"+",\n".join(lines)+"\n  })\nin\n  Source"
    dax=[dict(name=n,expression=expr,**({"formatString":FORMATS[fmt]} if fmt!="text" else {}))
         for n,(expr,fmt) in metrics.items()]
    return dict(name=name,columns=columns,measures=dax,partitions=[dict(name=name,mode="import",
                source=dict(type="m",expression=expression.splitlines()))])


def lit(value):
    return {"expr":{"Literal":{"Value":value}}}


def colour(value):
    return {"solid":{"color":lit("'"+value+"'")}}


def props(**values):
    return [{"properties":values}]


class Page:
    def __init__(self,index,title,table,dax):
        self.name = IDS[index]
        self.folder = PAGES+self.name+"/"
        self.table,self.metrics = table,dax[table]
        self.n = 0
        save(self.folder+"page.json",dict(name=self.name,displayName=title,displayOption="FitToPage",
            width=1440,height=810,objects=dict(background=props(color=colour("#EDF0F5"),transparency=lit("0D")))),
            "item/report/definition/page/2.0.0")

    def field(self,k):
        return {"Measure" if k in self.metrics else "Column":
                {"Expression":{"SourceRef":{"Entity":self.table}},"Property":k}}

    def visual(self,kind,title,rect,sort=None,**roles):
        self.n += 1
        name = f"{int(self.name,16)*100+self.n:020x}"
        x,y,w,h = rect
        state = {role:{"projections":[dict(field=self.field(k),queryRef=self.table+"."+k,nativeQueryRef=k)
                                        for k in keys]} for role,keys in roles.items()}
        query = dict(queryState=state)
        if sort:
            query["sortDefinition"] = dict(sort=[dict(field=self.field(k),direction="Ascending") for k in sort])
        containers=dict(
            title=props(show=lit("true"),text=lit("'"+title+"'"),fontSize=lit("12D"),
                        bold=lit("true"),fontColor=colour("#202C40")),
            background=props(show=lit("true"),color=colour("#FFFFFF"),transparency=lit("0D")),
            border=props(show=lit("true"),color=colour("#D8DFE9"),radius=lit("9D")))
        visual=dict(visualType=kind,query=query,visualContainerObjects=containers)
        if kind=="slicer" and roles["Values"]==["Year"]:
            column={"Column":{"Expression":{"SourceRef":{"Source":"s"}},"Property":"Year"}}
            condition={"In":{"Expressions":[column],"Values":[[{"Literal":{"Value":f"'{self.default_year}'"}}]]}}
            selected={"Version":2,"From":[{"Name":"s","Entity":self.table,"Type":0}],"Where":[{"Condition":condition}]}
            visual["objects"]=dict(data=props(mode=lit("'Basic'")),selection=props(singleSelect=lit("true")),
                                   general=props(filter={"filter":selected}))
        save(self.folder+"visuals/"+name+"/visual.json",
             dict(name=name,position=dict(x=x,y=y,width=w,height=h,z=self.n,tabOrder=self.n),visual=visual),
             "item/report/definition/visualContainer/2.1.0")

    def slicer(self,title,rect,key):
        self.visual("slicer",title,rect,Values=[key])

    def card(self,title,rect,key):
        self.visual("card",title,rect,Values=[key])

    def chart(self,title,rect,fields,key="Lap",kind="lineChart"):
        self.visual(kind,title,rect,[key],Category=[key],Y=fields)

    def grid(self,title,rect,fields,sort):
        self.visual("tableEx",title,rect,["Year",*sort],Values=["Year",*fields])


def build(race,qual,summary,teams):
    global ROOT
    root=ROOT
    try:
        render(race,qual,summary,["#ff565e","#55d5ff"])
        for t in teams:
            ROOT=root/"TeamReports"/t["name"]
            ROOT.mkdir(parents=True,exist_ok=True)
            def subset(rows):
                return [r for r in rows if r["Team"]==t["name"]]
            render(subset(race),subset(qual),subset(summary),[t["color"],t["second"]])
    finally:
        ROOT=root


def render(race,qual,summary,palette):
    dax=measures()
    tables=[make_table(name,rows,dax[name]) for name,rows in
            [("Season",summary),("Race",[r for r in race if r["Gap"] is not None]),("Intervals",timing_rows(race)),("Qualifying",qual)] if rows]
    save(MODEL+"model.bim",dict(name="Pitwall",compatibilityLevel=1601,model=dict(
        culture="en-US",defaultPowerBIDataSourceVersion="powerBI_V3",tables=tables)))
    # Each report page uses one table at its native grain. No ambiguous many-to-many joins.
    definitions=[f"MEASURE '{t}'[{k}] =\n    "+e.replace("\n","\n    ") for t,m in dax.items()
                 for k,(e,fmt) in m.items() if any(tab["name"]==t for tab in tables)]
    (ROOT/"Measures.dax").write_text("DEFINE\n"+"\n\n".join(definitions)+"\n\nEVALUATE VALUES('"+tables[0]["name"]+"')\n",encoding="utf-8")
    save(MODEL+"definition.pbism",dict(version="1.0",settings={}),"item/semanticModel/definitionProperties/1.0.0")
    save("Pitwall.pbip",dict(version="1.0",artifacts=[{"report":{"path":REPORT.rstrip("/")}}],
         settings=dict(enableAutoRecovery=True)),"pbip/pbipProperties/1.0.0")
    save(REPORT+"definition.pbir",dict(version="4.0",datasetReference={"byPath":{"path":"../"+MODEL.rstrip("/")}}),
         "item/report/definitionProperties/2.0.0")
    save(DEF+"version.json",dict(version="2.0.0"),"item/report/definition/versionMetadata/1.0.0")
    name="Pitwall.json"
    save(REPORT+"StaticResources/RegisteredResources/"+name,dict(name="Pitwall",
         dataColors=[*palette,"#E2A130","#253549","#7B57A9","#138478"],
         background="#FFFFFF",foreground="#172132",tableAccent="#DD3547"))
    save(DEF+"report.json",dict(themeCollection=dict(customTheme=dict(name=name,reportVersionAtImport="5.55",type="RegisteredResources")),
         resourcePackages=[dict(name="RegisteredResources",type="RegisteredResources",
                               items=[dict(name=name,path=name,type="CustomTheme")])]),
         "item/report/definition/report/2.0.0")
    pages=[IDS[3],*IDS[:3]]
    save(PAGES+"pages.json",dict(pageOrder=pages,activePageName=pages[0]),"item/report/definition/pagesMetadata/1.0.0")
    def year_slicer(page,rect):
        page.default_year=max(row["Year"] for row in summary)
        page.slicer("Season",rect,"Year")
    if race:
        p=Page(3,"01  Season","Season",dax)
        year_slicer(p,(16,16,120,160))
        p.slicer("Team",(148,16,204,160),"Team")
        for i,k in enumerate(["D1 qualifying wins","D2 qualifying wins","D1 races ahead","D2 races ahead","Shared laps"]):
            p.card(k,(364+214*i,16,204,160),k)
        p.grid("Official results   ·   D1 is Driver1 and D2 is Driver2 for each weekend",
               (16,190,1408,604),["Round","Team","Track","Driver1","Driver2","D1Qual","D2Qual","QualWinner","D1Finish","D2Finish","RaceWinner","Paired"],["Round"])
        p=Page(0,"02  Race pace","Race",dax)
        year_slicer(p,(16,16,111,194))
        p.slicer("Circuit",(135,16,176,194),"Track")
        p.slicer("Phase",(319,16,135,194),"Phase")
        for i,(title,measure) in enumerate([("D1 faster · laps","D1 quicker"),("D2 faster · laps","D2 quicker"),
                ("Gap · + D1 ahead","Gap at line (s)"),("D2 gain · seconds","D2 gain (s)")]):
            p.card(title,(645+i*197,16,188,120),measure)
        p.slicer("Team",(462,16,175,194),"Team")
        p.card("D1 and D2",(645,144,779,66),"Selected drivers")
        p.chart("Gap in seconds   /   Select one team and circuit   ·   Positive when D1 leads",
                (16,224,1408,269),["Gap at line (s)"])
        p.chart("Lap time   /   Seconds",(16,507,697,287),["D1 pace (s)","D2 pace (s)"])
        p.chart("Gap to the race leader   /   Seconds",(727,507,697,287),["D1 to first (s)","D2 to first (s)"])
        p=Page(1,"03  Lap log","Intervals",dax)
        year_slicer(p,(16,16,110,160))
        p.slicer("Circuit",(134,16,179,160),"Track")
        p.slicer("Driver",(321,16,113,160),"Driver")
        p.slicer("Lap range",(442,16,149,160),"Lap")
        p.slicer("Team",(599,16,172,160),"Team")
        p.slicer("Tyres",(779,16,167,160),"Tyre")
        p.card("Mean time",(959,16,145,160),"Mean lap (s)")
        p.card("Fastest lap",(1114,16,145,160),"Best lap (s)")
        p.slicer("Event",(1269,16,155,160),"Event")
        p.grid("Intervals at the line   /   Empty intervals indicate no adjacent car on the same lap",
               (16,190,1408,604),["Round","Team","Track","Lap","Seat","Driver","Pos","Lap (s)","Tyre","Event","Ahead","Front (s)",
               "Behind","Rear (s)","RearLaps","Leader","Leader (s)"],["Round","Lap","Driver"])
    if qual:
        p=Page(2,"04  Qualifying","Qualifying",dax)
        year_slicer(p,(16,16,120,167))
        p.slicer("Team",(148,16,203,167),"Team")
        p.card("Sessions won by D1",(363,16,220,167),"Sessions won D1")
        p.card("Sessions won by D2",(595,16,220,167),"Sessions won D2")
        p.slicer("Circuit · select one for charts",(1021,16,403,167),"Track")
        p.slicer("Session",(827,16,182,167),"Session")
        p.grid("Classified lap times and sectors   /   Seconds   ·   Positive margin favours D1",
               (16,197,1408,266),["Round","Team","Track","Session","Driver1","Driver2","D1Rank","D1 classified","D1 S1 (s)","D1 S2 (s)","D1 S3 (s)",
               "D2Rank","D2 classified","D2 S1 (s)","D2 S2 (s)","D2 S3 (s)","Lap margin (s)"],["Round","Session"])
        p.chart("Mean teammate margin   /   Seconds   ·   Positive favours D1",(16,477,599,317),
                ["Lap margin (s)"],"Session","clusteredColumnChart")
        p.chart("Mean sector margins   /   Seconds   ·   Positive favours D1",(629,477,795,317),
                ["S1 margin (s)","S2 margin (s)","S3 margin (s)"],"Session","clusteredColumnChart")
