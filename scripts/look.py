import subprocess
print(subprocess.run('python3 scripts/fetch_dc.py && md5sum data/dc-routes.geojson data/dc-clearances.geojson; cp data/dc-*.geojson data/raw/dc/',shell=True,capture_output=True,text=True))
