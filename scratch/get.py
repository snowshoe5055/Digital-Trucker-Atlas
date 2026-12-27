import json,urllib.request as r,urllib.parse as u,time,re,html
UA={'User-Agent':'Mozilla/5.0 (DigitalTruckerAtlas; github.com/snowshoe5055/Digital-Trucker-Atlas)'}
L=open('scratch/log.txt','w')
def say(*a):print(*a,flush=True);print(*a,file=L,flush=True)
def raw(U,d=None,t=60):return r.urlopen(r.Request(U,data=d,headers=UA),timeout=t).read()
def J(U,**p):return json.loads(raw(U+('?'+u.urlencode(p) if p else '')))
def ov(q):
    for t in range(9):
        H=['https://overpass-api.de/api/interpreter','https://maps.mail.ru/osm/tools/overpass/api/interpreter','https://overpass.private.coffee/api/interpreter'][t%3]
        try:return json.loads(raw(H,u.urlencode({'data':q}).encode(),200))['elements']
        except Exception as e:say('ov',H[8:25],e);time.sleep(8)
e=ov('[out:json][timeout:180];(way[highway=escape](24,-125,50,-66););out tags geom;');json.dump(e,open('scratch/escape.json','w'),separators=(',',':'));say('US escape ways',len(e or []))
e=ov('[out:json][timeout:180];(nwr[~"^(name|description|note|service)$"~"(runaway|escape ramp|truck escape|arrest(er|or) bed)",i](39.6,-80.6,42.4,-74.6););out tags center;');json.dump(e,open('scratch/runaway.json','w'));say('PA runaway names',len(e or []))
for q in ('runaway truck ramp','truck escape ramp','penndot truck ramp','runaway ramp pennsylvania'):
    try:
        for x in J('https://www.arcgis.com/sharing/rest/search',q=q+' type:"Feature Service"',num=20,f='json')['results']:say('AGO',q,'|',x['title'],'|',x['owner'],x.get('url'))
    except Exception as x:say('ago',x)
for B in ('https://gis.penndot.pa.gov/arcgis/rest/services','https://gis.penndot.gov/arcgis/rest/services','https://gis.penndot.pa.gov/gis/rest/services','https://gis.penndot.gov/gis/rest/services','https://mapservices.pasda.psu.edu/server/rest/services/pasda'):
    try:
        d=J(B,f='json');S=[(s['name'],s['type']) for s in d.get('services',[])];F=d.get('folders',[]);say(B,len(S),F)
        for f in F:
            try:S+=[(s['name'],s['type']) for s in J(B+'/'+f,f='json').get('services',[])]
            except Exception as x:say(f,x)
        say(sorted(set(S)))
        base=B.replace('/pasda','') if 'pasda' in B else B
        for n,t in S:
            if t in('MapServer','FeatureServer') and re.search('rms|roadway|safety|traffic|penndot|opendata|truck|asset|one.?map',n,re.I):
                try:
                    for l in J(f'{base}/{n}/{t}',f='json').get('layers',[]):
                        if re.search('ramp|truck|escape|runaway|grade|hill|sign',l['name'],re.I):say('  LAYER',n,t,l['id'],l['name'])
                except Exception as x:say(n,str(x)[:60])
    except Exception as x:say(B,str(x)[:100])
def page(n,U,pat=None,w=1500):
    try:
        b=raw(U)
        if b[:4]==b'%PDF':open(f'scratch/{n}.pdf','wb').write(b);say(n,'pdf',len(b));return
        t=re.sub(r'\s+',' ',html.unescape(re.sub(r'<(script|style).*?</\1>|<[^>]+>',' ',b.decode('utf8','ignore'),flags=re.S)));open(f'scratch/{n}.txt','w').write(t);say(n,len(t))
    except Exception as x:say(n,'FAIL',str(x)[:100])
V='https://law.lis.virginia.gov/vacode/title46.2/'
for a,s in(('chapter8','870'),('chapter8','803.1'),('chapter8','804'),('chapter8','1300'),('chapter10','1043'),('chapter10','1112'),('chapter10','1104'),('chapter10','1224.1'),('chapter10','1117'),('chapter10','1129.1'),('chapter10','1126'),('chapter10','1125'),('chapter10','1122'),('chapter10','1124')):page('va'+s,f'{V}{a}/section46.2-{s}/')
page('vaidle','https://law.lis.virginia.gov/admincode/title9/agency5/chapter40/section5670/')
page('vaidle2','https://law.lis.virginia.gov/admincode/title9/agency5/chapter40/partII/article41/')
page('aaroads','https://www.aaroads.com/forum/index.php?topic=16976.25');page('aaroads1','https://www.aaroads.com/forum/index.php?topic=16976.0')
page('os8','https://dam.assets.ohio.gov/image/upload/transportation.ohio.gov/permits/special-hauling/os-8.pdf')
for s in ('5577.05','4511.21','4511.25','4513.38','4511.27'):page('oh'+s,'https://codes.ohio.gov/ohio-revised-code/section-'+s)
page('ohtp','https://codes.ohio.gov/ohio-administrative-code/rule-5537-2-09')
page('ohtpk','https://www.ohioturnpike.org/travelers/commercial-carriers')
P='https://www.legis.state.pa.us/WU01/LI/LI/CT/HTM/75/00.0'
for s in('33.062','33.013','33.063','49.021','49.023','49.024'):page('pa'+s,P+s+'.000..HTM')
page('paidle','https://www.legis.state.pa.us/WU01/LI/LI/US/HTM/2008/0/0124..HTM')
L.close()
