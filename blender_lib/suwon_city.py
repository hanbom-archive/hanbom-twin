"""
Full Suwon-si (수원특례시 전체 4개 구: 권선구·팔달구·장안구·영통구) 3D City Generator for Blender 4.0.

Builds from real harvested OSM + Zoom-14 Terrarium DEM data centered on Hanbom High School (0,0,0):
  - Real 3D DEM Terrain Mesh (16km x 15km covering 광교산 582m, 칠보산, 팔달산, 청명산, 황구지천 basin)
  - All 38,036 real OSM buildings grouped by all 4 Gu districts with rooftop penthouses & hillside skirts
  - All 10,579 real road segments (motorway..residential) with asphalt ribbons, yellow centerlines & bridges
  - All 178 railway/subway lines & 16 stations
  - All 80 lakes/reservoirs (광교호수, 서호, 일월저수지, 만석거) + 89 river/stream segments (황구지천, 수원천)
  - All 904 parks/forests/stadiums/runways + GTA traffic cars & Suwon city buses on major arterials!
"""
import json
import math
import os
import numpy as np
import bpy
from pyproj import Transformer
from .mesh_utils import MeshBuilder, ensure_collection
from .suwon_landmarks import build_suwon_landmarks

ORIGIN_LON = 126.9693254
ORIGIN_LAT = 37.2592057


class LocalDemSampler:
    """Fast vectorized & scalar bilinear DEM sampler in local Suwon meter coordinates (X=East, Y=North)."""

    def __init__(self, dem_npz_path: str):
        d = np.load(dem_npz_path)
        self.elev = d["elev"].astype(np.float32)
        self.z = int(d["z"])
        self.x0 = int(d["x0"])
        self.y0 = int(d["y0"])
        self.origin_elev = float(d["origin_elev"])
        self.h, self.w = self.elev.shape
        self.n = 2.0 ** self.z
        self.inv_proj = Transformer.from_crs(
            f"+proj=tmerc +lat_0={ORIGIN_LAT} +lon_0={ORIGIN_LON} +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs",
            "EPSG:4326",
            always_xy=True,
        )

    def sample_xy(self, x: float, y: float) -> float:
        r_hb = math.hypot(x / 95.0, y / 80.0)
        if r_hb < 1.0:
            return 0.0
        lon, lat = self.inv_proj.transform(x, y)
        lat_rad = math.radians(lat)
        px = ((lon + 180.0) / 360.0 * self.n - self.x0) * 256.0
        py = ((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * self.n - self.y0) * 256.0
        ix = min(max(int(px), 0), self.w - 2)
        iy = min(max(int(py), 0), self.h - 2)
        fx = min(max(px - ix, 0.0), 1.0)
        fy = min(max(py - iy, 0.0), 1.0)
        asl = (
            (self.elev[iy, ix] * (1.0 - fx) + self.elev[iy, ix + 1] * fx) * (1.0 - fy)
            + (self.elev[iy + 1, ix] * (1.0 - fx) + self.elev[iy + 1, ix + 1] * fx) * fy
        )
        rel = float(asl - self.origin_elev)
        if r_hb < 1.8:
            t = (r_hb - 1.0) / 0.8
            rel *= t * t * (3.0 - 2.0 * t)
        return rel

    def sample_grid(self, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
        xx, yy = np.meshgrid(xs, ys)
        lon, lat = self.inv_proj.transform(xx, yy)
        lat_rad = np.radians(lat)
        px = ((lon + 180.0) / 360.0 * self.n - self.x0) * 256.0
        py = ((1.0 - np.arcsinh(np.tan(lat_rad)) / math.pi) / 2.0 * self.n - self.y0) * 256.0
        ix = np.clip(px.astype(np.int32), 0, self.w - 2)
        iy = np.clip(py.astype(np.int32), 0, self.h - 2)
        fx = np.clip(px - ix, 0.0, 1.0)
        fy = np.clip(py - iy, 0.0, 1.0)
        asl = (
            (self.elev[iy, ix] * (1.0 - fx) + self.elev[iy, ix + 1] * fx) * (1.0 - fy)
            + (self.elev[iy + 1, ix] * (1.0 - fx) + self.elev[iy + 1, ix + 1] * fx) * fy
        )
        rel = asl - self.origin_elev
        r_hb = np.hypot(xx / 95.0, yy / 80.0)
        t = np.clip((r_hb - 1.0) / 0.8, 0.0, 1.0)
        smooth_t = t * t * (3.0 - 2.0 * t)
        rel = np.where(r_hb < 1.0, 0.0, np.where(r_hb < 1.8, rel * smooth_t, rel))
        return rel.astype(np.float32)


def _build_terrain_mesh(dem: LocalDemSampler, pal: dict, col_terrain):
    """Build 16km x 15.2km real Suwon 3D DEM Terrain with recessed Hanbom campus pocket (no terrain clipping!)."""
    nx, ny = 220, 210
    xs = np.linspace(-4600.0, 11200.0, nx)
    ys = np.linspace(-4400.0, 10600.0, ny)
    zz = dem.sample_grid(xs, ys)

    # Gently drop terrain 0.55m strictly beneath Hanbom High School parcel so campus pavement sits cleanly on top
    xx, yy = np.meshgrid(xs, ys)
    in_campus = (np.abs(xx) < 92.0) & (np.abs(yy) < 78.0)
    zz = np.where(in_campus, -0.65, zz - 0.12)

    verts = []
    for j in range(ny):
        y_val = float(ys[j])
        for i in range(nx):
            verts.append((float(xs[i]), y_val, float(zz[j, i])))

    faces = []
    face_mats = []
    mats = [pal["concrete_dark"], pal["grass_park"], pal["forest_mountain"]]

    for j in range(ny - 1):
        row0 = j * nx
        row1 = (j + 1) * nx
        for i in range(nx - 1):
            v00 = row0 + i
            v10 = row0 + i + 1
            v11 = row1 + i + 1
            v01 = row1 + i
            faces.append((v00, v10, v11, v01))
            avg_z = 0.25 * (zz[j, i] + zz[j, i + 1] + zz[j + 1, i + 1] + zz[j + 1, i])
            if avg_z > 68.0:
                face_mats.append(2)  # Mountain forests (광교산, 칠보산, 팔달산, 청명산)
            elif avg_z > 20.0:
                face_mats.append(1)  # Rolling hills & greenbelts
            else:
                face_mats.append(0)  # Urban Suwon basin ground

    mesh = bpy.data.meshes.new("SW_Terrain_DEM_FullSuwon")
    mesh.from_pydata(verts, [], faces)
    for m in mats:
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index", face_mats)
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    mesh.update()

    obj = bpy.data.objects.new("SW_Terrain_DEM_FullSuwon", mesh)
    col_terrain.objects.link(obj)
    return obj


def _build_extruded_buildings_batch(name: str, bldgs: list, pal: dict, col):
    """
    Ultra-fast pure-Python batched extrusion of thousands of real OSM buildings into a single
    multi-material Blender mesh (triangulated flat roofs via ear-clipping / fan + wall quads + penthouses).
    """
    verts = []
    faces = []
    face_mats = []

    mat_list = [
        pal["apt_facade"],       # 0 apartments wall
        pal["comm_glass_tower"], # 1 commercial wall
        pal["res_lowrise"],      # 2 residential wall
        pal["brick_cream"],      # 3 school/public wall
        pal["ind_warehouse"],    # 4 industrial wall
        pal["concrete_dark"],    # 5 urban rooftop
        pal["roof_green"],       # 6 Korean green waterproof roof
        pal["apt_accent"],       # 7 rooftop mechanical penthouse / accent
    ]
    cat_to_wall = {
        "apartments": 0,
        "commercial": 1,
        "residential": 2,
        "school": 3,
        "public": 3,
        "industrial": 4,
        "utility": 4,
    }

    count = 0
    for b in bldgs:
        fp = b["fp"]
        # Strip closing vertex
        ring = fp[:-1] if (len(fp) >= 2 and fp[0] == fp[-1]) else fp
        n = len(ring)
        if n < 3 or n > 48:
            continue

        # Ensure CCW winding
        area2 = 0.0
        for i in range(n):
            x0, y0 = ring[i]
            x1, y1 = ring[(i + 1) % n]
            area2 += x0 * y1 - x1 * y0
        if abs(area2) < 12.0:
            continue
        if area2 < 0.0:
            ring = list(reversed(ring))

        z0 = float(b["z"]) - 3.5  # Hillside skirt so no building ever floats on slopes!
        z1 = float(b["z"]) + float(b["h"])
        cat = b["cat"]
        w_mi = cat_to_wall.get(cat, 2)
        r_mi = 6 if cat in ("school", "residential") and (count % 3 == 0) else 5

        base = len(verts)
        for x, y in ring:
            verts.append((x, y, z0))
        for x, y in ring:
            verts.append((x, y, z1))

        # Side wall quads
        for i in range(n):
            j = (i + 1) % n
            faces.append((base + i, base + j, base + n + j, base + n + i))
            face_mats.append(w_mi)

        # Roof polygon (clean convex/simple n-gon — triangulate only if > 4 verts at mesh build if needed)
        faces.append(tuple(base + n + i for i in range(n)))
        face_mats.append(r_mi)

        # Add rooftop elevator/mechanical penthouse box on tall apartment & commercial towers (h >= 24m)
        if b["h"] >= 24.0:
            cx, cy = float(b["cx"]), float(b["cy"])
            pw = min(5.5, max(2.2, math.sqrt(b["area"]) * 0.16))
            ph = 3.2 if cat == "apartments" else 4.2
            pb = len(verts)
            verts.extend([
                (cx - pw, cy - pw, z1), (cx + pw, cy - pw, z1), (cx + pw, cy + pw, z1), (cx - pw, cy + pw, z1),
                (cx - pw, cy - pw, z1 + ph), (cx + pw, cy - pw, z1 + ph), (cx + pw, cy + pw, z1 + ph), (cx - pw, cy + pw, z1 + ph),
            ])
            faces.extend([
                (pb + 4, pb + 5, pb + 6, pb + 7),
                (pb + 0, pb + 1, pb + 5, pb + 4),
                (pb + 1, pb + 2, pb + 6, pb + 5),
                (pb + 2, pb + 3, pb + 7, pb + 6),
                (pb + 3, pb + 0, pb + 4, pb + 7),
            ])
            face_mats.extend([7, 7, 7, 7, 7])

        count += 1

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    for m in mat_list:
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index", face_mats)
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj, count


def _build_roads_and_rails(roads: list, railways: list, pal: dict, col_infra):
    """Build ALL 10,579 real Suwon roads (asphalt ribbons + yellow centerlines + bridge decks) & 178 rail lines."""
    verts = []
    faces = []
    face_mats = []
    mats = [pal["asphalt"], pal["line_yellow"], pal["concrete_light"], pal["metal_frame_dark"]]

    major_classes = {"motorway", "trunk", "primary", "secondary", "tertiary"}

    for rd in roads:
        pts = rd["pts"]
        if len(pts) < 2:
            continue
        hw = 0.5 * float(rd["w"])
        cls = rd["cls"]
        is_major = cls in major_classes
        is_bridge = bool(rd.get("bridge", False))
        z_lift = 0.24 if is_major else 0.14

        for i in range(len(pts) - 1):
            x0, y0, z0 = pts[i]
            x1, y1, z1 = pts[i + 1]
            # Keep Hanbom High School parcel interior clean (campus has its own detailed internal driveways)
            if abs(0.5 * (x0 + x1)) < 68.0 and abs(0.5 * (y0 + y1)) < 58.0:
                continue
            dx, dy = x1 - x0, y1 - y0
            L = math.hypot(dx, dy)
            if L < 0.4:
                continue
            nx, ny = -dy / L * hw, dx / L * hw
            za, zb = z0 + z_lift, z1 + z_lift

            b = len(verts)
            verts.extend([
                (x0 - nx, y0 - ny, za),
                (x0 + nx, y0 + ny, za),
                (x1 + nx, y1 + ny, zb),
                (x1 - nx, y1 - ny, zb),
            ])
            faces.append((b, b + 1, b + 2, b + 3))
            face_mats.append(0)

            # Yellow center divider stripe on major Suwon boulevards
            if is_major and L > 3.0:
                cx_n, cy_n = -dy / L * 0.22, dx / L * 0.22
                cb = len(verts)
                verts.extend([
                    (x0 - cx_n, y0 - cy_n, za + 0.04),
                    (x0 + cx_n, y0 + cy_n, za + 0.04),
                    (x1 + cx_n, y1 + cy_n, zb + 0.04),
                    (x1 - cx_n, y1 - cy_n, zb + 0.04),
                ])
                faces.append((cb, cb + 1, cb + 2, cb + 3))
                face_mats.append(1)

            # Elevated Bridge side parapets (e.g., 황구지교 right next to Hanbom High School!)
            if is_bridge:
                for side in (-1.0, 1.0):
                    sb = len(verts)
                    sx0, sy0 = x0 + side * nx, y0 + side * ny
                    sx1, sy1 = x1 + side * nx, y1 + side * ny
                    verts.extend([
                        (sx0, sy0, za - 1.4), (sx1, sy1, zb - 1.4),
                        (sx1, sy1, zb + 0.9), (sx0, sy0, za + 0.9),
                    ])
                    faces.append((sb, sb + 1, sb + 2, sb + 3))
                    face_mats.append(2)

    # Railways (Gyeongbu Line, Suin-Bundang Line, Shinbundang Line)
    for rl in railways:
        pts = rl["pts"]
        if len(pts) < 2:
            continue
        for i in range(len(pts) - 1):
            x0, y0, z0 = pts[i]
            x1, y1, z1 = pts[i + 1]
            dx, dy = x1 - x0, y1 - y0
            L = math.hypot(dx, dy)
            if L < 0.5:
                continue
            nx, ny = -dy / L * 2.4, dx / L * 2.4
            rb = len(verts)
            verts.extend([
                (x0 - nx, y0 - ny, z0 + 0.35), (x0 + nx, y0 + ny, z0 + 0.35),
                (x1 + nx, y1 + ny, z1 + 0.35), (x1 - nx, y1 - ny, z1 + 0.35),
            ])
            faces.append((rb, rb + 1, rb + 2, rb + 3))
            face_mats.append(3)

    mesh = bpy.data.meshes.new("SW_Roads_Bridges_Railways")
    mesh.from_pydata(verts, [], faces)
    for m in mats:
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index", face_mats)
    mesh.update()

    obj = bpy.data.objects.new("SW_Roads_Bridges_Railways", mesh)
    col_infra.objects.link(obj)
    return obj


def _build_water_and_parks(wg: dict, pal: dict, col_nature):
    """Build Suwon lakes/reservoirs (광교호수, 서호, 일월, 만석거), rivers (황구지천, 수원천), and parks."""
    verts = []
    faces = []
    face_mats = []
    mats = [pal["water_river"], pal["grass_park"], pal["asphalt"]]

    # Water polygons (lakes & reservoirs)
    for w in wg["waters"]:
        ring = w["fp"][:-1] if (len(w["fp"]) >= 2 and w["fp"][0] == w["fp"][-1]) else w["fp"]
        if len(ring) < 3 or len(ring) > 120:
            continue
        z = float(w["z"]) + 0.30
        b = len(verts)
        for x, y in ring:
            verts.append((x, y, z))
        faces.append(tuple(range(b, b + len(ring))))
        face_mats.append(0)

    # Rivers & streams (황구지천, 수원천, 원천리천, 서호천)
    for ww in wg["waterways"]:
        pts = ww["pts"]
        hw = max(2.5, 0.5 * float(ww["w"]))
        for i in range(len(pts) - 1):
            x0, y0, z0 = pts[i]
            x1, y1, z1 = pts[i + 1]
            dx, dy = x1 - x0, y1 - y0
            L = math.hypot(dx, dy)
            if L < 0.5:
                continue
            nx, ny = -dy / L * hw, dx / L * hw
            b = len(verts)
            verts.extend([
                (x0 - nx, y0 - ny, z0 + 0.45), (x0 + nx, y0 + ny, z0 + 0.45),
                (x1 + nx, y1 + ny, z1 + 0.45), (x1 - nx, y1 - ny, z1 + 0.45),
            ])
            faces.append((b, b + 1, b + 2, b + 3))
            face_mats.append(0)

    # Major Parks & Suwon Air Base Runways (수원공군비행장 활주로)
    for p in wg["parks"]:
        ring = p["fp"][:-1] if (len(p["fp"]) >= 2 and p["fp"][0] == p["fp"][-1]) else p["fp"]
        if len(ring) < 3 or len(ring) > 80:
            continue
        mi = 2 if p["kind"] in ("runway", "apron") else 1
        z = float(p["z"]) + 0.08
        b = len(verts)
        for x, y in ring:
            verts.append((x, y, z))
        faces.append(tuple(range(b, b + len(ring))))
        face_mats.append(mi)

    mesh = bpy.data.meshes.new("SW_Rivers_Lakes_Parks")
    mesh.from_pydata(verts, [], faces)
    for m in mats:
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index", face_mats)
    mesh.update()
    obj = bpy.data.objects.new("SW_Rivers_Lakes_Parks", mesh)
    col_nature.objects.link(obj)
    return obj


def _populate_gta_city_traffic(roads: list, props: dict, col_traffic):
    """Spawn 160 GTA-style vehicles (Suwon green/red buses, Korean police cruisers, sedans, sports cars) onto real Suwon arterials!"""
    veh_pool = [
        "car_sedan_white",
        "car_sedan_black",
        "car_sports_red",
        "bus_suwon_green",
        "car_sedan_white",
        "car_police",
        "bus_suwon_red",
        "car_sedan_black",
    ]
    spawned = 0
    # Prioritize roads near Hanbom High School & major Suwon boulevards
    candidates = [r for r in roads if r["cls"] in ("primary", "secondary", "tertiary", "trunk") and len(r["pts"]) >= 2]
    # Sort so dense lively traffic surrounds Hanbom High School + Gwonseon-gu + Hwaseong + Suwon Station
    candidates.sort(key=lambda r: math.hypot(r["pts"][0][0], r["pts"][0][1]))

    step = max(1, len(candidates) // 160)
    for idx in range(0, len(candidates), step):
        if spawned >= 160:
            break
        rd = candidates[idx]
        p0 = rd["pts"][0]
        p1 = rd["pts"][1]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        if L < 8.0:
            continue
        xm, ym, zm = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]), 0.5 * (p0[2] + p1[2]) + 0.25
        if abs(xm) < 82.0 and abs(ym) < 72.0:
            continue
        # Offset into right-hand Korean driving lane
        nx, ny = dy / L * 1.9, -dx / L * 1.9
        yaw = math.atan2(dy, dx) - 0.5 * math.pi  # car mesh faces +Y
        vkey = veh_pool[spawned % len(veh_pool)]
        obj = bpy.data.objects.new(f"GTA_Traffic_{spawned:03d}_{vkey}", props[vkey])
        obj.location = (xm + nx, ym + ny, zm)
        obj.rotation_euler = (0.0, 0.0, yaw)
        col_traffic.objects.link(obj)
        spawned += 1
    return spawned


def build_full_suwon_city(processed_dir: str, pal: dict, props: dict) -> dict:
    """Build complete 4-district Suwon-si 3D city into organized Blender Collections."""
    dem = LocalDemSampler(os.path.join(processed_dir, "suwon_dem.npz"))

    with open(os.path.join(processed_dir, "suwon_buildings.json"), "r", encoding="utf-8") as f:
        buildings = json.load(f)
    with open(os.path.join(processed_dir, "suwon_roads.json"), "r", encoding="utf-8") as f:
        roads = json.load(f)
    with open(os.path.join(processed_dir, "suwon_railways.json"), "r", encoding="utf-8") as f:
        rail_data = json.load(f)
    with open(os.path.join(processed_dir, "suwon_water_green.json"), "r", encoding="utf-8") as f:
        wg = json.load(f)

    col_suwon = ensure_collection("02_Suwon_Full_City_4Districts")
    col_terrain = ensure_collection("SW_01_Terrain_DEM", col_suwon)
    col_infra = ensure_collection("SW_02_Roads_Bridges_Railways", col_suwon)
    col_nature = ensure_collection("SW_03_Rivers_Lakes_Parks", col_suwon)
    col_bldgs = ensure_collection("SW_04_Buildings_By_District", col_suwon)
    col_traffic = ensure_collection("SW_05_GTA_City_Traffic", col_suwon)
    col_landmarks = ensure_collection("03_Suwon_Landmarks")

    _build_terrain_mesh(dem, pal, col_terrain)
    _build_roads_and_rails(roads, rail_data["railways"], pal, col_infra)
    _build_water_and_parks(wg, pal, col_nature)

    # Group all 38,036 real buildings by Suwon's 4 Gu Districts
    gu_order = [
        ("권선구", "SW_District_01_Gwonseon_Gu"),
        ("팔달구", "SW_District_02_Paldal_Gu"),
        ("장안구", "SW_District_03_Jangan_Gu"),
        ("영통구", "SW_District_04_Yeongtong_Gu"),
    ]
    district_counts = {}
    for gu_ko, col_name in gu_order:
        gu_col = ensure_collection(col_name, col_bldgs)
        gu_list = [b for b in buildings if b["gu"] == gu_ko]
        _, n_built = _build_extruded_buildings_batch(f"Buildings_{col_name}", gu_list, pal, gu_col)
        district_counts[gu_ko] = n_built

    n_traffic = _populate_gta_city_traffic(roads, props, col_traffic)
    build_suwon_landmarks(pal, wg["fortress_walls"], rail_data["stations"], dem.sample_xy, root_col=col_landmarks)

    return {
        "terrain_km": "15.8km x 15.0km (Zoom-14 Terrarium DEM)",
        "buildings_built_by_district": district_counts,
        "buildings_total": sum(district_counts.values()),
        "road_segments": len(roads),
        "railway_lines": len(rail_data["railways"]),
        "stations": len(rail_data["stations"]),
        "water_polygons": len(wg["waters"]),
        "waterways": len(wg["waterways"]),
        "parks_and_green": len(wg["parks"]),
        "gta_traffic_vehicles": n_traffic,
    }
