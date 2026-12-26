#!/usr/bin/env python3
"""
Master Unified Blender 4.0 Builder:
  100% Exterior & Interior Hanbom High School (한봄고등학교)
  + Complete 4-District Suwon-si (권선구·팔달구·장안구·영통구, 38,036 real buildings, 10,579 roads, real Zoom-14 DEM, custom landmarks, GTA traffic)

Run via:
    blender --background --python scripts/03_build_suwon_gta_master.py
Outputs:
    - output/blend/suwon_gta_hanbom_master.blend
    - output/suwon_master_build_report.json
"""
import json
import math
import os
import sys
import time

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import bpy
from mathutils import Vector
from blender_lib.materials import build_palette
from blender_lib.mesh_utils import ensure_collection, uvz_to_xyz
from blender_lib.props_hanbom import build_prop_library
from blender_lib.hanbom_buildings import build_hanbom_campus
from blender_lib.suwon_city import build_full_suwon_city


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Suwon_GTA_Hanbom_Master"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def add_world_cam(name: str, col, pos_xyz, target_xyz, lens_mm: float = 24.0):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.1
    cam_data.clip_end = 35000.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    p = Vector(pos_xyz)
    t = Vector(target_xyz)
    cam_obj.location = p
    cam_obj.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cam_obj)
    return cam_obj


def add_campus_cam(name: str, col, pos_uvz, target_uvz, lens_mm: float = 22.0):
    return add_world_cam(name, col, uvz_to_xyz(*pos_uvz), uvz_to_xyz(*target_uvz), lens_mm=lens_mm)


def setup_world_lights_cameras():
    scene = bpy.context.scene
    col_env = ensure_collection("00_Environment_Cameras")

    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0

    # Atmospheric Nishita Sky (no double sun disc) + Golden-Afternoon Sunlight
    world = bpy.data.worlds.new("Suwon_GTA_Sky")
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputWorld")
    bg = nodes.new("ShaderNodeBackground")
    sky = nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(36.0)
    sky.sun_rotation = math.radians(142.0)
    sky.altitude = 40.0
    sky.air_density = 1.2
    sky.dust_density = 0.9
    bg.inputs["Strength"].default_value = 0.15
    links.new(sky.outputs["Color"], bg.inputs["Color"])
    links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_data = bpy.data.lights.new(name="Suwon_GTA_Sun", type="SUN")
    sun_data.energy = 3.2
    sun_data.angle = math.radians(0.75)
    sun_data.color = (1.0, 0.95, 0.88)
    sun_obj = bpy.data.objects.new("Suwon_GTA_Sun", sun_data)
    sun_obj.rotation_euler = (math.radians(48.0), math.radians(14.0), math.radians(-38.0))
    col_env.objects.link(sun_obj)

    # Interior key lights for Hanbom High School rooms
    interior_lights = [
        ("Light_1F_Lobby", (0.0, 3.8, 3.0), 420.0, (1.0, 0.96, 0.90)),
        ("Light_1F_HairSalon_W", (26.0, 3.6, 3.0), 380.0, (1.0, 0.95, 0.90)),
        ("Light_1F_HairSalon_E", (33.0, 3.6, 3.0), 380.0, (1.0, 0.95, 0.90)),
        ("Light_1F_Teachers_W", (11.5, 3.6, 3.0), 360.0, (0.97, 0.98, 1.0)),
        ("Light_1F_Teachers_E", (18.5, 3.6, 3.0), 360.0, (0.97, 0.98, 1.0)),
        ("Light_2F_Class1_3", (-18.5, 3.6, 3.6 + 3.0), 360.0, (0.98, 0.99, 1.0)),
        ("Light_2F_Corridor", (-6.0, 8.65, 3.6 + 3.0), 280.0, (0.98, 0.99, 1.0)),
        ("Light_4F_Library", (-28.5, 12.2, 10.8 + 2.9), 420.0, (1.0, 0.89, 0.74)),
        ("Light_4F_Music", (3.8, 12.8, 10.8 + 2.9), 380.0, (1.0, 0.94, 0.85)),
        ("Light_5F_505_iMac", (-3.7, 3.6, 14.4 + 3.0), 420.0, (0.96, 0.98, 1.0)),
        ("Light_5F_509_Solder", (25.9, 3.6, 14.4 + 3.0), 420.0, (0.96, 0.99, 1.0)),
        ("Light_5F_510_PLC3D", (33.3, 3.6, 14.4 + 3.0), 420.0, (0.96, 0.99, 1.0)),
        ("Light_CJ_1F_SMT", (36.5, 14.5, 4.0), 720.0, (0.96, 0.99, 1.0)),
        ("Light_CJ_2F_Gym", (36.5, 14.5, 4.6 + 4.0), 720.0, (0.98, 0.97, 0.94)),
        ("Light_Gym_Arena_N", (-60.8, -24.0, 8.8), 2200.0, (1.0, 0.98, 0.94)),
        ("Light_Gym_Arena_S", (-60.8, -40.0, 8.8), 2200.0, (1.0, 0.98, 0.94)),
        ("Light_Bommaru_2F_W", (39.5, -16.5, 4.2 + 3.9), 520.0, (1.0, 0.93, 0.82)),
        ("Light_Bommaru_2F_E", (46.5, -16.5, 4.2 + 3.9), 520.0, (1.0, 0.93, 0.82)),
    ]
    for lname, (u, v, z), power, col in interior_lights:
        ld = bpy.data.lights.new(name=lname, type="POINT")
        ld.energy = power
        ld.shadow_soft_size = 1.0
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        lo.location = uvz_to_xyz(u, v, z)
        col_env.objects.link(lo)

    # 18 Hanbom High School Cameras (Exterior + Every Interior Zone)
    campus_cams = [
        ("Cam_01_Campus_Aerial", (18.0, -108.0, 58.0), (-4.0, -8.0, 6.0), 24.0),
        ("Cam_02_MainGate_Hero", (32.5, -82.0, 3.2), (24.0, -20.0, 8.5), 24.0),
        ("Cam_03_MainFacade_Plaza", (0.0, -34.0, 3.8), (0.0, 2.0, 10.2), 22.0),
        ("Cam_04_Bommaru_Piloti_Exterior", (20.0, -44.0, 3.5), (42.5, -21.0, 4.8), 22.0),
        ("Cam_05_1F_Lobby_Mascots", (0.0, 0.8, 1.7), (0.8, 7.2, 1.5), 20.0),
        ("Cam_06_1F_HairBeautySalon", (23.0, 6.4, 1.9), (31.5, 2.5, 1.2), 18.0),
        ("Cam_07_1F_TeachersOffice", (8.2, 6.5, 2.0), (16.5, 2.8, 1.1), 18.0),
        ("Cam_08_2F_Classroom_1_3", (-21.6, 6.5, 3.6 + 1.85), (-16.0, 2.6, 3.6 + 1.1), 18.0),
        ("Cam_09_4F_Library_Geulsarang", (-29.5, 10.3, 10.8 + 1.75), (-28.5, 13.5, 10.8 + 1.2), 18.0),
        ("Cam_10_4F_Music_SoundDesign", (5.2, 10.4, 10.8 + 1.75), (2.8, 13.4, 10.8 + 1.0), 18.0),
        ("Cam_11_5F_505_iMac_VisualDesign", (-6.8, 6.5, 14.4 + 1.85), (-1.5, 2.6, 14.4 + 1.05), 18.0),
        ("Cam_12_5F_509_Electronics_Solder", (22.8, 6.5, 14.4 + 1.85), (27.8, 2.6, 14.4 + 1.1), 18.0),
        ("Cam_13_5F_510_3DPrinter_PLC", (30.2, 6.5, 14.4 + 1.85), (35.2, 2.6, 14.4 + 1.1), 18.0),
        ("Cam_14_Changjo_1F_SMT", (29.2, 11.2, 2.25), (38.8, 16.2, 1.15), 18.0),
        ("Cam_15_Changjo_2F_VolleyballGym", (41.5, 10.2, 4.6 + 2.0), (32.5, 16.5, 4.6 + 1.2), 18.0),
        ("Cam_16_Gymnasium_VolleyballCourt", (-54.2, -49.5, 3.6), (-61.2, -26.0, 2.2), 18.0),
        ("Cam_17_Bommaru_2F_Cafeteria", (35.8, -9.2, 4.2 + 2.0), (45.0, -22.5, 4.2 + 1.1), 18.0),
        ("Cam_18_Corridor_Walkthrough", (-28.0, 8.65, 3.6 + 1.65), (25.0, 8.65, 3.6 + 1.60), 20.0),
    ]
    cams = [add_campus_cam(n, col_env, p, t, l) for n, p, t, l in campus_cams]

    # 6 Iconic Full-Suwon GTA City Cameras
    city_cams = [
        ("Cam_19_Suwon_Hanbom_Gwonseon_Aerial", (-180.0, -280.0, 145.0), (90.0, 60.0, 10.0), 24.0),
        ("Cam_20_Suwon_Hwaseong_Fortress", (4520.0, 1620.0, 240.0), (4020.0, 2680.0, 35.0), 24.0),
        ("Cam_21_Suwon_BigBird_Gwanggyo", (5350.0, 2100.0, 290.0), (7450.0, 2950.0, 45.0), 24.0),
        ("Cam_22_Suwon_Samsung_Yeongtong", (6550.0, -1080.0, 280.0), (7480.0, -220.0, 65.0), 24.0),
        ("Cam_23_Suwon_Station_Downtown", (2150.0, 120.0, 210.0), (2880.0, 850.0, 25.0), 24.0),
        ("Cam_24_Suwon_FullCity_GTA_Panorama", (-1400.0, -2600.0, 1850.0), (3800.0, 2600.0, 40.0), 22.0),
    ]
    for n, p, t, l in city_cams:
        cams.append(add_world_cam(n, col_env, p, t, l))

    scene.camera = cams[18]  # Default hero view: Hanbom High School & Gwonseon-gu Suwon Aerial!

    # EEVEE visual polish
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.eevee.use_gtao = True
    scene.eevee.gtao_distance = 2.0
    scene.eevee.use_bloom = True
    scene.eevee.bloom_threshold = 1.4
    scene.eevee.bloom_intensity = 0.04
    scene.eevee.use_ssr = True
    scene.eevee.use_ssr_refraction = True
    scene.eevee.shadow_cube_size = "1024"
    scene.eevee.shadow_cascade_size = "2048"
    scene.eevee.taa_render_samples = 48


def main():
    t0 = time.time()
    reset_scene()
    pal = build_palette()
    props = build_prop_library(pal)

    print("[MASTER] 1/3 Building 100% Hanbom High School Exterior & Interior BIM...")
    hanbom_col = ensure_collection("01_Hanbom_High_School")
    hanbom_stats = build_hanbom_campus(pal, props, root_col=hanbom_col)

    print("[MASTER] 2/3 Building Full Suwon-si 4-District City, Terrain, Roads, Water & Landmarks...")
    processed_dir = os.path.join(BASE_DIR, "data", "processed")
    suwon_stats = build_full_suwon_city(processed_dir, pal, props)

    print("[MASTER] 3/3 Configuring GTA Sky, Sunlight, Interior Illumination & 24 Cameras...")
    setup_world_lights_cameras()

    out_blend_dir = os.path.join(BASE_DIR, "output", "blend")
    os.makedirs(out_blend_dir, exist_ok=True)
    master_blend = os.path.join(out_blend_dir, "suwon_gta_hanbom_master.blend")
    bpy.ops.wm.save_as_mainfile(filepath=master_blend, compress=True)

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)

    report = {
        "master_blend": master_blend,
        "master_blend_size_mb": round(os.path.getsize(master_blend) / (1024 * 1024), 2),
        "total_objects": len(bpy.data.objects),
        "mesh_objects": len(mesh_objs),
        "total_vertices": total_verts,
        "total_polygons": total_polys,
        "materials_count": len(bpy.data.materials),
        "cameras_count": len(bpy.data.cameras),
        "build_time_sec": round(time.time() - t0, 2),
        "hanbom_stats": hanbom_stats,
        "suwon_stats": suwon_stats,
    }
    report_path = os.path.join(BASE_DIR, "output", "suwon_master_build_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print("[SUWON GTA MASTER BLENDER BUILD COMPLETE]")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
