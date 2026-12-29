import json,urllib.request,urllib.parse
UA={'User-Agent':'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def get(u,**p):
    p.setdefault('f','json')
    try:
        with urllib.request.urlopen(urllib.request.Request(u+'?'+urllib.parse.urlencode(p),headers=UA),timeout=60) as r: return json.load(r)
    except Exception as e: return {'error':str(e)[:150]}
def tidy(x): return {k:(v[:90] if isinstance(v,str) else v) for k,v in x.items() if v not in(None,'',' ',0)}
def svc(u,want=None):
    d=get(u); ls=d.get('layers',[])+d.get('tables',[]); print('##',u,d.get('error') or '',[(l['id'],l['name']) for l in ls][:60],(d.get('copyrightText') or '')[:200],flush=True)
    for l in ls:
        if want is not None and not any(w in l['name'].lower() for w in want): continue
        if l.get('subLayerIds'): continue
        v=u+'/%d'%l['id']; m=get(v); n=get(v+'/query',where='1=1',returnCountOnly='true').get('count')
        print('  LAYER',l['id'],l['name'],m.get('geometryType'),n,[f['name'] for f in m.get('fields') or []][:60])
        f=get(v+'/query',where='1=1',outFields='*',resultRecordCount=2,returnGeometry='false').get('features') or []
        for x in f: print('     eg',json.dumps(tidy(x['attributes']))[:900],flush=True)
G='https://gisp.itd.idaho.gov/server/rest/services'
d=get(G);print('ROOT',d.get('error'),d.get('folders'),[x['name'] for x in d.get('services',[])])
for f in d.get('folders') or []:
    e=get(G+'/'+f);print('   ',f,[x['name']+':'+x['type'] for x in e.get('services',[])][:80],flush=True)
svc(G+'/GDWarehouse/Freight_And_Rail/MapServer',[''])
svc(G+'/GDWarehouse/Assets/MapServer',['bridge','rest','sign','ramp','entry','weigh','tunnel'])
P='https://services.arcgis.com/pA2nEVnB6tquxgOW/arcgis/rest/services/'
for n in('Trucks_Restricted_Signs','Runaway_Truck_Ramps_2023','TruckParkingSupply','WinterChainsRequiredRoutes','Freight_Network_High_Clearance_Routes','Freight_Networks_Utah'): svc(P+n+'/FeatureServer',[''])
svc('https://services1.arcgis.com/99lidPhWCzftIe9K/arcgis/rest/services/PortsOfEntry/FeatureServer',[''])
svc('https://services6.arcgis.com/KaHXE9OkiB9e63uE/arcgis/rest/services/UDOT_Structures_Open_Data_Copy/FeatureServer',[''])
svc('https://central.udot.utah.gov/central/rest/services/Maintenance/Facility_Inventory_OMS/MapServer',['rest','port','weigh','brake','chain','facil','ramp'])
svc('https://roads.udot.utah.gov/server/rest/services/Public/Highway_Feature_Inventory/MapServer',['rest','port','weigh','brake','chain','ramp'])
R='https://roads.udot.utah.gov/server/rest/services';d=get(R);print('ROOT',d.get('error'),d.get('folders'))
for f in d.get('folders') or []:
    e=get(R+'/'+f);print('   ',f,[x['name']+':'+x['type'] for x in e.get('services',[])][:80],flush=True)
