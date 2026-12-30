import subprocess
r=subprocess.run('python3 scripts/fetch_arizona.py && md5sum data/az-truck.geojson data/az-clearances.geojson data/official-stops/AZ-rest.geojson; date > data/raw/az/ran.txt',shell=True,capture_output=True,text=True)
print('OUT',(r.stdout+r.stderr)[-1500:].replace('\n','\nOUT '))
