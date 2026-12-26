#!/usr/bin/env python3
"""
Export web-streaming 3D assets from Blender & processed GIS data into web_gta_suwon/assets/
for the playable GTA-style Suwon & Hanbom 3D Open-World Engine:
  - hanbom_high_school_complete.glb (100% Blender BIM of Hanbom High School)
  - suwon_landmarks.glb             (Blender-built Hwaseong Fortress, 4 Gates, Haenggung, Big Bird, KT Wiz, Gwanggyo, Samsung)
  - suwon_dem_web.json              (128x128 Zoom-14 real Suwon elevation grid in local meters)
  - suwon_buildings_38k.bin         (Packed Float32 binary of all 37,996 real Suwon buildings for 60fps InstancedMesh!)
  - suwon_roads_web.json            (Real road network for 3D asphalt ribbons, GTA AI traffic splines, and radar minimap)
  - suwon_water_web.json            (Real Suwon lakes/reservoirs & rivers)
"""
import json
import math
import os
import shutil
import struct
import sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

PROC_DIR = os.path.join(BASE_DIR, "data", "processed")
WEB_ASSETS = os.path.join(BASE_DIR, "web_gta_suwon", "assets")
os.makedirs(WEB_ASSETS, exist_ok=True)


def export_landmarks_glb_if_in_blender():
    try:
        import bpy
        from blender_lib.materials import build_palette
        from blender_lib.suwon_city import LocalDemSampler
        from blender_lib.suwon_landmarks import build_suwon_landmarks
        from blender_lib.mesh_utils import ensure_collection
    except ImportError:
        return False

    bpy.ops.wm.read_factory_settings(use_empty=True)
    pal = build_palette()
    dem = LocalDemSampler(os.path.join(PROC_DIR, "suwon_dem.npz"))
    with open(os.path.join(PROC_DIR, "suwon_water_green.json"), "r", encoding="utf-8") as f:
        wg = json.load(f)
    with open(os.path.join(PROC_DIR, "suwon_railways.json"), "r", encoding="utf-8") as f:
        rail = json.load(f)

    col = ensure_collection("Suwon_Landmarks")
    build_suwon_landmarks(pal, wg["fortress_walls"], rail["stations"], dem.sample_xy, root_col=col)

    out_glb = os.path.join(WEB_ASSETS, "suwon_landmarks.glb")
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
        export_lights=False,
        export_cameras=False,
    )
    print(f"[WEB] Exported {out_glb} ({os.path.getsize(out_glb)/1024/1024:.2f} MB)")
    return True


def export_gis_web_bundles():
    from pyproj import Transformer

    # 1. Copy Hanbom High School complete GLB
    src_hb = os.path.join(BASE_DIR, "output", "glb", "hanbom_high_school_complete.glb")
    dst_hb = os.path.join(WEB_ASSETS, "hanbom_high_school_complete.glb")
    if os.path.exists(src_hb):
        shutil.copy2(src_hb, dst_hb)
        print(f"[WEB] Copied {dst_hb} ({os.path.getsize(dst_hb)/1024/1024:.2f} MB)")

    # 2. Export 128x128 Suwon DEM heightfield
    d = np.load(os.path.join(PROC_DIR, "suwon_dem.npz"))
    elev = d["elev"].astype(np.float32)
    z_zoom, x0, y0 = int(d["z"]), int(d["x0"]), int(d["y0"])
    orig_lon, orig_lat, orig_elev = float(d["origin_lon"]), float(d["origin_lat"]), float(d["origin_elev"])
    h_img, w_img = elev.shape
    n_tiles = 2.0 ** z_zoom

    inv_proj = Transformer.from_crs(
        f"+proj=tmerc +lat_0={orig_lat} +lon_0={orig_lon} +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs",
        "EPSG:4326",
        always_xy=True,
    )
    nx, ny = 128, 128
    min_x, max_x = -4600.0, 11200.0
    min_y, max_y = -4400.0, 10600.0
    xs = np.linspace(min_x, max_x, nx)
    ys = np.linspace(min_y, max_y, ny)
    xx, yy = np.meshgrid(xs, ys)
    lon, lat = inv_proj.transform(xx, yy)
    lat_rad = np.radians(lat)
    px = ((lon + 180.0) / 360.0 * n_tiles - x0) * 256.0
    py = ((1.0 - np.arcsinh(np.tan(lat_rad)) / math.pi) / 2.0 * n_tiles - y0) * 256.0
    ix = np.clip(px.astype(np.int32), 0, w_img - 2)
    iy = np.clip(py.astype(np.int32), 0, h_img - 2)
    fx = np.clip(px - ix, 0.0, 1.0)
    fy = np.clip(py - iy, 0.0, 1.0)
    asl = (
        (elev[iy, ix] * (1.0 - fx) + elev[iy, ix + 1] * fx) * (1.0 - fy)
        + (elev[iy + 1, ix] * (1.0 - fx) + elev[iy + 1, ix + 1] * fx) * fy
    )
    rel = asl - orig_elev
    r_hb = np.hypot(xx / 95.0, yy / 80.0)
    t = np.clip((r_hb - 1.0) / 0.8, 0.0, 1.0)
    smooth_t = t * t * (3.0 - 2.0 * t)
    rel = np.where(r_hb < 1.0, -0.55, np.where(r_hb < 1.8, rel * smooth_t - 0.12, rel - 0.12))

    dem_web = {
        "nx": nx,
        "ny": ny,
        "minX": min_x,
        "maxX": max_x,
        "minY": min_y,
        "maxY": max_y,
        "heights": [round(float(v), 2) for v in rel.flatten()],
    }
    dem_path = os.path.join(WEB_ASSETS, "suwon_dem_web.json")
    with open(dem_path, "w", encoding="utf-8") as f:
        json.dump(dem_web, f)
    print(f"[WEB] Exported {dem_path} ({os.path.getsize(dem_path)/1024:.1f} KB)")

    # 3. Export ALL 37,996 Real Suwon Buildings as packed Float32 binary (8 floats per building: cx, cy, z, w, d, h, yaw, cat_id)
    with open(os.path.join(PROC_DIR, "suwon_buildings.json"), "r", encoding="utf-8") as f:
        buildings = json.load(f)

    cat_map = {"apartments": 0, "commercial": 1, "residential": 2, "school": 3, "public": 3, "industrial": 4, "utility": 4}
    buf = bytearray()
    n_packed = 0
    for b in buildings:
        fp = b["fp"]
        if len(fp) < 4:
            continue
        # Estimate dominant orientation from longest footprint edge
        best_len = 0.0
        best_ang = 0.0
        for i in range(len(fp) - 1):
            dx = fp[i + 1][0] - fp[i][0]
            dy = fp[i + 1][1] - fp[i][1]
            L = math.hypot(dx, dy)
            if L > best_len:
                best_len = L
                best_ang = math.atan2(dy, dx)
        ca, sa = math.cos(-best_ang), math.sin(-best_ang)
        cx, cy = float(b["cx"]), float(b["cy"])
        us = [(p[0] - cx) * ca - (p[1] - cy) * sa for p in fp]
        vs = [(p[0] - cx) * sa + (p[1] - cy) * ca for p in fp]
        bw = max(3.5, min(140.0, max(us) - min(us)))
        bd = max(3.5, min(140.0, max(vs) - min(vs)))
        bh = float(b["h"])
        bz = float(b["z"])
        cid = float(cat_map.get(b["cat"], 2))
        buf.extend(struct.pack("<8f", cx, cy, bz, bw, bd, bh, best_ang, cid))
        n_packed += 1

    bldg_bin_path = os.path.join(WEB_ASSETS, "suwon_buildings_38k.bin")
    with open(bldg_bin_path, "wb") as f:
        f.write(buf)
    print(f"[WEB] Exported {bldg_bin_path}: {n_packed:,} buildings ({len(buf)/1024/1024:.2f} MB)")

    # 4. Export Major Roads + Local Roads near Hanbom for 3D rendering, GTA AI Traffic & Minimap
    with open(os.path.join(PROC_DIR, "suwon_roads.json"), "r", encoding="utf-8") as f:
        roads = json.load(f)

    major_cls = {"motorway", "trunk", "primary", "secondary", "tertiary"}
    web_roads = []
    for r in roads:
        pts = r["pts"]
        if len(pts) < 2:
            continue
        dist = math.hypot(pts[0][0], pts[0][1])
        is_major = r["cls"] in major_cls
        if is_major or dist < 1100.0:
            web_roads.append({
                "c": 1 if is_major else 0,
                "w": r["w"],
                "n": r["name"],
                "p": [[round(p[0], 1), round(p[1], 1), round(p[2], 1)] for p in pts],
            })
    roads_path = os.path.join(WEB_ASSETS, "suwon_roads_web.json")
    with open(roads_path, "w", encoding="utf-8") as f:
        json.dump(web_roads, f, ensure_ascii=False)
    print(f"[WEB] Exported {roads_path}: {len(web_roads):,} road polylines ({os.path.getsize(roads_path)/1024:.1f} KB)")

    # 5. Export Water Bodies & Rivers
    with open(os.path.join(PROC_DIR, "suwon_water_green.json"), "r", encoding="utf-8") as f:
        wg = json.load(f)
    water_web = {
        "lakes": [{"z": round(w["z"], 1), "fp": [[round(p[0], 1), round(p[1], 1)] for p in w["fp"]]} for w in wg["waters"] if w["area"] > 800],
        "rivers": [{"w": ww["w"], "p": [[round(p[0], 1), round(p[1], 1), round(p[2], 1)] for p in ww["pts"]]} for ww in wg["waterways"]],
    }
    water_path = os.path.join(WEB_ASSETS, "suwon_water_web.json")
    with open(water_path, "w", encoding="utf-8") as f:
        json.dump(water_web, f)
    print(f"[WEB] Exported {water_path} ({os.path.getsize(water_path)/1024:.1f} KB)")


def main():
    export_landmarks_glb_if_in_blender()
    export_gis_web_bundles()


if __name__ == "__main__":
    main()
