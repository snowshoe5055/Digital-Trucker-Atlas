#!/bin/bash
# Download one Geofabrik OpenStreetMap extract, politely: GitHub keeps a saved copy between runs
# (one per month, see the cache step), so this only downloads when the month's copy is missing.
# Usage: get-osm.sh <region path, e.g. north-america/us/new-york> <file>
set -euo pipefail
region="$1"; out="$2"
if [ -s "$out" ]; then echo "Using saved copy of $region ($(du -h "$out" | cut -f1))"; exit 0; fi
mkdir -p "$(dirname "$out")"
# --retry-all-errors: also retry a refused connection (Dec 11: one refusal silently skipped South Carolina)
curl -fL --retry 2 --retry-delay 30 --retry-all-errors \
  -A "Digital-Trucker-Atlas/1.0 (monthly data job; https://github.com/snowshoe5055/Digital-Trucker-Atlas)" \
  -o "$out" "https://download.geofabrik.de/${region}-latest.osm.pbf"
echo "Downloaded $region ($(du -h "$out" | cut -f1))"
