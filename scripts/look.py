import json,urllib.request,urllib.parse,collections,re
def J(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (Digital Trucker Atlas)'}),timeout=120).read())
for l in (0,1):
    u='https://maps.phoenix.gov/pub/rest/services/Public/TrafficRestrictions/MapServer/%d'%l
    d=J(u+'?f=json'); print([f['name'] for f in d['fields']],d.get('description'),d.get('copyrightText'))
    f=J(u+'/query?where=1%3D1&outFields=*&outSR=4326&resultRecordCount=2000&f=geojson')['features']; print(len(f),f[0]['properties'])
    print([x['properties'] for x in f if re.search('truck|weight|height|length',json.dumps(x['properties']),re.I)][:15])
