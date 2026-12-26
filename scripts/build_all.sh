#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "=== [1/5] Preparing Zoom-14 Suwon DEM Elevation Grid ==="
/usr/bin/python3 scripts/00_download_dem.py

echo "=== [2/5] Extracting Full Suwon-si GIS (38k Buildings, 10.5k Roads, Rail, Water, Landmarks) ==="
/usr/bin/python3 scripts/01_extract_suwon_gis.py

echo "=== [3/5] Building Hanbom High School 100% BIM (.blend + .glb) in Blender 4.0 ==="
blender --background --python scripts/02_build_hanbom_blend.py

echo "=== [4/5] Building Unified Suwon GTA + Hanbom Master Scene (.blend) in Blender 4.0 ==="
blender --background --python scripts/03_build_suwon_gta_master.py

echo "=== [5/5] Exporting Web-Streaming GTA Assets ==="
blender --background --python scripts/05_export_web_world.py

echo "=== BUILD COMPLETE ==="
echo "  Blender (Hanbom 100% BIM): output/blend/hanbom_high_school_complete.blend"
echo "  Blender (Full Suwon GTA) : output/blend/suwon_gta_hanbom_master.blend"
echo "  Playable GTA 3D Web App  : python3 -m http.server 8765 --directory web_gta_suwon"
