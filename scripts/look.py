import json,os,time,urllib.parse,urllib.request
UA={'User-Agent':'Digital Trucker Atlas'}
def g(u,t=40,d=None):
    for i in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,d,UA),timeout=t))
        except Exception as x: e=x; time.sleep(3)
    return {'err':str(e)}
S=json.load(open('scripts/spots.json')); H={}; P={}
for k,(s,i,lo,la,h,v) in enumerate(S):
    r=g('https://api.openstreetmap.org/api/0.6/way/%d/history.json'%i)
    ch=[];last=None
    for e in r.get('elements',[]):
        t=e.get('tags',{}); m=t.get('maxheight')
        if m!=last: ch.append([e['timestamp'][:10],m,e['changeset']]); last=m
    t=(r.get('elements') or [{}])[-1].get('tags',{})
    H[i]={'ch':ch,'tags':{a:b for a,b in t.items() if 'height' in a or a in('note','fixme','source','ref','name','bridge','tunnel','layer','oneway','covered')}}
    if ch and ch[-1][2]:
        c=g('https://api.openstreetmap.org/api/0.6/changeset/%d.json'%ch[-1][2]); c=c.get('changeset') or (c.get('elements') or [{}])[0]
        H[i]['cs']={a:(c.get('tags') or {}).get(a) for a in('comment','source','imagery_used')}
    q=g('https://api.openstreetcam.org/2.0/photo/?'+urllib.parse.urlencode({'lat':la,'lng':lo,'radius':150,'itemsPerPage':60,'orderBy':'id','orderDirection':'desc'}))
    if k<2: print(str(q)[:1500])
    P[i]=(q.get('result') or {}).get('data') or q.get('err')
    print(s,i,len(P[i]) if isinstance(P[i],list) else P[i],ch[-1:],flush=True); time.sleep(.4)
os.makedirs('data/raw/heights',exist_ok=True)
json.dump(H,open('data/raw/heights/history.json','w')); json.dump(P,open('data/raw/heights/photos.json','w'))
