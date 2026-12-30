import json,os,re,urllib.request,urllib.parse,subprocess
os.makedirs('data/raw/dc',exist_ok=True)
def get(u,t=120):
    for i in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (Digital Trucker Atlas)'}),timeout=t).read()
        except Exception as e: err=e
    print('FAIL',u,err); return b''
A='https://www.arcgis.com/sharing/rest/content/items/'
B='https://maps2.dcgis.dc.gov/dcgis/rest/services/'
for n,i in (('m1','cb01772a88e04df684c2721ac80d9580'),('m2','338ec230e38840edae5eeb15c3eebc1f')):
    d=get(A+i+'/data'); open('data/raw/dc/%s.pdf'%n,'wb').write(d); print('pdf',n,len(d), get(A+i+'?f=json')[:700])
    print(subprocess.run(['pdfinfo','data/raw/dc/%s.pdf'%n],capture_output=True,text=True).stdout)
    print(subprocess.run(['pdftotext','-layout','data/raw/dc/%s.pdf'%n,'-'],capture_output=True,text=True).stdout[:14000])
    subprocess.run(['pdftotext','-bbox','data/raw/dc/%s.pdf'%n,'data/raw/dc/%s.html'%n])
for i in ('916d50266f1143e682e22fa518a9f56c','aa72b4d6a8454b02a4d6606297aba829','6c6379d0de3249418b908ae1d4db5bfe'):
    d=json.loads(get(A+i+'/data?f=json') or '{}')
    for l in d.get('operationalLayers',[]): print('LAYER',i[:6],l.get('title'),l.get('url'))
def grab(name,url):
    d=json.loads(get(url+'/query?'+urllib.parse.urlencode({'where':'1=1','outFields':'*','outSR':4326,'f':'geojson'})) or '{}');f=d.get('features',[])
    print('##',name,len(f),f and f[0]['properties'])
    if f: json.dump(d,open('data/raw/dc/%s.geojson'%name,'w'))
d=json.loads(get(B+'DDOT/Tunnel/MapServer?f=json') or '{}'); print([(l['id'],l['name']) for l in d.get('layers',[])])
for l in d.get('layers',[])[:8]: grab('tun%d'%l['id'],B+'DDOT/Tunnel/MapServer/%d'%l['id'])
h=json.loads(get('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':'owner:laurina.bird@dc.gov_DCGIS type:"Hub Page"','num':50,'f':'json'})) or '{}')
for r in h.get('results',[]):
    v=json.loads(get(A+r['id']+'/data?f=json') or '{}')
    md=re.findall(r'"markdown": ?"((?:[^"\\]|\\.)*)"',json.dumps(v))
    print('\nPAGE',r['title'],r['id']); t=' '.join(md).replace('\\n',' ').replace('\\"',"'"); t=re.sub(r'<a [^>]*href=\'([^\']*)\'[^>]*>',r' [\1] ',t); print(re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',t))[:7000])
