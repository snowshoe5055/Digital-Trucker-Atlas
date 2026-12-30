import json,re,time,urllib.request,urllib.parse
def get(u,data=None,t=150):
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,data=data,headers={'User-Agent':'Digital Trucker Atlas (github.com/snowshoe5055)'}),timeout=t).read()
        except Exception as e: err=e; time.sleep(8)
    print('FAIL',u[:120],err); return b''
q='''[out:json][timeout:120];(way[highway~"^(primary|secondary|tertiary|trunk|unclassified)$"][name~"^(South|North|East|West) (Buckeye Road|Washington Street|Jefferson Street|16th Street|19th Avenue|7th Street|Lincoln Street|Grant Street)$"](33.415,-112.25,33.455,-111.96););out tags geom;'''
q2='''[out:json][timeout:120];(way[highway][maxheight](31.3,-114.9,37.0,-109.0););out tags geom;'''
for n,x in (('phx',q),('maxheight',q2)):
    for h in ('https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter'):
        d=get(h,urllib.parse.urlencode({'data':x}).encode())
        if d: break
    open('data/raw/az/%s.json'%n,'wb').write(d); print(n,len(d))
