#!/usr/bin/env python3
"""
Extract complete Suwon-si GIS datasets from data/raw/suwon_full.osm.pbf into local meter coordinates
centered at Hanbom High School (0, 0, 0) = (126.9693254 E, 37.2592057 N, 32.7m ASL).

Outputs in data/processed/:
  - suwon_boundary.json      : Suwon-si municipal polygon + 4 Gu district polygons (권선구, 팔달구, 장안구, 영통구)
  - suwon_buildings.json     : All real OSM buildings across Suwon-si with height, levels, category, district, base_z
  - suwon_roads.json         : All real roads/highways/bridges across Suwon-si with width, lanes, class, name, z-profile
  - suwon_railways.json      : All rail/subway lines & stations across Suwon-si
  - suwon_water_green.json   : Rivers, lakes/reservoirs, parks, forests, pitches, fortress walls
  - suwon_landmarks.json     : Major landmarks, schools, stadiums, Hwaseong gates, stations, district centers
  - hanbom_campus_gis.json   : Exact satellite-traced polygons of Hanbom High School & Gwonseon Administrative Town
"""
import json
import math
import os
import subprocess
import numpy as np
from pyproj import Transformer
from shapely.geometry import shape, Point, Polygon, MultiPolygon, LineString
from shapely.prepared import prep

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PBF_PATH = os.path.join(BASE_DIR, "data", "raw", "suwon_full.osm.pbf")
DEM_PATH = os.path.join(BASE_DIR, "data", "processed", "suwon_dem.npz")
OUT_DIR = os.path.join(BASE_DIR, "data", "processed")
TMP_GEOJSONSEQ = "/tmp/suwon_export.geojsonseq"

ORIGIN_LON = 126.9693254
ORIGIN_LAT = 37.2592057


class DemSampler:
    def __init__(self, dem_npz_path: str):
        d = np.load(dem_npz_path)
        self.elev = d["elev"]
        self.z = int(d["z"])
        self.x0 = int(d["x0"])
        self.y0 = int(d["y0"])
        self.origin_elev = float(d["origin_elev"])
        self.h, self.w = self.elev.shape
        self.n = 2.0 ** self.z

    def sample_rel_z(self, lon: float, lat: float, x_m: float = None, y_m: float = None) -> float:
        # Smooth campus pad blending around Hanbom High School (-75..+78, -60..+65) so campus sits level at Z=0
        lat_rad = math.radians(lat)
        px = ((lon + 180.0) / 360.0 * self.n - self.x0) * 256.0
        py = ((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * self.n - self.y0) * 256.0
        ix = min(max(int(px), 0), self.w - 2)
        iy = min(max(int(py), 0), self.h - 2)
        fx = min(max(px - ix, 0.0), 1.0)
        fy = min(max(py - iy, 0.0), 1.0)
        v00 = self.elev[iy, ix]
        v10 = self.elev[iy, ix + 1]
        v01 = self.elev[iy + 1, ix]
        v11 = self.elev[iy + 1, ix + 1]
        asl = (v00 * (1 - fx) + v10 * fx) * (1 - fy) + (v01 * (1 - fx) + v11 * fx) * fy
        rel = float(asl - self.origin_elev)
        if x_m is not None and y_m is not None:
            r = math.hypot(x_m / 95.0, y_m / 80.0)
            if r < 1.0:
                return 0.0
            elif r < 1.8:
                t = (r - 1.0) / 0.8
                smooth_t = t * t * (3.0 - 2.0 * t)
                return rel * smooth_t
        return rel


def parse_float(val, default=None):
    if val is None:
        return default
    try:
        s = str(val).lower().replace("m", "").strip().split(";")[0]
        return float(s)
    except Exception:
        return default


def estimate_building_height_and_cat(tags: dict, area_m2: float):
    btype = tags.get("building", "yes")
    name = tags.get("name", "") or ""
    amenity = tags.get("amenity", "")
    office = tags.get("office", "")
    shop = tags.get("shop", "")

    h = parse_float(tags.get("height"))
    levels = parse_float(tags.get("building:levels"))

    # Determine architectural category for realistic Korean urban procedural texturing/geometry
    if btype in ("apartments", "dormitory") or "아파트" in name or "주공" in name or "푸르지오" in name or "자이" in name or "래미안" in name or "아이파크" in name or "힐스테이트" in name or "더샵" in name or "롯데캐슬" in name or "e편한세상" in name or "호반" in name:
        cat = "apartments"
        if levels is None:
            levels = 18 if area_m2 > 350 else 12
    elif btype in ("commercial", "retail", "hotel", "office") or office or shop or "백화점" in name or "프라자" in name or "타워" in name or "몰" in name:
        cat = "commercial"
        if levels is None:
            levels = 8 if area_m2 > 600 else 5
    elif btype in ("industrial", "warehouse", "manufacture", "hangar") or "공장" in name or "삼성전자" in name:
        cat = "industrial"
        if levels is None:
            levels = 6 if "삼성" in name else 2
    elif btype in ("school", "university", "college", "kindergarten") or amenity in ("school", "university", "college"):
        cat = "school"
        if levels is None:
            levels = 4
    elif btype in ("public", "civic", "government", "hospital", "train_station") or amenity in ("townhall", "police", "post_office", "hospital", "fire_station"):
        cat = "public"
        if levels is None:
            levels = 5
    elif btype in ("house", "detached", "residential", "terrace"):
        cat = "residential"
        if levels is None:
            levels = 3 if area_m2 > 110 else 2
    elif btype in ("roof", "shed", "garages", "greenhouse", "hut", "service"):
        cat = "utility"
        if levels is None:
            levels = 1
    else:
        # Generic building='yes' heuristics tailored to Korean urban morphology
        if area_m2 > 1800:
            cat = "commercial"
            if levels is None:
                levels = 7
        elif 380 <= area_m2 <= 1400:
            cat = "apartments" if area_m2 > 520 else "commercial"
            if levels is None:
                levels = 15 if cat == "apartments" else 5
        elif 130 <= area_m2 < 380:
            cat = "residential"
            if levels is None:
                levels = 4
        else:
            cat = "residential"
            if levels is None:
                levels = 2

    floor_h = 3.6 if cat in ("commercial", "public", "school") else (4.8 if cat == "industrial" else 2.95)
    if h is None:
        h = max(3.2, float(levels) * floor_h)
    return round(float(h), 2), int(max(1, round(levels))), cat


ROAD_SPECS = {
    "motorway": (24.0, 6),
    "motorway_link": (10.0, 2),
    "trunk": (20.0, 6),
    "trunk_link": (9.5, 2),
    "primary": (16.0, 4),
    "primary_link": (8.5, 2),
    "secondary": (13.0, 4),
    "secondary_link": (7.5, 2),
    "tertiary": (10.0, 2),
    "tertiary_link": (7.0, 2),
    "residential": (6.5, 2),
    "living_street": (5.5, 1),
    "unclassified": (6.5, 2),
    "service": (5.0, 1),
}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    print(f"[GIS] Exporting {PBF_PATH} via osmium export...")
    subprocess.run(
        ["osmium", "export", "-u", "type_id", "-O", "--no-progress", PBF_PATH, "-o", TMP_GEOJSONSEQ, "-f", "geojsonseq"],
        check=True,
    )

    proj = Transformer.from_crs(
        "EPSG:4326",
        f"+proj=tmerc +lat_0={ORIGIN_LAT} +lon_0={ORIGIN_LON} +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs",
        always_xy=True,
    )
    dem = DemSampler(DEM_PATH)

    def to_xy(lon, lat):
        x, y = proj.transform(lon, lat)
        return round(float(x), 2), round(float(y), 2)

    def transform_ring(ring_ll):
        pts = [to_xy(c[0], c[1]) for c in ring_ll]
        return pts

    # Pass 1: Extract Suwon-si boundary (수원시) and 4 Gu boundaries (권선구, 팔달구, 장안구, 영통구)
    suwon_geom_ll = None
    gu_geoms_ll = {}
    target_gus = {"권선구", "팔달구", "장안구", "영통구"}

    with open(TMP_GEOJSONSEQ, "r", encoding="utf-8") as f:
        for line in f:
            line = line.lstrip("\x1e").strip()
            if not line:
                continue
            feat = json.loads(line)
            props = feat.get("properties") or {}
            if props.get("boundary") == "administrative":
                name = props.get("name", "")
                gtype = feat.get("geometry", {}).get("type", "")
                if gtype in ("Polygon", "MultiPolygon"):
                    if name == "수원시":
                        g = shape(feat["geometry"])
                        if suwon_geom_ll is None or g.area > suwon_geom_ll.area:
                            suwon_geom_ll = g
                    elif name in target_gus or any(name.endswith(" " + gu) for gu in target_gus):
                        short_gu = next(gu for gu in target_gus if name == gu or name.endswith(gu))
                        g = shape(feat["geometry"])
                        if short_gu not in gu_geoms_ll or g.area > gu_geoms_ll[short_gu].area:
                            gu_geoms_ll[short_gu] = g

    print(f"[GIS] Found Suwon boundary: {suwon_geom_ll is not None}, Gu boundaries: {list(gu_geoms_ll.keys())}")
    # Slightly buffer Suwon boundary (~250m = ~0.0025 deg) so boundary roads/hills/rivers don't cut abruptly
    if suwon_geom_ll is not None:
        suwon_clip_ll = suwon_geom_ll.buffer(0.0025)
    else:
        suwon_clip_ll = Polygon([(126.925, 37.223), (127.090, 37.223), (127.090, 37.352), (126.925, 37.352)])
    suwon_prep = prep(suwon_clip_ll)
    gu_preps = {k: prep(v) for k, v in gu_geoms_ll.items()}

    def geom_to_local_polys(geom_ll):
        polys = [geom_ll] if isinstance(geom_ll, Polygon) else list(geom_ll.geoms)
        out = []
        for p in polys:
            ext = [to_xy(lon, lat) for lon, lat in p.exterior.coords]
            if len(ext) >= 4:
                out.append(ext)
        return out

    boundary_data = {
        "origin": {"lon": ORIGIN_LON, "lat": ORIGIN_LAT, "elev_asl": dem.origin_elev, "name": "한봄고등학교"},
        "suwon": geom_to_local_polys(suwon_geom_ll) if suwon_geom_ll else [],
        "districts": {gu: geom_to_local_polys(g) for gu, g in gu_geoms_ll.items()},
    }
    with open(os.path.join(OUT_DIR, "suwon_boundary.json"), "w", encoding="utf-8") as f:
        json.dump(boundary_data, f, ensure_ascii=False)

    # Pass 2: Extract buildings, roads, railways, water, green/parks, fortress walls, landmarks
    buildings = []
    roads = []
    railways = []
    stations = []
    waters = []
    waterways = []
    parks = []
    fortress_walls = []
    landmarks = []

    # Exclude the 2 OSM building shells INSIDE Hanbom High School parcel because we model Hanbom 100% full-BIM!
    hanbom_parcel_m = Polygon([(53.35, 60.79), (72.41, -33.39), (-57.50, -55.78), (-68.27, 28.38)])

    with open(TMP_GEOJSONSEQ, "r", encoding="utf-8") as f:
        for line in f:
            line = line.lstrip("\x1e").strip()
            if not line:
                continue
            feat = json.loads(line)
            props = feat.get("properties") or {}
            geom_dict = feat.get("geometry")
            if not geom_dict:
                continue
            gtype = geom_dict.get("type")
            fid = feat.get("id", "")

            # Quick bbox check before shapely
            coords = geom_dict.get("coordinates")
            if not coords:
                continue

            if gtype == "Point":
                lon, lat = coords[0], coords[1]
                pt = Point(lon, lat)
                if not suwon_prep.contains(pt):
                    continue
                name = props.get("name", "")
                railway = props.get("railway", "")
                historic = props.get("historic", "")
                tourism = props.get("tourism", "")
                natural = props.get("natural", "")
                amenity = props.get("amenity", "")
                if railway in ("station", "subway_entrance") and name:
                    if railway == "station":
                        x, y = to_xy(lon, lat)
                        z = round(dem.sample_rel_z(lon, lat, x, y), 2)
                        stations.append({"id": fid, "name": name, "x": x, "y": y, "z": z})
                if name and (historic or tourism in ("attraction", "viewpoint", "museum") or natural == "peak" or amenity in ("townhall", "university")):
                    x, y = to_xy(lon, lat)
                    z = round(dem.sample_rel_z(lon, lat, x, y), 2)
                    landmarks.append({
                        "id": fid,
                        "name": name,
                        "kind": historic or tourism or natural or amenity,
                        "x": x,
                        "y": y,
                        "z": z,
                        "ele": parse_float(props.get("ele")),
                    })

            elif gtype in ("LineString", "MultiLineString"):
                g_ll = shape(geom_dict)
                if not suwon_prep.intersects(g_ll):
                    continue
                lines_ll = [g_ll] if isinstance(g_ll, LineString) else list(g_ll.geoms)

                hw = props.get("highway")
                rw = props.get("railway")
                ww = props.get("waterway")
                hist = props.get("historic")
                barrier = props.get("barrier")
                name = props.get("name", "")

                if hist == "citywalls" or barrier == "city_wall" or "화성" in name and barrier:
                    for ln in lines_ll:
                        pts_3d = []
                        for lon, lat in ln.coords:
                            x, y = to_xy(lon, lat)
                            z = round(dem.sample_rel_z(lon, lat, x, y), 2)
                            pts_3d.append([x, y, z])
                        if len(pts_3d) >= 2:
                            fortress_walls.append({"id": fid, "name": name or "수원화성 성벽", "pts": pts_3d})
                    continue

                if hw in ROAD_SPECS:
                    default_w, default_lanes = ROAD_SPECS[hw]
                    lanes = int(parse_float(props.get("lanes"), default_lanes))
                    width = parse_float(props.get("width"), max(default_w, lanes * 3.25))
                    bridge = props.get("bridge") not in (None, "no")
                    tunnel = props.get("tunnel") not in (None, "no")
                    layer = int(parse_float(props.get("layer"), 1 if bridge else (-1 if tunnel else 0)))
                    if tunnel and layer < 0:
                        continue  # keep surface clean; underground tunnels stay below terrain
                    for ln in lines_ll:
                        # Simplify slightly in meter space to keep meshes ultra-clean
                        pts_xy = [to_xy(lon, lat) for lon, lat in ln.coords]
                        if len(pts_xy) < 2:
                            continue
                        ls_m = LineString(pts_xy).simplify(1.2, preserve_topology=False)
                        if ls_m.is_empty or len(ls_m.coords) < 2:
                            continue
                        pts_3d = []
                        for x, y in ls_m.coords:
                            lon_i, lat_i = proj.transform(x, y, direction="INVERSE")
                            z = dem.sample_rel_z(lon_i, lat_i, x, y)
                            if bridge and layer > 0:
                                z += 5.5 * layer
                            pts_3d.append([round(x, 2), round(y, 2), round(z, 2)])
                        roads.append({
                            "id": fid,
                            "cls": hw,
                            "name": name,
                            "w": round(float(width), 1),
                            "lanes": lanes,
                            "bridge": bridge,
                            "layer": layer,
                            "pts": pts_3d,
                        })

                elif rw in ("rail", "subway", "light_rail"):
                    tunnel = props.get("tunnel") not in (None, "no")
                    bridge = props.get("bridge") not in (None, "no")
                    if tunnel:
                        continue
                    for ln in lines_ll:
                        pts_xy = [to_xy(lon, lat) for lon, lat in ln.coords]
                        ls_m = LineString(pts_xy).simplify(2.0, preserve_topology=False)
                        if ls_m.is_empty or len(ls_m.coords) < 2:
                            continue
                        pts_3d = []
                        for x, y in ls_m.coords:
                            lon_i, lat_i = proj.transform(x, y, direction="INVERSE")
                            z = dem.sample_rel_z(lon_i, lat_i, x, y) + (6.0 if bridge else 0.25)
                            pts_3d.append([round(x, 2), round(y, 2), round(z, 2)])
                        railways.append({"id": fid, "cls": rw, "name": name, "bridge": bridge, "pts": pts_3d})

                elif ww in ("river", "stream", "canal"):
                    w = parse_float(props.get("width"), 16.0 if ww == "river" else 5.5)
                    for ln in lines_ll:
                        pts_xy = [to_xy(lon, lat) for lon, lat in ln.coords]
                        ls_m = LineString(pts_xy).simplify(2.5, preserve_topology=False)
                        if ls_m.is_empty or len(ls_m.coords) < 2:
                            continue
                        pts_3d = []
                        for x, y in ls_m.coords:
                            lon_i, lat_i = proj.transform(x, y, direction="INVERSE")
                            z = dem.sample_rel_z(lon_i, lat_i, x, y) - 0.35
                            pts_3d.append([round(x, 2), round(y, 2), round(z, 2)])
                        waterways.append({"id": fid, "cls": ww, "name": name, "w": round(float(w), 1), "pts": pts_3d})

            elif gtype in ("Polygon", "MultiPolygon"):
                g_ll = shape(geom_dict)
                c_ll = g_ll.centroid
                if not suwon_prep.contains(c_ll):
                    continue

                btag = props.get("building")
                natural = props.get("natural")
                water_tag = props.get("water")
                landuse = props.get("landuse")
                leisure = props.get("leisure")
                historic = props.get("historic")
                aeroway = props.get("aeroway")
                name = props.get("name", "")

                polys_ll = [g_ll] if isinstance(g_ll, Polygon) else list(g_ll.geoms)

                if historic == "citywalls" or ("화성" in name and historic):
                    for p in polys_ll:
                        ring = transform_ring(p.exterior.coords)
                        cx, cy = Polygon(ring).centroid.coords[0]
                        z = round(dem.sample_rel_z(c_ll.x, c_ll.y, cx, cy), 2)
                        fortress_walls.append({"id": fid, "name": name or "수원화성", "poly": ring, "z": z})

                if btag and btag != "no":
                    # Determine district
                    gu_name = "권선구"
                    for gu, gp in gu_preps.items():
                        if gp.contains(c_ll):
                            gu_name = gu
                            break
                    for p in polys_ll:
                        ring = transform_ring(p.exterior.coords)
                        if len(ring) < 4:
                            continue
                        poly_m = Polygon(ring).simplify(0.35, preserve_topology=True)
                        if poly_m.is_empty or not isinstance(poly_m, Polygon):
                            continue
                        area = poly_m.area
                        if area < 12.0:
                            continue
                        # Skip OSM shells inside Hanbom High School parcel (replaced by 100% full-interior BIM model)
                        if hanbom_parcel_m.contains(poly_m.centroid):
                            continue
                        cx, cy = poly_m.centroid.x, poly_m.centroid.y
                        lon_c, lat_c = proj.transform(cx, cy, direction="INVERSE")
                        base_z = round(dem.sample_rel_z(lon_c, lat_c, cx, cy), 2)
                        h, levels, cat = estimate_building_height_and_cat(props, area)
                        ext_coords = [[round(x, 2), round(y, 2)] for x, y in poly_m.exterior.coords]
                        buildings.append({
                            "id": fid,
                            "name": name,
                            "cat": cat,
                            "gu": gu_name,
                            "h": h,
                            "lv": levels,
                            "z": base_z,
                            "cx": round(cx, 1),
                            "cy": round(cy, 1),
                            "area": round(area, 1),
                            "fp": ext_coords,
                        })

                elif natural == "water" or water_tag or landuse in ("reservoir", "basin"):
                    for p in polys_ll:
                        poly_m = Polygon(transform_ring(p.exterior.coords)).simplify(2.0, preserve_topology=True)
                        if poly_m.is_empty or not isinstance(poly_m, Polygon) or poly_m.area < 80.0:
                            continue
                        cx, cy = poly_m.centroid.x, poly_m.centroid.y
                        lon_c, lat_c = proj.transform(cx, cy, direction="INVERSE")
                        z = round(dem.sample_rel_z(lon_c, lat_c, cx, cy) - 0.2, 2)
                        waters.append({
                            "id": fid,
                            "name": name,
                            "z": z,
                            "area": round(poly_m.area, 1),
                            "fp": [[round(x, 2), round(y, 2)] for x, y in poly_m.exterior.coords],
                        })

                elif leisure in ("park", "pitch", "stadium", "golf_course") or landuse in ("forest", "grass", "recreation_ground", "meadow") or natural == "wood" or aeroway in ("runway", "apron", "aerodrome"):
                    kind = aeroway or leisure or landuse or natural
                    min_area = 200.0 if kind in ("pitch", "stadium", "runway") else 2500.0
                    for p in polys_ll:
                        poly_m = Polygon(transform_ring(p.exterior.coords)).simplify(3.0, preserve_topology=True)
                        if poly_m.is_empty or not isinstance(poly_m, Polygon) or poly_m.area < min_area:
                            continue
                        if hanbom_parcel_m.contains(poly_m.centroid):
                            continue
                        cx, cy = poly_m.centroid.x, poly_m.centroid.y
                        lon_c, lat_c = proj.transform(cx, cy, direction="INVERSE")
                        z = round(dem.sample_rel_z(lon_c, lat_c, cx, cy), 2)
                        parks.append({
                            "id": fid,
                            "name": name,
                            "kind": kind,
                            "z": z,
                            "cx": round(cx, 1),
                            "cy": round(cy, 1),
                            "area": round(poly_m.area, 1),
                            "fp": [[round(x, 2), round(y, 2)] for x, y in poly_m.exterior.coords],
                        })

                if name and (historic in ("monument", "castle", "palace", "city_gate", "archaeological_site") or leisure == "stadium"):
                    cx, cy = to_xy(c_ll.x, c_ll.y)
                    z = round(dem.sample_rel_z(c_ll.x, c_ll.y, cx, cy), 2)
                    landmarks.append({"id": fid, "name": name, "kind": historic or leisure, "x": cx, "y": cy, "z": z})

    # Clean up temp geojsonseq
    if os.path.exists(TMP_GEOJSONSEQ):
        os.remove(TMP_GEOJSONSEQ)

    # Save structured datasets
    with open(os.path.join(OUT_DIR, "suwon_buildings.json"), "w", encoding="utf-8") as f:
        json.dump(buildings, f, ensure_ascii=False)
    with open(os.path.join(OUT_DIR, "suwon_roads.json"), "w", encoding="utf-8") as f:
        json.dump(roads, f, ensure_ascii=False)
    with open(os.path.join(OUT_DIR, "suwon_railways.json"), "w", encoding="utf-8") as f:
        json.dump({"railways": railways, "stations": stations}, f, ensure_ascii=False)
    with open(os.path.join(OUT_DIR, "suwon_water_green.json"), "w", encoding="utf-8") as f:
        json.dump({"waters": waters, "waterways": waterways, "parks": parks, "fortress_walls": fortress_walls}, f, ensure_ascii=False)
    with open(os.path.join(OUT_DIR, "suwon_landmarks.json"), "w", encoding="utf-8") as f:
        json.dump(landmarks, f, ensure_ascii=False, indent=2)

    # Save exact Hanbom Campus GIS reference file
    hanbom_campus_gis = {
        "origin_lon": ORIGIN_LON,
        "origin_lat": ORIGIN_LAT,
        "origin_elev_asl": dem.origin_elev,
        "address": "경기도 수원시 권선구 호매실로 46-93 (탑동 614)",
        "parcel_vertices_m": [[53.35, 60.79], [72.41, -33.39], [-57.50, -55.78], [-68.27, 28.38]],
        "main_and_changjo_footprint_m": [
            [-40.52, 15.82], [-32.55, 17.23], [-31.89, 13.47], [41.08, 26.28],
            [40.30, 30.71], [50.43, 32.48], [46.94, 52.20], [27.11, 48.73],
            [29.62, 34.52], [16.30, 32.18], [15.33, 37.64], [-6.21, 33.86],
            [-5.19, 28.08], [-21.43, 25.22], [-22.30, 30.12], [-42.42, 26.58],
        ],
        "gymnasium_footprint_m": [[-61.57, -3.76], [-43.34, -1.11], [-37.48, -41.09], [-55.71, -43.74]],
        "sports_pitch_footprint_m": [[-35.76, -4.69], [36.38, 5.40], [42.25, -24.33], [-25.63, -34.58], [-32.56, -25.56]],
        "campus_azimuth_deg": 9.96,
    }
    with open(os.path.join(OUT_DIR, "hanbom_campus_gis.json"), "w", encoding="utf-8") as f:
        json.dump(hanbom_campus_gis, f, ensure_ascii=False, indent=2)

    by_gu = {}
    by_cat = {}
    for b in buildings:
        by_gu[b["gu"]] = by_gu.get(b["gu"], 0) + 1
        by_cat[b["cat"]] = by_cat.get(b["cat"], 0) + 1

    print(f"[GIS SUMMARY]")
    print(f"  Buildings     : {len(buildings):,} (by Gu: {by_gu}, by Cat: {by_cat})")
    print(f"  Road segments : {len(roads):,}")
    print(f"  Railways      : {len(railways):,} lines, {len(stations):,} stations")
    print(f"  Water bodies  : {len(waters):,} polygons, {len(waterways):,} river/stream segments")
    print(f"  Parks/Green   : {len(parks):,}")
    print(f"  Fortress walls: {len(fortress_walls):,}")
    print(f"  Landmarks/POIs: {len(landmarks):,}")


if __name__ == "__main__":
    main()
