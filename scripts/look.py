import json,re,urllib.parse,urllib.request,os
def G(u):
    try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Digital Trucker Atlas'}),timeout=90))
    except Exception as e: return {'e':str(e)}
os.makedirs('data/raw/co',exist_ok=True)
for n,u in (('poe','https://services.arcgis.com/yzB9WM8W0BO3Ql7d/arcgis/rest/services/POELocations/FeatureServer/'),('cos','https://services1.arcgis.com/V0JDguEsaeBdf94U/arcgis/rest/services/Truck_Routes/FeatureServer/')):
    for l in G(u+'?f=json').get('layers',[]):
        i=G(u+str(l['id'])+'?f=json'); r=G(u+str(l['id'])+'/query?where=1%3D1&outFields=*&outSR=4326&f=geojson&resultRecordCount=2000')
        print('LAYER',n,l,[f['name'] for f in i.get('fields',[])],i.get('copyrightText'),i.get('description','')[:300],len(r.get('features',[]))); json.dump(r.get('features',[]),open('data/raw/co/%s_%d.json'%(n,l['id']),'w'))
        if n=='poe':
            for f in r.get('features',[]): print('POE',f['properties'],f['geometry'])
    sid=G(u+'?f=json').get('serviceItemId'); y=G('https://www.arcgis.com/sharing/rest/content/items/%s?f=json'%sid); print('ITEM',n,y.get('title'),'LIC',y.get('licenseInfo'),'ACC',y.get('accessInformation'),y.get('snippet'),y.get('description'))
import urllib.request,io,os,time,concurrent.futures as cf
from PIL import Image,ImageDraw
exec(open('scripts/tiles.py').read()); os.makedirs('data/raw/co',exist_ok=True)
W,HT=480,340 # 2
def tile(a,w):
    n,la,lo=a; h=w*HT/W*.83
    u='https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export?bbox=%.6f,%.6f,%.6f,%.6f&bboxSR=4326&imageSR=3857&size=%d,%d&format=jpg&f=image'%(lo-w/2,la-h/2,lo+w/2,la+h/2,W,HT)
    for i in range(4):
        try: im=Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Digital Trucker Atlas'}),timeout=60).read())).convert('RGB'); break
        except Exception as e: im=Image.new('RGB',(W,HT),'gray'); time.sleep(3)
    d=ImageDraw.Draw(im); d.rectangle((0,0,150,13),fill='black'); d.text((3,1),n,fill='yellow'); d.line((W/2-6,HT/2,W/2+6,HT/2),fill='red'); d.line((W/2,HT/2-6,W/2,HT/2+6),fill='red')
    for x in range(0,W,60): d.line((x,HT-5,x,HT),fill='yellow')
    for y in range(0,HT,60): d.line((0,y,5,y),fill='yellow')
    return im
for nm,L,w,per in (('st',A,.010,12),('br',B,.005,12)):
    with cf.ThreadPoolExecutor(6) as e: T=list(e.map(lambda a:tile(a,w),L))
    for k in range(0,len(T),per):
        g=T[k:k+per]; s=Image.new('RGB',(W*4+12,(HT+4)*((len(g)+3)//4)),'white')
        for i,t in enumerate(g): s.paste(t,((i%4)*(W+4),(i//4)*(HT+4)))
        s.save('data/raw/co/sheet_%s%d.jpg'%(nm,k//per),quality=88); print('SHEET',nm,k//per)
# 2b
# 3
# 4
# again
# again
