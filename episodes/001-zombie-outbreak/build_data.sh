#!/usr/bin/env bash
# Rebuilds every map layer and simulation this episode uses into .cache. Allow about 2 hours on 4 cores; most of it is the 1,000 outbreaks.
# Steps that are already done are skipped or repeated with the same result, because every run has a fixed seed.
#   bash episodes/001-zombie-outbreak/build_data.sh
set -euo pipefail
cd "$(dirname "$0")/../.."; P=.venv/bin/python; N=$(nproc)
$P studio/usa.py; $P studio/basemap.py; $P studio/overlays.py            # people, terrain, roads, weather, then the map textures
$P - <<'PY'
import sys; sys.path.insert(0, "studio"); import basemap                 # close-ups: name, longitude, latitude, width in km
for q in (("atl", -84.40, 33.75, 70), ("atl2", -84.40, 33.75, 130), ("msp", -93.26, 44.98, 90), ("bos", -71.06, 42.36, 90), ("cat", -118.42, 33.38, 70), ("lbi", -74.25, 39.70, 120), ("keys", -81.60, 24.66, 80)): print(basemap.patch(*q))
PY
run() { $P studio/sims/outbreak_hero.py "$@"; }                          # name, first city, day of the year it starts, seed, changed rules
run jan Atlanta 0 7 & run jul Atlanta 184 7 & run julfast Atlanta 184 7 '{"learn":25}' & wait
for k in $(seq 0 $((N - 1))); do $P studio/sims/outbreak_many.py $k $N 1000 & done; wait
for k in $(seq 0 $((N - 1))); do $P studio/sims/outbreak_many.py wall 36 $k $N & done; wait
for k in $(seq 0 $((N - 1))); do $P studio/sims/outbreak_many.py $k $N 200 '{"learn":25}' learn25 & done; wait
$P studio/sims/outbreak_rank.py episodes/001-zombie-outbreak/results.json
$P episodes/001-zombie-outbreak/check_facts.py
