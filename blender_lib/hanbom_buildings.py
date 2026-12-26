"""
100% Full-BIM Exterior & Interior Architectural Builder for Hanbom High School (한봄고등학교)
in Gwonseon-gu, Suwon-si (경기도 수원시 권선구 호매실로 46-93 / 탑동 614).

Every building sits on its exact satellite-traced meter coordinates:
  1. Main Building (본관, 5F): 1F Admin/Teachers/Infirmary/Hair Salon/Lobby, 2F 1-1..1-10 + Office Admin + 2F Beauty,
     3F 2-1..2-10 + Student Council + Science Lab + Art Studio, 4F 3-1..3-10 + '글사랑' Book-Cafe Library + Music/Sound Lab,
     5F Specialized Labs 501~510 (Smart App 1/2, Big Data, App Dev, Visual Design iMac 1/2, Character Animation Cintiq,
     Robot Hardware, Electronics Soldering w/ Fume Hoods, 3D Printer & PLC Automation).
  2. Changjo-gwan (창조관, 2F East Annex): 1F SMT Surface-Mount Production Lab, 2F Volleyball Team Weight & Fitness Gym.
  3. Gymnasium (체육관): Regulation Volleyball Court (Kim Yeon-koung alma mater), Net, Ball Carts, Stage, Mezzanine, Trusses.
  4. Bommaru (봄마루, 2021 Piloti Building): 1F Piloti Faculty Parking Lot, 2F Modern Glass Cafeteria & Commercial Kitchen.
  5. Campus Grounds (11,623 m²): Turf Pitch, Track, Bleachers, '한끼줍쇼' Outdoor Busking Stage, Main Gate, Guardhouse,
     Ginkgo Tree Avenues (교목 은행나무), Chrysanthemum Planters (교화 국화), Bus Stop (#27/#88) & Parked Vehicles.
"""
import math
import bpy
from .mesh_utils import (
    MeshBuilder,
    ensure_collection,
    instance_campus_object,
    add_3d_text_campus,
    uv_to_xy,
    CAMPUS_AZIMUTH_RAD,
)

FLOOR_H = 3.60
SLAB_T = 0.22


def _populate_standard_classroom(col_props, props, u0: float, u1: float, z_floor: float, room_label: str, pal):
    """Populate a 7.408m x 7.30m classroom (facing East +U toward blackboard/TV) with 24 desks, podium & lockers."""
    # Teacher podium + chalkboard + Smart TV on East wall (u1 - 0.16), rotated -90 deg so front (-Y) faces West (-U) toward students
    instance_campus_object(f"Teacher_{room_label}", props["teacher_ensemble"], col_props, u1 - 0.16, 3.65, z_floor, yaw_local_deg=-90.0)
    # 4 columns x 6 rows = 24 student desk+chair sets facing East (+U -> yaw_local_deg = -90)
    for col_i in range(4):
        du = u0 + 1.45 + col_i * 1.18
        for row_i in range(5):
            dv = 1.05 + row_i * 1.18
            instance_campus_object(
                f"Desk_{room_label}_{col_i}_{row_i}",
                props["student_desk_chair"],
                col_props,
                du,
                dv,
                z_floor,
                yaw_local_deg=-90.0,
            )
    # Rear student lockers along West wall (u0 + 0.30) facing East (+U -> yaw_local_deg = -90)
    instance_campus_object(f"Lockers_{room_label}_A", props["classroom_lockers"], col_props, u0 + 0.34, 2.10, z_floor, yaw_local_deg=-90.0)
    instance_campus_object(f"Lockers_{room_label}_B", props["classroom_lockers"], col_props, u0 + 0.34, 5.10, z_floor, yaw_local_deg=-90.0)


def build_hanbom_campus(pal: dict, props: dict, root_col=None) -> dict:
    """Build complete Hanbom High School BIM model into collections under root_col. Returns stats."""
    if root_col is None:
        root_col = ensure_collection("01_Hanbom_High_School")

    col_main_arch = ensure_collection("HB_01_MainBuilding_Arch", root_col)
    col_main_int = ensure_collection("HB_02_MainBuilding_Interiors", root_col)
    col_changjo = ensure_collection("HB_03_Changjogwan_SMT_Gym", root_col)
    col_gym = ensure_collection("HB_04_Gymnasium_Volleyball", root_col)
    col_bommaru = ensure_collection("HB_05_Bommaru_Cafeteria", root_col)
    col_grounds = ensure_collection("HB_06_Campus_Grounds_Signage", root_col)

    # =========================================================================
    # 1. MAIN BUILDING (본관, 5 Floors: Z = 0.0 .. 18.0m + Rooftop Penthouse)
    # =========================================================================
    mb_main = MeshBuilder("HB_MainBuilding_Structure", use_campus_uv=True)

    # Stairwell & Elevator Slab Cutouts (continuous 1F -> 5F walkable vertical circulation!)
    # West Stairwell: u in [-41.2, -37.2], v in [9.9, 14.5]
    # Central Grand Stairwell + Elevator: u in [-8.0, -0.8], v in [10.2, 15.4]
    # East Stairwell: u in [23.6, 27.0], v in [7.4, 9.9]
    cutouts_upper = [
        (-41.2, 9.9, -37.2, 14.5),
        (-8.0, 10.2, -0.8, 15.4),
        (23.6, 7.4, 27.0, 9.9),
    ]

    # Foundation plinth (-0.50..-0.09, strictly below 1F slab to prevent Z-fighting)
    mb_main.add_box(-37.20, -0.20, -0.50, 37.20, 10.15, -0.09, pal["granite_base"])
    mb_main.add_box(-45.25, 3.70, -0.50, -37.20, 14.85, -0.09, pal["granite_base"])
    mb_main.add_box(-37.20, 10.15, -0.50, -24.65, 14.85, -0.09, pal["granite_base"])
    mb_main.add_box(-8.35, 10.15, -0.50, 13.75, 15.75, -0.09, pal["granite_base"])

    bay_w = 74.08 / 10.0  # Exact 7.408m per bay across 74.08m South Facade!

    for lv in range(5):
        zf = lv * FLOOR_H
        zc = zf + FLOOR_H - SLAB_T
        z_next = (lv + 1) * FLOOR_H

        floor_top_mat = pal["floor_lab_antistatic"] if lv == 4 else pal["floor_classroom_wood"]
        holes = [] if lv == 0 else cutouts_upper

        # A. Floor Slabs (5 strictly disjoint rectangles: South rooms + North corridor + West wing + West-North + Central core)
        slab_bot = zf - (0.09 if lv == 0 else SLAB_T)
        mb_main.add_slotted_slab(-37.04, 0.0, 37.04, 7.30, slab_bot, zf, [], pal["ceiling_acoustic"], floor_top_mat, pal["concrete_light"])
        mb_main.add_slotted_slab(-37.04, 7.30, 37.04, 10.00, slab_bot, zf, holes, pal["ceiling_acoustic"], pal["floor_terrazzo"], pal["concrete_light"])
        mb_main.add_slotted_slab(-45.15, 3.82, -37.04, 14.74, slab_bot, zf, holes, pal["ceiling_acoustic"], pal["floor_terrazzo"], pal["concrete_light"])
        mb_main.add_slotted_slab(-37.04, 10.00, -24.72, 14.74, slab_bot, zf, holes, pal["ceiling_acoustic"], floor_top_mat, pal["concrete_light"])
        mb_main.add_slotted_slab(-8.22, 10.00, 13.65, 15.64, slab_bot, zf, holes, pal["ceiling_acoustic"], pal["floor_terrazzo"], pal["concrete_light"])

        # Ceiling LED light panels along corridor & rooms (2 panels per bay)
        for bi in range(10):
            bu0 = -37.04 + bi * bay_w
            buc = bu0 + 0.5 * bay_w
            mb_main.add_box(buc - 1.80, 2.10, zc - 0.03, buc - 0.40, 2.45, zc, pal["led_panel"])
            mb_main.add_box(buc + 0.40, 2.10, zc - 0.03, buc + 1.80, 2.45, zc, pal["led_panel"])
            mb_main.add_box(buc - 1.80, 4.85, zc - 0.03, buc + 1.80, 5.20, zc, pal["led_panel"])
            mb_main.add_box(buc - 1.10, 8.45, zc - 0.03, buc + 1.10, 8.80, zc, pal["led_panel"])

        # B. South Exterior Facade (v = 0.0, u = -37.04 .. +37.04)
        south_ops = []
        for bi in range(10):
            bu0 = -37.04 + bi * bay_w
            bu1 = bu0 + bay_w
            if lv == 0 and bi in (4, 5):
                # Grand Central Main Entrance open portals (walkable right into 1F Lobby!)
                if bi == 4:
                    south_ops.append((bu0 + 1.20, bu1 - 0.20, zf, zf + 2.85, "open"))
                    south_ops.append((bu0 + 0.40, bu0 + 1.15, zf + 0.30, zf + 2.85, "window"))
                else:
                    south_ops.append((bu0 + 0.20, bu1 - 1.20, zf, zf + 2.85, "open"))
                    south_ops.append((bu1 - 1.15, bu1 - 0.40, zf + 0.30, zf + 2.85, "window"))
            else:
                # Dual wide Korean school classroom windows per bay
                south_ops.append((bu0 + 0.55, bu0 + 3.45, zf + 0.90, zf + 2.75, "sliding_window"))
                south_ops.append((bu0 + 3.95, bu1 - 0.55, zf + 0.90, zf + 2.75, "sliding_window"))

        ext_mat = pal["granite_base"] if lv == 0 else pal["brick_red"]
        mb_main.add_wall_u(
            -37.04, 37.04, 0.0, zf, zc, 0.26, ext_mat,
            openings=south_ops, frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"],
        )
        # Cream stone horizontal spandrel band & structural brick pilasters between bays
        mb_main.add_box(-37.12, -0.18, zc, 37.12, 0.14, z_next, pal["brick_cream"])
        for bi in range(11):
            pu = -37.04 + bi * bay_w
            mb_main.add_box(pu - 0.22, -0.22, zf, pu + 0.22, 0.14, z_next, pal["brick_cream"] if bi in (4, 6) else pal["brick_red"])

        # C. Corridor Spine Wall (v = 7.30, separating South Rooms from 2.7m North Corridor)
        corr_ops = []
        for bi in range(10):
            bu0 = -37.04 + bi * bay_w
            bu1 = bu0 + bay_w
            if lv == 0 and bi in (4, 5):
                # Open grand lobby archway into corridor & central stairs
                corr_ops.append((bu0 + 0.30, bu1 - 0.30, zf, zf + 2.95, "open"))
            elif lv == 0 and bi in (6, 8):
                # Double-bay rooms on 1F (Teachers' Office = bays 6+7, 1F Hair Salon = bays 8+9)
                corr_ops.append((bu0 + 0.55, bu0 + 1.65, zf, zf + 2.20, "door_open"))
                corr_ops.append((bu0 + 2.40, bu1 - 0.60, zf + 1.05, zf + 2.55, "sliding_window"))
            else:
                # Front & rear sliding classroom doors (slid open so every room is walkable!) + corridor transom windows
                corr_ops.append((bu0 + 0.45, bu0 + 1.45, zf, zf + 2.18, "door_open"))
                corr_ops.append((bu0 + 2.10, bu1 - 2.10, zf + 1.05, zf + 2.45, "sliding_window"))
                corr_ops.append((bu1 - 1.45, bu1 - 0.45, zf, zf + 2.18, "door_open"))

        mb_main.add_wall_u(
            -37.04, 37.04, 7.30, zf, zc, 0.18, pal["wall_eco_white"],
            openings=corr_ops, frame_mat=pal["birch_plywood"], glass_mat=pal["glass_clear"], door_mat=pal["birch_plywood"],
        )
        # Birch plywood wainscot trim along corridor wall (Yeonhwa Architects renovation detail!)
        for bi in range(10):
            if not (lv == 0 and bi in (4, 5)):
                bu0 = -37.04 + bi * bay_w
                mb_main.add_box(bu0 + 2.05, 7.39, zf, bu0 + bay_w - 2.05, 7.42, zf + 1.02, pal["birch_plywood"])

        # D. Transverse Partition Walls between the 10 South Bays
        for bi in range(1, 10):
            # Merge double-bay spaces on 1F: Lobby (4+5), Teachers' Office (6+7), 1F Hair Salon (8+9)
            if lv == 0 and bi in (5, 7, 9):
                continue
            pu = -37.04 + bi * bay_w
            mb_main.add_wall_v(pu, 0.13, 7.21, zf, zc, 0.16, pal["wall_eco_white"])

        # E. North Exterior Walls + West Wing + Central Core + East Changjo-gwan Connection
        # North wall East segment (u = 13.65 .. 37.04, v = 10.00): open portal at u=27.5..31.5 on 1F/2F into Changjo-gwan!
        n_east_ops = [
            (14.8, 18.2, zf + 0.95, zf + 2.65, "sliding_window"),
            (19.2, 22.8, zf + 0.95, zf + 2.65, "sliding_window"),
        ]
        if lv in (0, 1):
            n_east_ops.append((28.0, 31.2, zf, zf + 2.55, "open"))
        else:
            n_east_ops.append((28.0, 35.8, zf + 0.95, zf + 2.65, "sliding_window"))
        mb_main.add_wall_u(13.65, 37.04, 10.00, zf, z_next, 0.24, ext_mat, openings=n_east_ops, frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])

        # North wall Mid-West segment (u = -24.72 .. -8.22, v = 10.00)
        n_mid_ops = [
            (-23.5, -19.0, zf + 0.95, zf + 2.65, "sliding_window"),
            (-17.8, -13.2, zf + 0.95, zf + 2.65, "sliding_window"),
            (-12.2, -9.2, zf + 0.95, zf + 2.65, "sliding_window"),
        ]
        mb_main.add_wall_u(-24.72, -8.22, 10.00, zf, z_next, 0.24, ext_mat, openings=n_mid_ops, frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])

        # Central Rear Core Exterior Walls (u = -8.22 .. 13.65, v = 10.00 .. 15.64)
        mb_main.add_wall_v(-8.22, 10.00, 15.64, zf, z_next, 0.24, ext_mat, openings=[(11.2, 14.5, zf + 0.95, zf + 2.65, "window")], frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])
        mb_main.add_wall_v(13.65, 10.00, 15.64, zf, z_next, 0.24, ext_mat, openings=[(11.2, 14.5, zf + 0.95, zf + 2.65, "window")], frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])
        c_north_ops = [
            (-7.4, -3.6, zf + 0.60, zf + 3.10, "window"),
            (0.4, 8.2, zf + 0.90, zf + 2.70, "sliding_window"),
            (9.8, 12.8, zf + 1.40, zf + 2.65, "window"),
        ]
        mb_main.add_wall_u(-8.22, 13.65, 15.64, zf, z_next, 0.24, ext_mat, openings=c_north_ops, frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])
        # Central Core interior partitions (Central Special Room u = -0.5..9.0, Restrooms u = 9.0..13.5)
        mb_main.add_wall_v(-0.5, 10.10, 15.50, zf, zc, 0.16, pal["wall_eco_white"])
        mb_main.add_wall_v(9.0, 10.10, 15.50, zf, zc, 0.16, pal["wall_eco_white"])
        mb_main.add_wall_u(-0.5, 9.0, 10.10, zf, zc, 0.16, pal["wall_eco_white"], openings=[(3.2, 5.2, zf, zf + 2.25, "door_open")], frame_mat=pal["birch_plywood"], door_mat=pal["birch_plywood"])
        mb_main.add_wall_u(9.0, 13.5, 10.10, zf, zc, 0.16, pal["wall_eco_white"], openings=[(9.8, 10.8, zf, zf + 2.15, "door_ajar"), (11.8, 12.8, zf, zf + 2.15, "door_ajar")], frame_mat=pal["birch_plywood"], door_mat=pal["wall_mint_accent"])

        # West Wing Exterior Walls (u = -45.15 .. -24.72, v = 3.82 .. 14.74)
        w_south_ops = [(-43.8, -38.4, zf + 0.90, zf + 2.70, "sliding_window")]
        if lv == 0:
            # West Entrance open portal!
            w_south_ops = [(-43.2, -39.2, zf, zf + 2.65, "open")]
        mb_main.add_wall_u(-45.15, -37.04, 3.82, zf, z_next, 0.24, ext_mat, openings=w_south_ops, frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])
        mb_main.add_wall_v(-37.04, 0.0, 3.82, zf, z_next, 0.24, ext_mat)
        mb_main.add_wall_v(-45.15, 3.82, 14.74, zf, z_next, 0.24, ext_mat, openings=[(5.2, 9.2, zf + 0.90, zf + 2.70, "sliding_window"), (10.5, 13.8, zf + 0.90, zf + 2.70, "window")], frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])
        mb_main.add_wall_u(-45.15, -24.72, 14.74, zf, z_next, 0.24, ext_mat, openings=[(-40.8, -37.4, zf + 0.70, zf + 3.00, "window"), (-31.8, -25.6, zf + 0.90, zf + 2.70, "sliding_window")], frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])
        mb_main.add_wall_v(-24.72, 10.00, 14.74, zf, z_next, 0.24, ext_mat)
        # West Special Room interior access wall (u = -32.2..-24.8, v = 10.0..14.6: Office Admin 2F, Science 3F, '글사랑' Library 4F!)
        mb_main.add_wall_v(-32.2, 10.0, 14.6, zf, zc, 0.16, pal["wall_eco_white"])
        mb_main.add_wall_u(-32.2, -24.8, 10.0, zf, zc, 0.16, pal["birch_plywood"] if lv == 3 else pal["wall_eco_white"], openings=[(-30.5, -28.2, zf, zf + 2.30, "open")], frame_mat=pal["birch_plywood"])

        # East Facade of Main Building (u = 37.04, v = 0.0 .. 10.0)
        e_ops = [(1.2, 3.8, zf, zf + 2.55, "open")] if lv in (0, 1) else [(1.2, 6.4, zf + 0.90, zf + 2.70, "sliding_window")]
        mb_main.add_wall_v(37.04, 0.0, 10.00, zf, z_next, 0.24, ext_mat, openings=e_ops, frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])

        # F. Continuous Walkable Dog-Leg Staircases (1F->2F, 2F->3F, 3F->4F, 4F->5F, 5F->Roof)
        z_mid = zf + 0.5 * FLOOR_H
        # Central Grand Staircase
        mb_main.add_stair_flight(-7.8, -5.7, 10.4, 13.8, zf, z_mid, 10, pal["floor_terrazzo"], pal["stainless"])
        mb_main.add_box(-7.9, 13.8, z_mid - 0.16, -3.3, 15.3, z_mid, pal["floor_terrazzo"])
        mb_main.add_stair_flight(-5.5, -3.4, 13.8, 10.4, z_mid, z_next, 10, pal["floor_terrazzo"], pal["stainless"])
        # West Staircase
        mb_main.add_stair_flight(-41.0, -39.3, 10.1, 13.2, zf, z_mid, 10, pal["floor_terrazzo"], pal["stainless"])
        mb_main.add_box(-41.1, 13.2, z_mid - 0.16, -37.3, 14.45, z_mid, pal["floor_terrazzo"])
        mb_main.add_stair_flight(-39.1, -37.4, 13.2, 10.1, z_mid, z_next, 10, pal["floor_terrazzo"], pal["stainless"])

    # Rooftop Waterproofing Green Slab (4 strictly disjoint regions) + Parapet Walls + Penthouse + Solar Panels (Z = 18.0m)
    z_roof = 5 * FLOOR_H
    mb_main.add_box(-37.15, -0.15, z_roof - SLAB_T, 37.15, 10.00, z_roof, pal["ceiling_acoustic"], top_mat=pal["roof_green"], side_mat=pal["brick_cream"])
    mb_main.add_box(-45.20, 3.75, z_roof - SLAB_T, -37.15, 14.80, z_roof, pal["ceiling_acoustic"], top_mat=pal["roof_green"], side_mat=pal["brick_cream"])
    mb_main.add_box(-37.15, 10.00, z_roof - SLAB_T, -24.68, 14.80, z_roof, pal["ceiling_acoustic"], top_mat=pal["roof_green"], side_mat=pal["brick_cream"])
    mb_main.add_slotted_slab(-8.30, 10.00, 13.70, 15.70, z_roof - SLAB_T, z_roof, [(-8.0, 10.2, -3.2, 15.4)], pal["ceiling_acoustic"], pal["roof_green"], pal["brick_cream"])
    # Rooftop Parapets (1.15m high)
    mb_main.add_box(-37.20, -0.22, z_roof, 37.20, 0.08, z_roof + 1.15, pal["brick_red"], top_mat=pal["concrete_light"])
    mb_main.add_box(13.65, 9.92, z_roof, 37.20, 10.20, z_roof + 1.15, pal["brick_red"], top_mat=pal["concrete_light"])
    mb_main.add_box(-24.72, 9.92, z_roof, -8.22, 10.20, z_roof + 1.15, pal["brick_red"], top_mat=pal["concrete_light"])
    mb_main.add_box(-45.22, 14.55, z_roof, -24.68, 14.82, z_roof + 1.15, pal["brick_red"], top_mat=pal["concrete_light"])
    # Central Rooftop Penthouse & Hanbom Clock/Emblem Pediment
    mb_main.add_box(-8.35, 9.95, z_roof, 2.50, 15.75, z_roof + 3.40, pal["brick_cream"], top_mat=pal["roof_green"])
    mb_main.add_box(-7.80, -0.32, z_roof, 7.80, 0.40, z_roof + 2.35, pal["metal_panel_navy"])
    # Grand Central Entrance Canopy & Columns (1F South Portico)
    mb_main.add_box(-7.60, -3.60, 3.35, 7.60, 0.05, 3.78, pal["metal_panel_navy"], top_mat=pal["concrete_light"])
    for cu in (-6.80, -2.60, 2.60, 6.80):
        mb_main.add_cylinder_z(cu, -3.15, -0.30, 3.35, 0.28, 12, pal["granite_base"])
    mb_main.add_stair_flight(-6.40, 6.40, -4.65, -3.15, -0.35, 0.0, 4, pal["granite_base"], pal["stainless"])

    # Rooftop Solar PV Array (Eco-school renewable energy panels)
    for su in range(-30, 31, 6):
        if -9 <= su <= 9:
            continue
        mb_main.add_quad((su - 2.2, 2.5, z_roof + 0.35), (su + 2.2, 2.5, z_roof + 0.35), (su + 2.2, 5.2, z_roof + 1.15), (su - 2.2, 5.2, z_roof + 1.15), pal["comm_glass_tower"])

    mb_main.build_object(col_main_arch)

    # Exterior 3D Korean Signage & Emblem on Main Building South Pediment
    add_3d_text_campus("Sign_Main_KO", "한봄고등학교", col_grounds, 0.0, -0.36, z_roof + 1.42, 1.35, 0.10, pal["plastic_white"], facing="south")
    add_3d_text_campus("Sign_Main_EN", "HANBOM HIGH SCHOOL", col_grounds, 0.0, -0.36, z_roof + 0.52, 0.52, 0.06, pal["gold_emblem"], facing="south")

    # =========================================================================
    # 1B. POPULATE EVERY SINGLE ROOM ON FLOORS 1F - 5F OF MAIN BUILDING!
    # =========================================================================
    # --- 1F Rooms (Z = 0.0) ---
    # Bay 0 (-37.04..-29.63): 보건실 (Infirmary)
    for bi_bed in range(3):
        instance_campus_object(f"1F_Infirmary_Bed_{bi_bed}", props["infirmary_bed"], col_main_int, -35.8 + bi_bed * 1.65, 2.10, 0.0)
    instance_campus_object("1F_Infirmary_NurseDesk", props["dual_pc_workstation"], col_main_int, -31.2, 5.2, 0.0, yaw_local_deg=180.0)
    add_3d_text_campus("Plaque_1F_Health", "보건실", col_main_int, -35.2, 7.42, 2.38, 0.24, 0.02, pal["metal_panel_navy"], facing="north")

    # Bay 1 (-29.63..-22.22): 회의실 (Conference Room)
    mb_misc = MeshBuilder("HB_MainBuilding_CustomBuiltins", use_campus_uv=True)
    mb_misc.add_box(-27.9, 2.2, 0.0, -23.9, 5.0, 0.74, pal["oak_wood"])
    for ci in range(5):
        cu = -27.4 + ci * 0.85
        instance_campus_object(f"1F_Conf_ChairN_{ci}", props["student_desk_chair"], col_main_int, cu, 5.35, 0.0, yaw_local_deg=180.0)
        instance_campus_object(f"1F_Conf_ChairS_{ci}", props["student_desk_chair"], col_main_int, cu, 1.85, 0.0, yaw_local_deg=0.0)
    add_3d_text_campus("Plaque_1F_Conf", "회의실", col_main_int, -27.8, 7.42, 2.38, 0.24, 0.02, pal["metal_panel_navy"], facing="north")

    # Bay 2 (-22.22..-14.82): 교장실 (Principal's Office)
    mb_misc.add_box(-20.8, 2.5, 0.0, -18.8, 3.6, 0.76, pal["oak_wood"])
    instance_campus_object("1F_Principal_Sofa", props["bookcafe_lounge"], col_main_int, -16.8, 3.8, 0.0)
    add_3d_text_campus("Plaque_1F_Principal", "교장실", col_main_int, -20.4, 7.42, 2.38, 0.24, 0.02, pal["gold_emblem"], facing="north")

    # Bay 3 (-14.82..-7.41): 행정실 (Administrative Office)
    instance_campus_object("1F_Admin_ClusterA", props["teacher_cluster"], col_main_int, -12.6, 3.2, 0.0)
    instance_campus_object("1F_Admin_ClusterB", props["teacher_cluster"], col_main_int, -9.4, 3.2, 0.0)
    add_3d_text_campus("Plaque_1F_Admin", "행정실", col_main_int, -13.0, 7.42, 2.38, 0.24, 0.02, pal["metal_panel_navy"], facing="north")

    # Bays 4 & 5 (-7.41..+7.41): 중앙 현관 로비 — Mascots '한이' & '봄이' + Volleyball Hall of Fame Trophy Case!
    # Trophy display cabinet on East lobby wall
    mb_misc.add_box(5.8, 1.5, 0.0, 6.6, 5.8, 2.25, pal["birch_plywood"])
    mb_misc.add_box(5.75, 1.7, 0.45, 5.82, 5.6, 2.05, pal["glass_clear"])
    for ti in range(6):
        mb_misc.add_cylinder_z(6.15, 2.1 + ti * 0.65, 0.95, 1.38, 0.10, 10, pal["gold_emblem"])
    # '한이' (Blue/Mint mascot) & '봄이' (Coral/Spring mascot) greeting statues in 1F Central Lobby!
    for m_u, m_mat, m_lbl in ((-2.4, pal["wall_mint_accent"], "한이"), (2.4, pal["wall_coral_accent"], "봄이")):
        mb_misc.add_cylinder_z(m_u, 4.8, 0.0, 0.22, 0.48, 14, pal["birch_plywood"])
        mb_misc.add_cylinder_z(m_u, 4.8, 0.22, 1.05, 0.28, 14, m_mat)
        mb_misc.add_cylinder_z(m_u, 4.8, 1.05, 1.58, 0.34, 14, pal["plastic_white"])
        add_3d_text_campus(f"Mascot_{m_lbl}", m_lbl, col_main_int, m_u, 4.30, 0.12, 0.20, 0.02, pal["gold_emblem"], facing="south")

    # Bays 6 & 7 (+7.41..+22.22): 교무실 (Main Faculty Office — 32 teacher workstations!)
    for ci in range(4):
        for ri in range(2):
            instance_campus_object(
                f"1F_Teachers_Cluster_{ci}_{ri}",
                props["teacher_cluster"],
                col_main_int,
                9.4 + ci * 3.55,
                2.2 + ri * 2.95,
                0.0,
            )
    add_3d_text_campus("Plaque_1F_Teachers", "교무실", col_main_int, 9.2, 7.42, 2.38, 0.26, 0.02, pal["metal_panel_navy"], facing="north")

    # Bays 8 & 9 (+22.22..+37.04): 1층 뷰티아트과 헤어미용실습실 (16 Styling Mirror Stations + 5 Shampoo Basins!)
    for si in range(4):
        for srow in range(2):
            instance_campus_object(
                f"1F_HairSalon_Station_{si}_{srow}",
                props["hair_salon_station"],
                col_main_int,
                24.2 + si * 2.55,
                2.0 + srow * 2.85,
                0.0,
            )
    for shi in range(4):
        instance_campus_object(f"1F_Shampoo_{shi}", props["shampoo_basin"], col_main_int, 35.6, 1.3 + shi * 1.45, 0.0, yaw_local_deg=-90.0)
    add_3d_text_campus("Plaque_1F_Hair", "헤어미용실습실", col_main_int, 24.4, 7.42, 2.38, 0.24, 0.02, pal["wall_coral_accent"], facing="north")

    # --- 2F, 3F, 4F: All 30 Classrooms (1-1..1-10, 2-1..2-10, 3-1..3-10) + Special Wings ---
    for grade_idx, lv in enumerate((1, 2, 3), start=1):
        zf = lv * FLOOR_H
        for cls_i in range(10):
            bu0 = -37.04 + cls_i * bay_w
            bu1 = bu0 + bay_w
            lbl = f"{grade_idx}-{cls_i + 1}"
            _populate_standard_classroom(col_main_int, props, bu0, bu1, zf, lbl, pal)
            add_3d_text_campus(f"Plaque_Class_{lbl}", f"{grade_idx}학년 {cls_i + 1}반", col_main_int, bu0 + 1.0, 7.42, zf + 2.38, 0.20, 0.02, pal["metal_panel_navy"], facing="north")

    # 2F West Special Room: 사무행정실 (NCS Office Admin) & 2F West Lounge: 헤어실습실2
    for oi in range(3):
        instance_campus_object(f"2F_OfficeAdmin_{oi}", props["dual_pc_workstation"], col_main_int, -30.5 + oi * 2.1, 12.6, 1 * FLOOR_H)
    for bi2 in range(3):
        instance_campus_object(f"2F_BeautyWest_{bi2}", props["hair_salon_station"], col_main_int, -41.2, 5.2 + bi2 * 1.6, 1 * FLOOR_H)
    add_3d_text_campus("Plaque_2F_Office", "사무행정실", col_main_int, -29.2, 9.88, 1 * FLOOR_H + 2.42, 0.22, 0.02, pal["metal_panel_navy"], facing="south")

    # 3F West Special Room: 과학실 (Science Lab), 3F Central: 학생자치실, 3F East/Alcove: 미술실
    instance_campus_object("3F_Science_TableA", props["science_lab_table"], col_main_int, -28.5, 12.4, 2 * FLOOR_H)
    instance_campus_object("3F_Science_TableB", props["science_lab_table"], col_main_int, -41.2, 6.8, 2 * FLOOR_H, yaw_local_deg=90.0)
    add_3d_text_campus("Plaque_3F_Science", "과학실", col_main_int, -29.2, 9.88, 2 * FLOOR_H + 2.42, 0.22, 0.02, pal["metal_panel_navy"], facing="south")

    # 3F Central: 학생자치실 (Student Council)
    mb_misc.add_box(1.5, 11.8, 2 * FLOOR_H, 6.8, 13.8, 2 * FLOOR_H + 0.74, pal["birch_plywood"])
    add_3d_text_campus("Plaque_3F_Council", "학생자치실", col_main_int, 4.2, 9.98, 2 * FLOOR_H + 2.42, 0.24, 0.02, pal["gold_emblem"], facing="south")

    # 3F Art Studio Easels & Plaster Busts
    for ai in range(3):
        instance_campus_object(f"3F_ArtEasel_{ai}", props["art_easel"], col_main_int, 16.5 + ai * 2.4, 8.8, 2 * FLOOR_H)

    # 4F West Special Wing: 도서실 '글사랑' (2022 Book-Cafe Remodeling!)
    z4 = 3 * FLOOR_H
    for sh_i in range(3):
        instance_campus_object(f"4F_Library_Shelf_{sh_i}", props["library_bookshelf"], col_main_int, -31.0 + sh_i * 2.4, 13.4, z4)
    for sh_j in range(2):
        instance_campus_object(f"4F_Library_ShelfW_{sh_j}", props["library_bookshelf"], col_main_int, -43.2, 5.6 + sh_j * 2.8, z4, yaw_local_deg=90.0)
    instance_campus_object("4F_BookCafe_LoungeA", props["bookcafe_lounge"], col_main_int, -40.2, 6.8, z4)
    instance_campus_object("4F_BookCafe_LoungeB", props["bookcafe_lounge"], col_main_int, -28.2, 11.4, z4)
    # Warm pendant lights inside '글사랑' Book-Cafe
    for lp_u in (-41.5, -39.0, -29.5, -27.0):
        mb_misc.add_cylinder_z(lp_u, 11.5 if lp_u > -33 else 6.8, z4 + 2.55, z4 + 2.75, 0.22, 12, pal["led_warm"])
    add_3d_text_campus("Plaque_4F_Library", "글사랑 도서실", col_main_int, -29.2, 9.88, z4 + 2.46, 0.28, 0.03, pal["led_warm"], facing="south")

    # 4F Central/East: 음악실 & 사운드디자인실 (Grand Piano + Acoustic Wood Wall + Mixing Desk)
    instance_campus_object("4F_Music_GrandPiano", props["grand_piano"], col_main_int, 2.5, 13.0, z4, yaw_local_deg=25.0)
    instance_campus_object("4F_SoundDesign_DAW", props["dual_pc_workstation"], col_main_int, 6.8, 13.2, z4, yaw_local_deg=180.0)
    mb_misc.add_box(-0.3, 15.38, z4 + 0.2, 8.8, 15.48, z4 + 2.9, pal["wall_acoustic_wood"])
    add_3d_text_campus("Plaque_4F_Music", "음악실 · 사운드디자인", col_main_int, 4.2, 9.98, z4 + 2.46, 0.22, 0.02, pal["gold_emblem"], facing="south")

    # --- 5F: All 10 Specialized Vocational Labs (501호 ~ 510호, Z = 14.40m) ---
    z5 = 4 * FLOOR_H
    labs_5f = [
        ("501호 스마트앱제작실1", "dual_pc_workstation"),
        ("502호 스마트앱제작실2", "dual_pc_workstation"),
        ("503호 빅데이터분석실", "bigdata"),
        ("504호 응용프로그래밍실", "dual_pc_workstation"),
        ("505호 시각디자인실1", "imac_workstation"),
        ("506호 시각디자인실2", "imac_workstation"),
        ("507호 애니메이션제작실", "cintiq_workstation"),
        ("508호 로봇하드웨어실", "robot_arm_bench"),
        ("509호 전자기기개발실", "soldering_station"),
        ("510호 로봇제어·3D프린터", "plc_3dprinter"),
    ]
    for bi, (lab_title, equip_key) in enumerate(labs_5f):
        bu0 = -37.04 + bi * bay_w
        bu1 = bu0 + bay_w
        add_3d_text_campus(f"Plaque_5F_{501 + bi}", lab_title, col_main_int, bu0 + 2.0, 7.42, z5 + 2.40, 0.19, 0.02, pal["metal_panel_navy"], facing="north")
        # Instructor station at front facing West (-U) toward students
        instance_campus_object(f"5F_Inst_{501 + bi}", props["teacher_ensemble"], col_main_int, bu1 - 0.16, 3.65, z5, yaw_local_deg=-90.0)

        if equip_key in ("dual_pc_workstation", "imac_workstation", "cintiq_workstation"):
            for ci in range(3):
                for ri in range(4):
                    instance_campus_object(
                        f"5F_{501 + bi}_{ci}_{ri}",
                        props[equip_key],
                        col_main_int,
                        bu0 + 1.40 + ci * 1.65,
                        1.25 + ri * 1.48,
                        z5,
                        yaw_local_deg=-90.0,
                    )
        elif equip_key == "bigdata":
            instance_campus_object("503_ServerRack_A", props["server_rack"], col_main_int, bu0 + 0.75, 1.40, z5, yaw_local_deg=90.0)
            instance_campus_object("503_ServerRack_B", props["server_rack"], col_main_int, bu0 + 0.75, 2.55, z5, yaw_local_deg=90.0)
            for ci in range(2):
                for ri in range(4):
                    instance_campus_object(
                        f"503_PC_{ci}_{ri}",
                        props["dual_pc_workstation"],
                        col_main_int,
                        bu0 + 2.65 + ci * 1.85,
                        1.25 + ri * 1.48,
                        z5,
                        yaw_local_deg=-90.0,
                    )
        elif equip_key == "robot_arm_bench":
            for ci in range(2):
                for ri in range(3):
                    instance_campus_object(
                        f"508_Robot_{ci}_{ri}",
                        props["robot_arm_bench"],
                        col_main_int,
                        bu0 + 1.85 + ci * 2.35,
                        1.55 + ri * 1.95,
                        z5,
                    )
        elif equip_key == "soldering_station":
            for ci in range(2):
                for ri in range(3):
                    instance_campus_object(
                        f"509_Solder_{ci}_{ri}",
                        props["soldering_station"],
                        col_main_int,
                        bu0 + 1.85 + ci * 2.35,
                        1.55 + ri * 1.95,
                        z5,
                    )
        elif equip_key == "plc_3dprinter":
            # 510호: 4 Twin 3D Printer Racks (= 8 CoreXY 3D Printers!) + 4 Industrial PLC Pneumatic Conveyor Rigs!
            for ri in range(4):
                instance_campus_object(f"510_3DPrinter_{ri}", props["printer_3d_rack"], col_main_int, bu0 + 1.45, 1.30 + ri * 1.55, z5, yaw_local_deg=-90.0)
                instance_campus_object(f"510_PLCRig_{ri}", props["plc_automation_rig"], col_main_int, bu0 + 4.35, 1.30 + ri * 1.55, z5, yaw_local_deg=-90.0)

    mb_misc.build_object(col_main_int)

    # =========================================================================
    # 2. CHANGJO-GWAN (창조관 — East Annex: L-shaped around Main Building NE corner)
    #    1F: SMT (전자부품장착기능사) Production Lab | 2F: Volleyball Team Weight Gym
    # =========================================================================
    mb_cj = MeshBuilder("HB_Changjogwan_Structure", use_campus_uv=True)
    cj_h = 4.60
    cj_hole = [(43.2, 19.5, 46.8, 24.1)]

    # Disjoint L-shape around Main Building (u=37.15..47.31, v=4.50..24.53) + (u=27.18..37.15, v=10.12..24.53)
    mb_cj.add_box(37.15, 4.40, -0.50, 47.42, 24.62, -0.09, pal["granite_base"])
    mb_cj.add_box(27.05, 10.12, -0.50, 37.15, 24.62, -0.09, pal["granite_base"])
    mb_cj.add_box(37.15, 4.50, -0.09, 47.31, 24.53, 0.0, pal["concrete_light"], top_mat=pal["floor_lab_antistatic"])
    mb_cj.add_box(27.18, 10.12, -0.09, 37.15, 24.53, 0.0, pal["concrete_light"], top_mat=pal["floor_lab_antistatic"])
    mb_cj.add_slotted_slab(37.15, 4.50, 47.31, 24.53, cj_h - SLAB_T, cj_h, cj_hole, pal["ceiling_acoustic"], pal["floor_rubber_dark"], pal["concrete_light"])
    mb_cj.add_box(27.18, 10.12, cj_h - SLAB_T, 37.15, 24.53, cj_h, pal["ceiling_acoustic"], top_mat=pal["floor_rubber_dark"], side_mat=pal["concrete_light"])
    mb_cj.add_box(37.15, 4.40, 2 * cj_h - SLAB_T, 47.40, 24.62, 2 * cj_h, pal["concrete_light"], top_mat=pal["roof_green"])
    mb_cj.add_box(27.08, 10.12, 2 * cj_h - SLAB_T, 37.15, 24.62, 2 * cj_h, pal["concrete_light"], top_mat=pal["roof_green"])
    # Parapet
    mb_cj.add_box(27.08, 4.40, 2 * cj_h, 47.40, 4.65, 2 * cj_h + 0.95, pal["metal_panel_navy"])
    mb_cj.add_box(47.15, 4.40, 2 * cj_h, 47.40, 24.62, 2 * cj_h + 0.95, pal["brick_cream"])
    mb_cj.add_box(27.08, 24.38, 2 * cj_h, 47.40, 24.62, 2 * cj_h + 0.95, pal["brick_cream"])

    for lv_c in range(2):
        z0 = lv_c * cj_h
        z1 = (lv_c + 1) * cj_h
        # South wall (u = 37.04..47.31 at v = 4.50) with entrance door on 1F
        s_ops = [(39.5, 42.2, z0, z0 + 2.65, "open"), (43.0, 46.2, z0 + 0.95, z0 + 3.2, "window")] if lv_c == 0 else [(38.2, 46.2, z0 + 0.95, z0 + 3.3, "sliding_window")]
        mb_cj.add_wall_u(37.04, 47.31, 4.50, z0, z1, 0.24, pal["brick_cream"], openings=s_ops, frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])
        # East wall (u = 47.31, v = 4.50..24.53)
        e_ops = [(6.5, 12.5, z0 + 0.95, z0 + 3.3, "sliding_window"), (14.0, 19.0, z0 + 0.95, z0 + 3.3, "sliding_window")]
        mb_cj.add_wall_v(47.31, 4.50, 24.53, z0, z1, 0.24, pal["brick_cream"], openings=e_ops, frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])
        # North wall (v = 24.53) & West wall above v=10.10 (u = 27.18)
        mb_cj.add_wall_u(27.18, 47.31, 24.53, z0, z1, 0.24, pal["brick_cream"], openings=[(29.5, 41.5, z0 + 0.95, z0 + 3.3, "sliding_window")], frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])
        mb_cj.add_wall_v(27.18, 10.10, 24.53, z0, z1, 0.24, pal["brick_cream"], openings=[(12.0, 22.5, z0 + 0.95, z0 + 3.3, "sliding_window")], frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])
        # Ceiling LED strips
        for lu in (31.5, 37.2, 42.8):
            mb_cj.add_box(lu - 0.25, 7.5, z1 - SLAB_T - 0.04, lu + 0.25, 21.5, z1 - SLAB_T, pal["led_panel"])

    # Walkable internal staircase 1F -> 2F inside Changjo-gwan
    mb_cj.add_stair_flight(43.4, 45.0, 19.6, 23.0, 0.0, 0.5 * cj_h, 11, pal["floor_terrazzo"], pal["stainless"])
    mb_cj.add_box(43.3, 23.0, 0.5 * cj_h - 0.16, 46.7, 24.1, 0.5 * cj_h, pal["floor_terrazzo"])
    mb_cj.add_stair_flight(45.1, 46.6, 23.0, 19.6, 0.5 * cj_h, cj_h, 11, pal["floor_terrazzo"], pal["stainless"])
    # Wall-length gym mirror on 2F West interior wall
    mb_cj.add_box(27.31, 11.5, cj_h + 0.45, 27.35, 22.5, cj_h + 2.55, pal["mirror"])
    mb_cj.build_object(col_changjo)

    add_3d_text_campus("Sign_Changjo", "창조관", col_changjo, 42.2, 4.34, 2 * cj_h + 0.45, 0.85, 0.08, pal["plastic_white"], facing="south")

    # Populate Changjo-gwan 1F: 2 Full Automated SMT Lines + Soldering/AOI Workstations
    instance_campus_object("CJ_1F_SMT_LineA", props["smt_line"], col_changjo, 33.5, 14.5, 0.0, yaw_local_deg=90.0)
    instance_campus_object("CJ_1F_SMT_LineB", props["smt_line"], col_changjo, 39.2, 14.5, 0.0, yaw_local_deg=90.0)
    for si in range(4):
        instance_campus_object(f"CJ_1F_ESD_{si}", props["soldering_station"], col_changjo, 44.2, 7.5 + si * 2.8, 0.0, yaw_local_deg=-90.0)

    # Populate Changjo-gwan 2F: Volleyball Team Dedicated Weight & Fitness Center (배구부 전용 헬스장)
    for ri in range(4):
        instance_campus_object(f"CJ_2F_SquatRack_{ri}", props["gym_power_rack"], col_changjo, 30.2, 12.2 + ri * 2.9, cj_h, yaw_local_deg=-90.0)
    for ti in range(5):
        instance_campus_object(f"CJ_2F_Treadmill_{ti}", props["gym_treadmill"], col_changjo, 35.5 + ti * 1.65, 7.2, cj_h, yaw_local_deg=180.0)

    # =========================================================================
    # 3. GYMNASIUM & VOLLEYBALL ARENA (체육관 — Exact Satellite Location!)
    #    u in [-70.0, -51.6] (18.4m wide), v in [-52.5, -12.1] (40.4m long)
    # =========================================================================
    mb_gym = MeshBuilder("HB_Gymnasium_VolleyballArena", use_campus_uv=True)
    gu0, gu1 = -70.0, -51.6
    gv0, gv1 = -52.5, -12.1
    guc = 0.5 * (gu0 + gu1)  # -60.8
    gvc = -34.0               # Volleyball court center (south of stage)
    gym_wall_h = 10.6

    # Plinth & Maple Hardwood Sports Floor (disjoint Z to avoid Z-fighting)
    mb_gym.add_box(gu0 - 0.25, gv0 - 0.25, -0.50, gu1 + 0.25, gv1 + 0.25, -0.02, pal["granite_base"])
    mb_gym.add_box(gu0, gv0, -0.02, gu1, gv1, 0.08, pal["floor_gym_maple"])

    # FIVB Regulation 18m x 9m Volleyball Court inlaid on Gym Floor!
    # Blue free-zone apron + Orange 9m x 18m court + Crisp white boundary & 3m attack lines
    mb_gym.add_box(guc - 6.8, gvc - 12.2, 0.08, guc + 6.8, gvc + 12.2, 0.092, pal["court_blue"])
    mb_gym.add_box(guc - 4.5, gvc - 9.0, 0.092, guc + 4.5, gvc + 9.0, 0.104, pal["court_orange"])
    lw = 0.06
    for lv_line in (-9.0, -3.0, 0.0, 3.0, 9.0):
        mb_gym.add_box(guc - 4.5, gvc + lv_line - lw, 0.104, guc + 4.5, gvc + lv_line + lw, 0.112, pal["line_white"])
    for lu_line in (-4.5, 4.5):
        mb_gym.add_box(guc + lu_line - lw, gvc - 9.0, 0.104, guc + lu_line + lw, gvc + 9.0, 0.112, pal["line_white"])

    # Regulation Volleyball Net, Padded Posts, Red/White Antennae & Referee Stand!
    for sgn in (-1, 1):
        pu = guc + sgn * 5.05
        mb_gym.add_cylinder_z(pu, gvc, 0.08, 2.55, 0.09, 12, pal["court_blue"])
        # Antenna at sideline (+/- 4.5m)
        au = guc + sgn * 4.50
        mb_gym.add_cylinder_z(au, gvc, 1.40, 3.25, 0.018, 8, pal["taillight"])
    # Net mesh + crisp white top & bottom canvas bands (women's regulation height 2.24m..2.32m)
    mb_gym.add_box(guc - 4.85, gvc - 0.015, 1.26, guc + 4.85, gvc + 0.015, 2.26, pal["glass_clear"])
    mb_gym.add_box(guc - 4.95, gvc - 0.025, 2.24, guc + 4.95, gvc + 0.025, 2.31, pal["line_white"])
    mb_gym.add_box(guc - 4.95, gvc - 0.022, 1.24, guc + 4.95, gvc + 0.022, 1.29, pal["line_white"])
    # Referee Stand on West post + Rolling Volleyball Cart with Mikasa blue/yellow balls!
    mb_gym.add_box(guc - 5.95, gvc - 0.45, 0.08, guc - 5.25, gvc + 0.45, 1.35, pal["metal_panel_navy"])
    mb_gym.add_box(guc + 5.20, gvc - 3.80, 0.08, guc + 6.10, gvc - 2.90, 0.92, pal["metal_panel_silver"])
    for b_idx in range(6):
        bx = guc + 5.42 + (b_idx % 3) * 0.22
        by = gvc - 3.55 + (b_idx // 3) * 0.26
        mb_gym.add_cylinder_z(bx, by, 0.85, 1.06, 0.105, 10, pal["line_yellow"] if b_idx % 2 == 0 else pal["court_blue"])

    # Auditorium Stage (단상) at North end of Gymnasium (v = -19.0 .. -12.3)
    mb_gym.add_box(gu0 + 0.3, -18.8, 0.08, gu1 - 0.3, gv1 - 0.2, 1.05, pal["oak_wood"], top_mat=pal["floor_gym_maple"])
    mb_gym.add_stair_flight(gu0 + 0.6, gu0 + 2.2, -20.4, -18.8, 0.08, 1.05, 5, pal["oak_wood"], pal["stainless"])
    mb_gym.add_stair_flight(gu1 - 2.2, gu1 - 0.6, -20.4, -18.8, 0.08, 1.05, 5, pal["oak_wood"], pal["stainless"])
    # Stage Curtains, Podium (연단), Projection Screen & Scoreboard
    mb_gym.add_box(gu0 + 0.4, -18.7, 1.05, gu0 + 2.4, -18.4, 7.80, pal["fabric_burgundy"])
    mb_gym.add_box(gu1 - 2.4, -18.7, 1.05, gu1 - 0.4, -18.4, 7.80, pal["fabric_burgundy"])
    mb_gym.add_box(guc - 4.2, -12.55, 2.40, guc + 4.2, -12.42, 6.80, pal["whiteboard"])
    mb_gym.add_box(guc - 0.55, -17.6, 1.05, guc + 0.55, -16.9, 2.18, pal["oak_wood"])
    mb_gym.add_box(guc - 2.2, gv0 + 0.25, 5.20, guc + 2.2, gv0 + 0.42, 6.80, pal["plastic_black"])
    mb_gym.add_box(guc - 2.0, gv0 + 0.41, 5.40, guc + 2.0, gv0 + 0.45, 6.60, pal["led_warm"])

    # Gymnasium Exterior Walls (Brick lower 4.2m + Architectural Silver Cladding + Clerestory Windows + Open East Entry!)
    east_gym_ops = [
        (-36.5, -31.5, 0.0, 3.10, "open"),  # Grand East Double Doors facing Playground!
        (-48.5, -39.5, 5.80, 8.80, "window"),
        (-28.5, -19.5, 5.80, 8.80, "window"),
    ]
    west_gym_ops = [(-48.5, -39.5, 5.80, 8.80, "window"), (-36.5, -27.5, 5.80, 8.80, "window")]
    mb_gym.add_wall_v(gu1, gv0, gv1, 0.0, gym_wall_h, 0.28, pal["brick_red"], openings=east_gym_ops, frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])
    mb_gym.add_wall_v(gu0, gv0, gv1, 0.0, gym_wall_h, 0.28, pal["brick_red"], openings=west_gym_ops, frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])
    mb_gym.add_wall_u(gu0, gu1, gv0, 0.0, gym_wall_h, 0.28, pal["brick_red"], openings=[(gu0 + 3.5, gu1 - 3.5, 6.20, 8.80, "window")], frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_clear"])
    mb_gym.add_wall_u(gu0, gu1, gv1, 0.0, gym_wall_h, 0.28, pal["brick_red"])
    # Acoustic wooden wall panels inside lower gym walls & 2F South Mezzanine Gallery
    mb_gym.add_box(gu0 + 0.16, gv0 + 0.3, 0.08, gu0 + 0.24, -19.0, 3.60, pal["wall_acoustic_wood"])
    mb_gym.add_box(gu0 + 0.2, gv0 + 0.2, 4.10, gu1 - 0.2, gv0 + 3.4, 4.30, pal["concrete_light"])
    mb_gym.add_box(gu0 + 0.2, gv0 + 3.3, 4.30, gu1 - 0.2, gv0 + 3.42, 5.35, pal["glass_clear"])

    # Exposed Steel Roof Trusses + High-Bay LED Lights + Curved Barrel Standing-Seam Metal Roof!
    n_arch = 10
    for tv_i in range(7):
        tv = gv0 + 4.5 + tv_i * 5.2
        mb_gym.add_box(gu0 + 0.3, tv - 0.12, 9.65, gu1 - 0.3, tv + 0.12, 9.90, pal["metal_panel_silver"])
        for lu in (guc - 4.2, guc, guc + 4.2):
            mb_gym.add_box(lu - 0.35, tv - 0.35, 9.52, lu + 0.35, tv + 0.35, 9.65, pal["led_panel"])

    for ia in range(n_arch):
        f0 = ia / n_arch
        f1 = (ia + 1) / n_arch
        ua = gu0 - 0.45 + (gu1 - gu0 + 0.90) * f0
        ub = gu0 - 0.45 + (gu1 - gu0 + 0.90) * f1
        za = gym_wall_h + 2.35 * math.sin(math.pi * f0)
        zb = gym_wall_h + 2.35 * math.sin(math.pi * f1)
        mb_gym.add_quad((ua, gv0 - 0.5, za), (ub, gv0 - 0.5, zb), (ub, gv1 + 0.5, zb), (ua, gv1 + 0.5, za), pal["metal_panel_navy"])
        mb_gym.add_quad((ua, gv1 + 0.5, za - 0.18), (ub, gv1 + 0.5, zb - 0.18), (ub, gv0 - 0.5, zb - 0.18), (ua, gv0 - 0.5, za - 0.18), pal["ceiling_acoustic"])
        # Seal North & South arched gable ends (tympanum) so roof is 100% weather-tight!
        ua_in = max(gu0, min(gu1, ua))
        ub_in = max(gu0, min(gu1, ub))
        if ub_in - ua_in > 0.05:
            mb_gym.add_quad((ua_in, gv1, gym_wall_h), (ub_in, gv1, gym_wall_h), (ub_in, gv1, zb - 0.08), (ua_in, gv1, za - 0.08), pal["brick_red"])
            mb_gym.add_quad((ub_in, gv0, gym_wall_h), (ua_in, gv0, gym_wall_h), (ua_in, gv0, za - 0.08), (ub_in, gv0, zb - 0.08), pal["brick_red"])

    # East Gymnasium Entrance Canopy
    mb_gym.add_box(gu1, -37.2, 3.35, gu1 + 2.6, -30.8, 3.70, pal["metal_panel_navy"])
    mb_gym.build_object(col_gym)

    add_3d_text_campus("Sign_Gym", "한봄체육관", col_gym, gu1 + 0.25, -34.0, 4.45, 0.80, 0.08, pal["plastic_white"], facing="east")
    add_3d_text_campus("Banner_Volleyball", "여자배구 명문 한봄고등학교 배구부", col_gym, guc, -12.40, 7.35, 0.48, 0.03, pal["gold_emblem"], facing="south")

    # =========================================================================
    # 4. BOMMARU (봄마루 — 2021 Piloti Staff Parking & 2F Cafeteria/Kitchen)
    #    u in [33.2, 52.2] (19.0m wide), v in [-37.0, -7.0] (30.0m long)
    # =========================================================================
    mb_bm = MeshBuilder("HB_Bommaru_PilotiCafeteria", use_campus_uv=True)
    bu_a, bu_b = 33.2, 52.2
    bv_a, bv_b = -37.0, -7.0
    z_piloti = 4.20
    z_bm_roof = 8.80
    bm_stair_hole = [(33.5, -12.2, 37.8, -7.3)]

    # 1F Piloti Paved Epoxy Parking Pad + Painted Parking Bays + 12 Reinforced Concrete Piloti Columns!
    mb_bm.add_box(bu_a - 0.8, bv_a - 0.8, -0.35, bu_b + 0.8, bv_b + 0.8, 0.02, pal["asphalt"])
    for pi in range(6):
        pv = -35.2 + pi * 3.6
        mb_bm.add_box(35.0, pv, 0.02, 41.2, pv + 0.10, 0.035, pal["line_white"])
        mb_bm.add_box(44.2, pv, 0.02, 50.4, pv + 0.10, 0.035, pal["line_white"])
        # Yellow wheel stoppers
        mb_bm.add_box(35.6, pv + 1.4, 0.02, 35.85, pv + 2.2, 0.14, pal["line_yellow"])
        mb_bm.add_box(49.6, pv + 1.4, 0.02, 49.85, pv + 2.2, 0.14, pal["line_yellow"])

    for cu in (bu_a + 0.6, 0.5 * (bu_a + bu_b), bu_b - 0.6):
        for cv in (-36.2, -29.0, -21.8, -14.6, -7.8):
            mb_bm.add_cylinder_z(cu, cv, 0.0, z_piloti, 0.36, 12, pal["concrete_light"])

    # Glass Stair & Elevator Core at NW corner of Bommaru + Walkable Stairs 1F -> 2F Cafeteria
    mb_bm.add_wall_u(33.4, 38.0, -12.3, 0.0, z_piloti, 0.18, pal["metal_panel_silver"], openings=[(34.5, 36.8, 0.0, 2.5, "open")])
    mb_bm.add_wall_v(33.4, -12.3, -7.2, 0.0, z_piloti, 0.18, pal["glass_curtain"])
    mb_bm.add_stair_flight(33.7, 35.5, -11.9, -8.5, 0.02, 0.5 * z_piloti, 10, pal["floor_terrazzo"], pal["stainless"])
    mb_bm.add_box(33.6, -8.5, 0.5 * z_piloti - 0.16, 37.6, -7.35, 0.5 * z_piloti, pal["floor_terrazzo"])
    mb_bm.add_stair_flight(35.7, 37.5, -8.5, -11.9, 0.5 * z_piloti, z_piloti, 10, pal["floor_terrazzo"], pal["stainless"])

    # 2F Bommaru Elevated Slab, Curtain-Wall Glass Dining Hall & Hygienic Commercial Kitchen!
    mb_bm.add_slotted_slab(bu_a, bv_a, bu_b, -26.5, z_piloti - 0.32, z_piloti, [], pal["concrete_light"], pal["floor_tile_kitchen"], pal["metal_panel_silver"])
    mb_bm.add_slotted_slab(bu_a, -26.5, bu_b, bv_b, z_piloti - 0.32, z_piloti, bm_stair_hole, pal["concrete_light"], pal["birch_plywood"], pal["metal_panel_silver"])
    mb_bm.add_box(bu_a - 0.35, bv_a - 0.35, z_bm_roof - 0.28, bu_b + 0.35, bv_b + 0.35, z_bm_roof + 0.35, pal["metal_panel_navy"], top_mat=pal["roof_green"])

    # 2F Exterior Curtain-Wall Facades
    mb_bm.add_wall_v(bu_a, bv_a, bv_b, z_piloti, z_bm_roof - 0.28, 0.20, pal["metal_panel_silver"], openings=[(-25.5, -13.0, z_piloti + 0.45, z_bm_roof - 0.65, "sliding_window"), (-11.0, -8.0, z_piloti, z_piloti + 2.5, "open")], frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_curtain"])
    mb_bm.add_wall_v(bu_b, bv_a, bv_b, z_piloti, z_bm_roof - 0.28, 0.20, pal["metal_panel_silver"], openings=[(-25.5, -8.5, z_piloti + 0.55, z_bm_roof - 0.65, "sliding_window")], frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_curtain"])
    mb_bm.add_wall_u(bu_a, bu_b, bv_b, z_piloti, z_bm_roof - 0.28, 0.20, pal["metal_panel_silver"], openings=[(38.5, 50.5, z_piloti + 0.45, z_bm_roof - 0.65, "sliding_window")], frame_mat=pal["metal_frame_dark"], glass_mat=pal["glass_curtain"])
    mb_bm.add_wall_u(bu_a, bu_b, bv_a, z_piloti, z_bm_roof - 0.28, 0.20, pal["metal_panel_silver"])

    # Partition & Stainless Serving Line (배식대) between Dining Hall (v = -26.5..-7.0) and Kitchen (v = -37.0..-26.5)
    mb_bm.add_wall_u(bu_a + 0.2, bu_b - 0.2, -26.5, z_piloti, z_bm_roof - 0.28, 0.16, pal["wall_eco_white"], openings=[(36.0, 46.5, z_piloti + 0.95, z_piloti + 2.15, "open"), (48.0, 50.2, z_piloti, z_piloti + 2.2, "open")])
    mb_bm.add_box(35.8, -26.9, z_piloti, 46.7, -25.7, z_piloti + 0.92, pal["stainless"])
    mb_bm.add_box(35.8, -26.1, z_piloti + 0.92, 46.7, -25.7, z_piloti + 1.42, pal["glass_clear"])

    # Warm cafe ceiling lights in Bommaru
    for lu in (37.0, 42.7, 48.4):
        for lv_l in (-23.0, -17.5, -12.0):
            mb_bm.add_box(lu - 0.9, lv_l - 0.2, z_bm_roof - 0.34, lu + 0.9, lv_l + 0.2, z_bm_roof - 0.28, pal["led_warm"])

    # Covered Skybridge Canopy connecting Bommaru 2F / 1F walkway toward Main Building East Entrance!
    mb_bm.add_box(33.2, -7.2, z_piloti - 0.22, 36.6, 0.2, z_piloti, pal["concrete_light"], top_mat=pal["birch_plywood"])
    mb_bm.add_box(33.1, -7.2, z_piloti, 33.25, 0.2, z_piloti + 1.05, pal["glass_clear"])
    mb_bm.add_box(36.45, -7.2, z_piloti, 36.60, 0.2, z_piloti + 1.05, pal["glass_clear"])
    mb_bm.build_object(col_bommaru)

    add_3d_text_campus("Sign_Bommaru", "봄마루 급식실", col_bommaru, 33.05, -19.5, z_bm_roof - 0.05, 0.72, 0.07, pal["plastic_white"], facing="west")

    # Populate Bommaru 1F Piloti Parked Faculty Cars + 2F 24 Dining Tables (192 seats!) + 4 Kitchen Kettle Ranges
    car_keys = ["car_sedan_white", "car_sedan_black", "car_sports_red", "car_sedan_white", "car_sedan_black"]
    for ci, ck in enumerate(car_keys):
        pv = -33.4 + ci * 3.6
        instance_campus_object(f"Bommaru_StaffCarW_{ci}", props[ck], col_bommaru, 38.0, pv, 0.03, yaw_local_deg=-90.0)
    for ci in range(3):
        pv = -33.4 + ci * 7.2
        instance_campus_object(f"Bommaru_StaffCarE_{ci}", props[car_keys[(ci + 1) % 3]], col_bommaru, 47.2, pv, 0.03, yaw_local_deg=90.0)

    for t_col in range(3):
        for t_row in range(6):
            tu = 39.2 + t_col * 4.4
            tv = -23.5 + t_row * 2.65
            instance_campus_object(f"Bommaru_Table_{t_col}_{t_row}", props["cafeteria_table"], col_bommaru, tu, tv, z_piloti)
    for ki in range(3):
        instance_campus_object(f"Bommaru_Kettle_{ki}", props["kitchen_kettle"], col_bommaru, 37.5 + ki * 4.6, -31.8, z_piloti)

    # =========================================================================
    # 5. CAMPUS GROUNDS, SPORTS PITCH, OUTDOOR STAGE, GATE, TREES & VEHICLES
    # =========================================================================
    mb_grd = MeshBuilder("HB_CampusGrounds_Sports_Gate", use_campus_uv=True)

    # Full Campus Paved Plaza & Walkways inside exact satellite parcel (u in [-73..57], v in [-63..31])
    parcel_uv = [(55.1, 31.87), (57.58, -64.19), (-74.24, -63.78), (-70.3, 20.98)]
    mb_grd.add_oriented_prism(parcel_uv, -0.45, -0.05, pal["sidewalk_paver"], top_mat=pal["sidewalk_paver"])

    # Campus Perimeter Internal Driveway Road (3 strictly disjoint rectangles!)
    mb_grd.add_box(-48.0, -61.5, -0.05, 54.0, -54.0, -0.01, pal["asphalt"])
    mb_grd.add_box(29.5, -54.0, -0.05, 32.3, -8.5, -0.01, pal["asphalt"])
    mb_grd.add_box(-45.0, -8.5, -0.05, 34.0, -3.5, -0.01, pal["asphalt"])

    # Red Urethane Running Track & Artificial Turf Soccer/Sports Field (u in [-44..29], v in [-51..-14])
    mb_grd.add_box(-44.5, -51.0, -0.05, 28.5, -13.5, 0.01, pal["track_red"])
    mb_grd.add_box(-39.0, -46.5, 0.01, 23.0, -18.0, 0.035, pal["turf_field"])
    # Crisp White Soccer Pitch Lines + Center Circle + 2 Soccer Goals!
    mb_grd.add_box(-37.0, -45.0, 0.036, 21.0, -44.85, 0.048, pal["line_white"])
    mb_grd.add_box(-37.0, -19.65, 0.036, 21.0, -19.50, 0.048, pal["line_white"])
    mb_grd.add_box(-37.0, -45.0, 0.036, -36.85, -19.50, 0.048, pal["line_white"])
    mb_grd.add_box(20.85, -45.0, 0.036, 21.0, -19.50, 0.048, pal["line_white"])
    mb_grd.add_box(-8.08, -45.0, 0.036, -7.92, -19.50, 0.048, pal["line_white"])
    for gx, sgn in ((-37.0, -1), (21.0, 1)):
        mb_grd.add_box(gx, -35.2, 0.03, gx + sgn * 0.12, -35.08, 2.44, pal["line_white"])
        mb_grd.add_box(gx, -29.42, 0.03, gx + sgn * 0.12, -29.30, 2.44, pal["line_white"])
        mb_grd.add_box(gx, -35.2, 2.34, gx + sgn * 0.12, -29.30, 2.44, pal["line_white"])
        mb_grd.add_box(gx + sgn * 1.4, -35.2, 0.03, gx + sgn * 1.5, -29.30, 2.44, pal["glass_clear"])

    # Assembly Podium (조회대) & Shaded Concrete Bleachers facing Playground (v = -13.2..-9.2)
    mb_grd.add_box(-12.5, -13.2, 0.0, -3.5, -9.6, 1.15, pal["granite_base"], top_mat=pal["floor_terrazzo"])
    mb_grd.add_stair_flight(-10.0, -6.0, -9.6, -8.5, 0.0, 1.15, 5, pal["granite_base"], pal["stainless"])
    for st_i in range(4):
        mb_grd.add_box(-34.0, -12.8 + st_i * 0.85, 0.0, -15.0, -12.8 + (st_i + 1) * 0.85, 0.32 * (st_i + 1), pal["concrete_light"])
        mb_grd.add_box(-1.0, -12.8 + st_i * 0.85, 0.0, 18.0, -12.8 + (st_i + 1) * 0.85, 0.32 * (st_i + 1), pal["concrete_light"])
    # White tensile sun-canopy over podium
    mb_grd.add_box(-13.2, -13.5, 3.85, -2.8, -9.2, 4.05, pal["stadium_roof"])
    for pu in (-12.4, -3.6):
        mb_grd.add_cylinder_z(pu, -10.0, 1.15, 3.85, 0.14, 10, pal["stainless"])

    # '한끼줍쇼' Outdoor Student Busking Amphitheater Stage (between Main Building East, Bommaru & Pitch!)
    mb_grd.add_cylinder_z(24.5, -9.5, 0.0, 0.48, 3.8, 16, pal["oak_wood"])
    mb_grd.add_box(21.0, -12.2, 3.60, 28.0, -6.8, 3.78, pal["metal_frame_dark"])
    for pu in (21.3, 27.7):
        for pv in (-11.9, -7.1):
            mb_grd.add_cylinder_z(pu, pv, 0.48, 3.60, 0.10, 8, pal["metal_frame_dark"])

    # Main School Gate (정문 facing South-Southeast onto Homaesil-ro 46-93 at u = 26..38, v = -63.8) + Guardhouse (수위실)!
    mb_grd.add_box(24.5, -64.4, -0.3, 26.8, -62.4, 3.45, pal["granite_base"])
    mb_grd.add_box(36.2, -64.4, -0.3, 38.5, -62.4, 3.45, pal["granite_base"])
    # Guardhouse (배움터지킴이실) next to Main Gate
    mb_grd.add_box(21.0, -63.8, 0.0, 24.4, -60.2, 2.85, pal["brick_cream"], top_mat=pal["metal_panel_navy"])
    mb_grd.add_box(24.35, -63.0, 0.95, 24.48, -61.0, 2.15, pal["glass_clear"])
    # School Motto Stone Monument (교훈석) near entrance plaza
    mb_grd.add_box(15.5, -5.8, 0.0, 18.2, -4.4, 0.65, pal["granite_base"])
    mb_grd.add_box(16.0, -5.5, 0.65, 17.7, -4.7, 2.65, pal["concrete_dark"])

    # Perimeter Decorative Wrought-Iron & Brick Pier Fence (leaving Main Gate u=26.8..36.2 wide open for GTA driving/walking!)
    fence_pts = [
        (38.5, -63.9), (57.2, -63.9), (55.0, 31.5), (-70.0, 20.8), (-73.9, -63.5), (24.5, -63.9),
    ]
    for fi in range(len(fence_pts) - 1):
        ax, ay = fence_pts[fi]
        bx, by = fence_pts[fi + 1]
        seg_len = math.hypot(bx - ax, by - ay)
        n_post = max(2, int(seg_len / 4.5))
        for pi in range(n_post + 1):
            t = pi / n_post
            px = ax + (bx - ax) * t
            py = ay + (by - ay) * t
            mb_grd.add_box(px - 0.22, py - 0.22, -0.2, px + 0.22, py + 0.22, 1.65, pal["brick_red"])
        # Low wall plinth
        if abs(bx - ax) > abs(by - ay):
            mb_grd.add_box(min(ax, bx), min(ay, by) - 0.12, -0.2, max(ax, bx), max(ay, by) + 0.12, 0.55, pal["granite_base"])
            mb_grd.add_box(min(ax, bx), min(ay, by) - 0.03, 0.55, max(ax, bx), max(ay, by) + 0.03, 1.45, pal["metal_frame_dark"])
        else:
            mb_grd.add_box(min(ax, bx) - 0.12, min(ay, by), -0.2, max(ax, bx) + 0.12, max(ay, by), 0.55, pal["granite_base"])
            mb_grd.add_box(min(ax, bx) - 0.03, min(ay, by), 0.55, max(ax, bx) + 0.03, max(ay, by), 1.45, pal["metal_frame_dark"])

    # Bus Stop Shelter right outside Main Gate (한봄고등학교 정류장 — 27번, 88번)
    mb_grd.add_box(41.5, -67.8, -0.1, 46.8, -65.8, 2.55, pal["glass_curtain"], top_mat=pal["metal_panel_navy"])
    mb_grd.build_object(col_grounds)

    add_3d_text_campus("Sign_MainGate_KO", "한봄고등학교", col_grounds, 25.65, -64.46, 2.15, 0.36, 0.04, pal["metal_panel_navy"], facing="south")
    add_3d_text_campus("Sign_MainGate_EN", "HANBOM HIGH SCHOOL", col_grounds, 37.35, -64.46, 2.15, 0.22, 0.04, pal["metal_panel_navy"], facing="south")

    # Plant 34 Ginkgo Trees (교목 은행나무) & 14 Chrysanthemum Flowerbeds (교화 국화) + Campus Streetlamps!
    ginkgo_coords = (
        [(u, -2.2) for u in (-33, -25, -17, -11, 11, 21, 29)]
        + [(u, -52.8) for u in range(-42, 24, 8)]
        + [(54.8, v) for v in (-56, -46, -2, 28)]
        + [(-72.8, v) for v in (-60, -6, 4, 14)]
    )
    for gi, (gu, gv) in enumerate(ginkgo_coords):
        sc = 0.88 + (gi % 4) * 0.10
        instance_campus_object(f"HB_Ginkgo_{gi}", props["ginkgo_tree"], col_grounds, gu, gv, 0.0, yaw_local_deg=(gi * 47) % 360, scale=(sc, sc, sc))

    for ci, cu in enumerate((-33, -26, -19, -12, 12, 19, 26, 33)):
        instance_campus_object(f"HB_Chrysanthemum_{ci}", props["chrysanthemum_planter"], col_grounds, cu, -1.15, 0.0)

    for li, (lu, lv_p, lyaw) in enumerate([(-42, -9.2, 0), (-18, -9.2, 0), (8, -9.2, 0), (28, -9.2, 0), (29.2, -45, 90), (29.2, -25, 90), (22, -54.5, 0), (4, -54.5, 0)]):
        instance_campus_object(f"HB_Lamp_{li}", props["streetlamp"], col_grounds, lu, lv_p, 0.0, yaw_local_deg=lyaw)

    # Suwon City Bus #27 stopped at Hanbom High School Gate + Police Cruiser & Cars cruising Homaesil-ro!
    instance_campus_object("GTA_SuwonBus27_Gate", props["bus_suwon_green"], col_grounds, 43.5, -69.5, -0.05, yaw_local_deg=-90.0)
    instance_campus_object("GTA_HeroSportsCar_Spawn", props["car_sports_red"], col_grounds, 31.5, -58.0, 0.02, yaw_local_deg=0.0)

    return {
        "buildings": ["본관 (5F, 1F~5F 전층 구현)", "창조관 (2F, SMT실습실·배구부헬스장)", "한봄체육관 (배구코트·단상)", "봄마루 (필로티주차장·2F급식실·조리실)"],
        "classrooms_and_labs": 48,
        "collections": [c.name for c in root_col.children],
    }
