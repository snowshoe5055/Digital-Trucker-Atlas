import json,os,re,time,urllib.parse,urllib.request
D='data/raw/ks/'
src=open('scripts/look1.py').read(); exec(src[:src.index("B='https://kanplan")])
B='https://kanplan.ksdot.gov/arcgis_web_adaptor/rest/services'
u='https://services1.arcgis.com/EvtgI3PZ9PyCGJZS/arcgis/rest/services'
for q in(u+'/Topeka_Truck_Routes/FeatureServer?f=json',u+'?f=json'): print(str(js(q))[:3000])
m=js(u+'/Topeka_Truck_Routes/FeatureServer?f=json')
for l in m.get('layers',[]):
    x='%s/Topeka_Truck_Routes/FeatureServer/%d'%(u,l['id']); i=js(x+'?f=json'); print(l,[f['name'] for f in i.get('fields',[])],i.get('copyrightText'),i.get('editingInfo')); save('topeka_%d.json'%l['id'],layer(x))
print(str(js('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':'title:"Topeka Truck Routes"','f':'json'})).get('results'))[:2500])
for s in('Posted_Bridges','Vertical_Clearances','Restricted_Bridges','State_Bridges'):
    i=js(B+'/Structures/'+s+'/MapServer/info/iteminfo?f=json'); print(s,str(i.get('description'))[:700],i.get('licenseInfo'),i.get('accessInformation'))
F='STR_NAME,LOCATION,FACILITY,FEATINT,INV_RTE_1,OPPOSTCL,CORP_STATUS,BUILT_DATE,MODIFIED_DATE,DES_LOAD_POST_3,DES_LOAD_POST_3S2,DES_LOAD_POST_33,VERT_CLEAR,COUNTYNAME,UNDER_CONSTRUCTION,LATITUDE,LONGITUDE,STRUCT_HI,NBI_8,DESIGNMAIN'
save('state_bridges.json',layer(B+'/Structures/State_Bridges/MapServer/0',extra={'outFields':F}))
F='BRIDGE_ID,NBI_RATING,FACILITY,LOCATION,FEATINT,LATITUDE,LONGITUDE,COUNTY,VCLROVER_ENG,REFVUC,VCLRUNDER_ENG,POSTING,OPPOSTCL,INSPDATE,STRUCT_NUM,OWNER,CUSTODIAN,ORLOAD,IRLOAD'
save('local_bridges.json',layer(B+'/Structures/Non_State_Bridges/MapServer/0',"OPPOSTCL<>'A' OR VCLRUNDER_ENG BETWEEN 1 AND 15.5 OR VCLROVER_ENG BETWEEN 1 AND 15.5",{'outFields':F}))
for q in('truck route Wichita owner','Wichita Truck Route Map','Overland Park Truck Route','Hutchinson Truck Route','Salina Kansas Truck','Dodge City truck route','Garden City Kansas truck route','Emporia truck route','Newton Kansas truck routes','Unified Government truck routes','Johnson County AIMS truck routes','Derby Kansas truck route','Leavenworth truck route','Shawnee Kansas truck route'):
    r=js('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':q,'f':'json','num':6}))
    for x in r.get('results',[]): print('AGOL',q,'|',x['title'],'|',x['type'],'|',x['owner'],'|',x.get('url'),'|',x['id'])
for n,x in {'wichita_code':'https://library.municode.com/ks/wichita/codes/code_of_ordinances','wic':'https://gis.wichita.gov/arcgis/rest/services?f=json','aims':'https://maps.jocogov.org/arcgis/rest/services?f=json','kck':'https://gisweb.wycokck.org/arcgis/rest/services?f=json','khp':'https://kansashighwaypatrol.gov/ej4g','kdotrest':'https://www.ksdot.gov/travel/rest-areas','kta':'https://www.ksturnpike.com/travel/service-areas','ktaosw':'https://www.ksturnpike.com/commercial-vehicles'}.items():
    b=raw(x,n=1); print('PAGE',n,len(b or b''), re.sub(r'\s+',' ',re.sub(r'<script.*?</script>|<style.*?</style>|<[^>]+>',' ',(b or b'').decode('utf8','ignore'),flags=re.S))[:2600])
