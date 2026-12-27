import json,urllib.request as r,urllib.parse as u,re,html
UA={'User-Agent':'Mozilla/5.0 (DigitalTruckerAtlas; github.com/snowshoe5055/Digital-Trucker-Atlas)'}
L=open('scratch/log.txt','w')
def say(*a):print(*a,flush=True);print(*a,file=L,flush=True)
def raw(U,t=90):return r.urlopen(r.Request(U,headers=UA),timeout=t).read()
def J(U,**p):return json.loads(raw(U+'?'+u.urlencode(dict(p,f=p.get('f','json')))))
B='https://gis.penndot.pa.gov/arcgis/rest/services/opendata/'
for s in ('roadwaysegments','roadwayadmin','roadwaytraffic'):
    for l in J(B+s+'/MapServer').get('layers',[]):
        d=J(f"{B}{s}/MapServer/{l['id']}");F=[f['name'] for f in d.get('fields') or []];say(s,l['id'],l['name'],d.get('geometryType'),d.get('copyrightText'),F)
        sr=[f for f in F if re.fullmatch('ST_RT_NO|SR|STATE_ROUTE|ST_RT_NUM',f)]
        if not sr:continue
        for w in (f"{sr[0]} LIKE '93%'",f"{sr[0]} >= 9301 AND {sr[0]} <= 9399"):
            try:
                g=json.loads(raw(f"{B}{s}/MapServer/{l['id']}/query?"+u.urlencode({'where':w,'outFields':'*','outSR':4326,'f':'geojson','returnGeometry':'true'})))
                if g.get('features'):json.dump(g,open(f"scratch/{s}{l['id']}.json",'w'));say('  ->',len(g['features']),w);break
                say('  none',w,str(g)[:200])
            except Exception as x:say('  err',w,x)
def page(n,U):
    try:
        t=re.sub(r'\s+',' ',html.unescape(re.sub(r'<(script|style).*?</\1>|<[^>]+>',' ',raw(U).decode('utf8','ignore'),flags=re.S)));open(f'scratch/{n}.txt','w').write(t);say(n,len(t))
    except Exception as x:say(n,'FAIL',str(x)[:100])
V='https://law.lis.virginia.gov/vacode/title46.2/'
page('va1302',V+'chapter13/section46.2-1302/');page('va1044',V+'chapter10/section46.2-1044/');page('va1118',V+'chapter10/section46.2-1118/')
page('oh5537','https://codes.ohio.gov/ohio-administrative-code/chapter-5537-2');page('oh55373','https://codes.ohio.gov/ohio-administrative-code/chapter-5537-3')
for n in ('5537-2-07','5537-2-09','5537-2-10','5537-2-11','5537-2-17','5537-3-01','5537-3-02','5537-3-03'):page('oac'+n,'https://codes.ohio.gov/ohio-administrative-code/rule-'+n)
page('oh4511214','https://codes.ohio.gov/ohio-revised-code/section-4511.214')
page('vdotsnow','https://www.vdot.virginia.gov/travel-traffic/travel-tools-tips/winter-travel/')
L.close()
