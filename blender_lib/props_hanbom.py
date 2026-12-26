"""
30+ High-Detail Multi-Material Instanced 3D Asset Prefabs for Hanbom High School
(1F-5F rooms, 501-510 specialized labs, Changjo-gwan SMT & Weight Room, Gymnasium Volleyball Arena,
Bommaru Piloti Parking & Cafeteria/Kitchen, Campus Landscape) and GTA Suwon Vehicles.
"""
import math
import bpy
from .mesh_utils import MeshBuilder


def build_prop_library(pal: dict) -> dict:
    """Build and return dictionary of shared bpy.types.Mesh data-blocks."""
    props = {}

    # 1. Student Desk + Ergonomic Chair (origin at floor center of desk+chair pair, facing +Y = front of room)
    mb = MeshBuilder("Prop_StudentDeskChair")
    # Desk top (0.65m wide x 0.45m deep at z=0.73m)
    mb.add_box(-0.325, 0.02, 0.71, 0.325, 0.47, 0.74, pal["birch_plywood"])
    # Book basket under desk
    mb.add_box(-0.28, 0.06, 0.57, 0.28, 0.42, 0.59, pal["metal_panel_silver"])
    # 4 steel desk legs
    for lx in (-0.29, 0.29):
        for ly in (0.06, 0.43):
            mb.add_box(lx - 0.018, ly - 0.018, 0.0, lx + 0.018, ly + 0.018, 0.71, pal["metal_frame_dark"])
    # Chair seat & backrest behind desk (-Y)
    mb.add_box(-0.21, -0.44, 0.43, 0.21, -0.04, 0.46, pal["fabric_navy"])
    mb.add_box(-0.20, -0.46, 0.60, 0.20, -0.42, 0.82, pal["fabric_navy"])
    for lx in (-0.19, 0.19):
        for ly in (-0.42, -0.06):
            mb.add_box(lx - 0.015, ly - 0.015, 0.0, lx + 0.015, ly + 0.015, 0.43, pal["metal_frame_dark"])
        mb.add_box(lx - 0.015, -0.45, 0.43, lx + 0.015, -0.42, 0.78, pal["metal_frame_dark"])
    props["student_desk_chair"] = mb.build_mesh_data()

    # 2. Teacher Podium + Chalkboard + 75" Smart TV Ensemble (origin at wall center, facing -Y into classroom)
    mb = MeshBuilder("Prop_TeacherEnsemble")
    # Green chalkboard (3.8m wide) with aluminum chalk tray
    mb.add_box(-1.90, -0.06, 0.90, 1.90, 0.0, 2.15, pal["metal_panel_silver"])
    mb.add_box(-1.84, -0.075, 0.95, 1.84, -0.05, 2.10, pal["chalkboard"])
    mb.add_box(-1.90, -0.16, 0.86, 1.90, -0.05, 0.90, pal["metal_panel_silver"])
    # Wall-mounted 75" Smart TV beside board
    mb.add_box(2.05, -0.12, 1.15, 3.45, -0.04, 2.02, pal["plastic_black"])
    mb.add_box(2.09, -0.13, 1.19, 3.41, -0.11, 1.98, pal["screen_code"])
    # Taegeukgi frame above board
    mb.add_box(-0.30, -0.05, 2.25, 0.30, -0.01, 2.65, pal["plastic_white"])
    # Birch teacher podium (교탁) 1.1m in front of board
    mb.add_box(-0.55, -1.35, 0.0, 0.55, -0.80, 0.95, pal["birch_plywood"])
    mb.add_box(-0.58, -1.38, 0.95, 0.58, -0.77, 1.00, pal["oak_wood"])
    mb.add_box(-0.24, -1.12, 1.00, 0.24, -1.06, 1.28, pal["plastic_black"])
    props["teacher_ensemble"] = mb.build_mesh_data()

    # 3. Rear Classroom Locker Bank (2.6m wide x 0.45m deep x 1.55m high, 5x4 doors)
    mb = MeshBuilder("Prop_ClassroomLockers")
    mb.add_box(-1.30, -0.22, 0.0, 1.30, 0.22, 1.55, pal["birch_plywood"])
    for ix in range(5):
        ux0 = -1.24 + ix * 0.50
        for iz in range(4):
            zz0 = 0.08 + iz * 0.36
            m_door = pal["wall_mint_accent"] if (ix + iz) % 2 == 0 else pal["plastic_white"]
            mb.add_box(ux0, 0.21, zz0, ux0 + 0.46, 0.235, zz0 + 0.33, m_door)
    props["classroom_lockers"] = mb.build_mesh_data()

    # 4. 505호 Visual Design Lab Apple iMac 24" Workstation (2-person wide creative table or single unit)
    mb = MeshBuilder("Prop_iMacWorkstation")
    # Sleek white/birch designer desk (1.10m wide x 0.65m deep)
    mb.add_box(-0.55, -0.32, 0.71, 0.55, 0.32, 0.75, pal["plastic_white"])
    for lx in (-0.50, 0.50):
        mb.add_box(lx - 0.025, -0.28, 0.0, lx + 0.025, 0.28, 0.71, pal["metal_panel_silver"])
    # Apple iMac 24" stand, aluminum chin & glowing Retina screen
    mb.add_box(-0.09, 0.08, 0.75, 0.09, 0.22, 0.765, pal["metal_panel_silver"])
    mb.add_box(-0.045, 0.16, 0.76, 0.045, 0.19, 0.94, pal["metal_panel_silver"])
    mb.add_box(-0.275, 0.13, 0.87, 0.275, 0.155, 1.24, pal["metal_panel_silver"])
    mb.add_box(-0.26, 0.125, 0.92, 0.26, 0.135, 1.225, pal["screen_design"])
    # Magic Keyboard + Wacom Intuos Graphic Tablet
    mb.add_box(-0.24, -0.10, 0.75, 0.06, 0.01, 0.762, pal["plastic_white"])
    mb.add_box(0.12, -0.14, 0.75, 0.38, 0.04, 0.764, pal["plastic_black"])
    # Swivel designer chair
    mb.add_cylinder_z(0.0, -0.52, 0.0, 0.44, 0.04, 8, pal["metal_frame_dark"])
    mb.add_box(-0.24, -0.56, 0.0, 0.24, -0.48, 0.04, pal["metal_frame_dark"])
    mb.add_box(-0.48, -0.76, 0.0, -0.48, -0.28, 0.04, pal["metal_frame_dark"])
    mb.add_box(-0.23, -0.72, 0.44, 0.23, -0.32, 0.48, pal["fabric_navy"])
    mb.add_box(-0.22, -0.75, 0.48, 0.22, -0.70, 0.90, pal["fabric_navy"])
    props["imac_workstation"] = mb.build_mesh_data()

    # 5. 501~504호 Dual-Monitor Coding / Big Data Workstation
    mb = MeshBuilder("Prop_DualPCWorkstation")
    mb.add_box(-0.60, -0.32, 0.71, 0.60, 0.32, 0.75, pal["birch_plywood"])
    for lx in (-0.56, 0.56):
        mb.add_box(lx - 0.025, -0.28, 0.0, lx + 0.025, 0.28, 0.71, pal["metal_frame_dark"])
    # Dual 27" monitors angled slightly
    for mx in (-0.27, 0.27):
        mb.add_box(mx - 0.05, 0.14, 0.75, mx + 0.05, 0.22, 0.90, pal["plastic_black"])
        mb.add_box(mx - 0.25, 0.11, 0.87, mx + 0.25, 0.14, 1.19, pal["plastic_black"])
        mb.add_box(mx - 0.235, 0.105, 0.89, mx + 0.235, 0.115, 1.175, pal["screen_code"])
    # PC Tower under desk + keyboard
    mb.add_box(0.32, -0.22, 0.02, 0.52, 0.22, 0.46, pal["plastic_black"])
    mb.add_box(0.34, -0.225, 0.10, 0.36, -0.215, 0.40, pal["screen_code"])
    mb.add_box(-0.22, -0.14, 0.75, 0.18, -0.01, 0.768, pal["plastic_black"])
    # Chair
    mb.add_cylinder_z(0.0, -0.52, 0.0, 0.44, 0.04, 8, pal["metal_frame_dark"])
    mb.add_box(-0.23, -0.72, 0.44, 0.23, -0.32, 0.48, pal["plastic_black"])
    mb.add_box(-0.22, -0.75, 0.48, 0.22, -0.70, 0.92, pal["plastic_black"])
    props["dual_pc_workstation"] = mb.build_mesh_data()

    # 6. 507호 Character Creation Wacom Cintiq Animation Workstation
    mb = MeshBuilder("Prop_CintiqWorkstation")
    mb.add_box(-0.58, -0.34, 0.71, 0.58, 0.34, 0.75, pal["birch_plywood"])
    for lx in (-0.54, 0.54):
        mb.add_box(lx - 0.025, -0.30, 0.0, lx + 0.025, 0.30, 0.71, pal["metal_frame_dark"])
    # Tilted Wacom Cintiq 24 Pro pen display
    mb.add_quad((-0.30, -0.15, 0.77), (0.30, -0.15, 0.77), (0.30, 0.18, 1.04), (-0.30, 0.18, 1.04), pal["plastic_black"])
    mb.add_quad((-0.26, -0.12, 0.785), (0.26, -0.12, 0.785), (0.26, 0.15, 1.02), (-0.26, 0.15, 1.02), pal["screen_design"])
    mb.add_box(-0.23, -0.72, 0.44, 0.23, -0.32, 0.48, pal["fabric_mint"])
    mb.add_box(-0.22, -0.75, 0.48, 0.22, -0.70, 0.90, pal["fabric_mint"])
    mb.add_cylinder_z(0.0, -0.52, 0.0, 0.44, 0.04, 8, pal["metal_frame_dark"])
    props["cintiq_workstation"] = mb.build_mesh_data()

    # 7. 509호 Electronics Soldering Bench with Overhead Fume Extractor Hood
    mb = MeshBuilder("Prop_SolderingStation")
    # Heavy ESD green-top industrial bench (1.4m wide x 0.75m deep)
    mb.add_box(-0.70, -0.37, 0.76, 0.70, 0.37, 0.81, pal["oak_wood"])
    mb.add_box(-0.66, -0.33, 0.81, 0.66, 0.28, 0.822, pal["pcb_green"])
    for lx in (-0.65, 0.65):
        for ly in (-0.33, 0.33):
            mb.add_box(lx - 0.03, ly - 0.03, 0.0, lx + 0.03, ly + 0.03, 0.76, pal["metal_panel_navy"])
    # Upper instrument shelf with oscilloscope & DC power supply + soldering controller
    mb.add_box(-0.68, 0.14, 1.18, 0.68, 0.36, 1.22, pal["metal_panel_silver"])
    mb.add_box(-0.68, 0.32, 0.81, -0.64, 0.36, 1.55, pal["metal_panel_navy"])
    mb.add_box(0.64, 0.32, 0.81, 0.68, 0.36, 1.55, pal["metal_panel_navy"])
    mb.add_box(-0.55, 0.16, 1.22, -0.18, 0.34, 1.44, pal["plastic_white"])
    mb.add_box(-0.51, 0.155, 1.26, -0.28, 0.165, 1.40, pal["screen_code"])
    mb.add_box(0.15, 0.05, 0.82, 0.34, 0.22, 0.96, pal["metal_panel_navy"])
    # Articulated Fume Extraction Duct & Funnel Hood (납땜 환기 배기 암)
    mb.add_cylinder_z(0.0, 0.30, 1.22, 1.95, 0.045, 10, pal["stainless"])
    mb.add_box(-0.04, -0.05, 1.52, 0.04, 0.30, 1.59, pal["stainless"])
    mb.add_cylinder_z(0.0, -0.05, 1.32, 1.52, 0.13, 12, pal["glass_clear"])
    # Lab stool
    mb.add_cylinder_z(0.0, -0.55, 0.0, 0.50, 0.035, 8, pal["metal_frame_dark"])
    mb.add_cylinder_z(0.0, -0.55, 0.50, 0.55, 0.18, 12, pal["plastic_black"])
    props["soldering_station"] = mb.build_mesh_data()

    # 8. 510호 3D Printer Twin Rack Unit
    mb = MeshBuilder("Prop_3DPrinterRack")
    mb.add_box(-0.75, -0.35, 0.0, 0.75, 0.35, 0.78, pal["metal_frame_dark"], top_mat=pal["birch_plywood"])
    for px in (-0.36, 0.36):
        # CoreXY enclosed 3D printer frame
        mb.add_box(px - 0.26, -0.25, 0.78, px + 0.26, 0.25, 1.36, pal["glass_clear"])
        for cx in (px - 0.26, px + 0.24):
            for cy in (-0.25, 0.23):
                mb.add_box(cx, cy, 0.78, cx + 0.025, cy + 0.025, 1.38, pal["plastic_black"])
        mb.add_box(px - 0.26, -0.25, 0.78, px + 0.26, 0.25, 0.85, pal["plastic_black"])
        # Heated build plate + orange printed part + filament spool on top
        mb.add_box(px - 0.16, -0.16, 0.96, px + 0.16, 0.16, 0.98, pal["metal_panel_silver"])
        mb.add_box(px - 0.06, -0.06, 0.98, px + 0.06, 0.06, 1.10, pal["court_orange"])
        mb.add_cylinder_z(px, 0.12, 1.38, 1.54, 0.10, 12, pal["plastic_black"])
    props["printer_3d_rack"] = mb.build_mesh_data()

    # 9. 510호 PLC & Pneumatic Conveyor Automation Trainer Rig (생산자동화기능사 실습설비)
    mb = MeshBuilder("Prop_PLCAutomationRig")
    mb.add_box(-0.85, -0.42, 0.76, 0.85, 0.42, 0.82, pal["metal_panel_silver"])
    for lx in (-0.80, 0.80):
        for ly in (-0.38, 0.38):
            mb.add_box(lx - 0.03, ly - 0.03, 0.0, lx + 0.03, ly + 0.03, 0.76, pal["metal_panel_silver"])
    # Mini conveyor belt + pneumatic sorting actuators + PLC cabinet + 3-color tower beacon
    mb.add_box(-0.70, -0.12, 0.82, 0.45, 0.08, 0.96, pal["plastic_black"])
    mb.add_box(-0.45, 0.15, 0.82, 0.35, 0.36, 1.35, pal["plastic_white"])  # PLC wiring panel
    mb.add_box(0.50, -0.25, 0.82, 0.78, 0.25, 1.18, pal["metal_panel_navy"])  # HMI Touch box
    mb.add_box(0.52, -0.26, 0.94, 0.76, -0.24, 1.12, pal["screen_code"])
    # Red-Yellow-Green industrial signal tower
    mb.add_cylinder_z(-0.72, 0.28, 0.82, 1.30, 0.02, 8, pal["stainless"])
    mb.add_cylinder_z(-0.72, 0.28, 1.30, 1.38, 0.038, 10, pal["turf_field"])
    mb.add_cylinder_z(-0.72, 0.28, 1.38, 1.46, 0.038, 10, pal["line_yellow"])
    mb.add_cylinder_z(-0.72, 0.28, 1.46, 1.54, 0.038, 10, pal["taillight"])
    props["plc_automation_rig"] = mb.build_mesh_data()

    # 10. 508호 Desktop Robot Arm Bench + 503호 Big Data Server Rack
    mb = MeshBuilder("Prop_RobotArmBench")
    mb.add_box(-0.75, -0.45, 0.0, 0.75, 0.45, 0.78, pal["metal_frame_dark"], top_mat=pal["plastic_white"])
    for rx in (-0.38, 0.38):
        mb.add_cylinder_z(rx, 0.0, 0.78, 0.90, 0.11, 12, pal["metal_frame_dark"])
        mb.add_box(rx - 0.04, -0.04, 0.90, rx + 0.04, 0.04, 1.24, pal["court_orange"])
        mb.add_box(rx - 0.035, -0.03, 1.20, rx + 0.24, 0.03, 1.27, pal["court_orange"])
    props["robot_arm_bench"] = mb.build_mesh_data()

    mb = MeshBuilder("Prop_ServerRack")
    mb.add_box(-0.42, -0.48, 0.0, 0.42, 0.48, 2.05, pal["plastic_black"])
    mb.add_box(-0.36, -0.49, 0.10, 0.36, -0.47, 1.95, pal["glass_curtain"])
    for iz in range(10):
        zz = 0.18 + iz * 0.17
        mb.add_box(-0.32, -0.46, zz, 0.32, -0.44, zz + 0.04, pal["screen_code"])
    props["server_rack"] = mb.build_mesh_data()

    # 11. 1F/2F Beauty Art Hair Salon Styling Station + Shampoo Basin
    mb = MeshBuilder("Prop_HairSalonStation")
    # Double-sided illuminated salon mirror island (1.1m wide)
    mb.add_box(-0.52, -0.22, 0.0, 0.52, 0.22, 0.82, pal["birch_plywood"])
    mb.add_box(-0.48, -0.04, 0.86, 0.48, 0.04, 1.88, pal["led_warm"])
    mb.add_box(-0.44, -0.055, 0.90, 0.44, 0.055, 1.84, pal["mirror"])
    # Hydraulic salon chair & mannequin head on stand
    for side in (-1, 1):
        cy = side * 0.68
        mb.add_cylinder_z(0.0, cy, 0.0, 0.46, 0.05, 10, pal["stainless"])
        mb.add_cylinder_z(0.0, cy, 0.0, 0.03, 0.24, 12, pal["stainless"])
        mb.add_box(-0.24, cy - 0.22, 0.46, 0.24, cy + 0.22, 0.53, pal["fabric_mint"])
        bh_y = cy + side * 0.20
        mb.add_box(-0.23, bh_y - 0.04, 0.53, 0.23, bh_y + 0.04, 0.88, pal["fabric_mint"])
    # Mannequin head on counter
    mb.add_cylinder_z(0.32, -0.14, 0.82, 1.08, 0.08, 10, pal["wall_coral_accent"])
    props["hair_salon_station"] = mb.build_mesh_data()

    mb = MeshBuilder("Prop_ShampooBasin")
    mb.add_box(-0.34, 0.22, 0.0, 0.34, 0.65, 0.85, pal["plastic_white"])
    mb.add_cylinder_z(0.0, 0.35, 0.85, 1.02, 0.26, 12, pal["plastic_white"])
    mb.add_box(-0.30, -0.68, 0.15, 0.30, 0.16, 0.48, pal["fabric_mint"])
    mb.add_box(-0.30, -0.78, 0.0, 0.30, 0.10, 0.15, pal["plastic_black"])
    props["shampoo_basin"] = mb.build_mesh_data()

    # 12. 4F '글사랑' Book-Cafe Remodeled Birch Bookshelf (Open-Front Frame) & Cozy Sofa Lounge
    mb = MeshBuilder("Prop_LibraryBookshelf")
    # Back panel (+Y), left/right sides, bottom plinth & top cap so front (-Y) is wide open displaying all books!
    mb.add_box(-1.20, 0.18, 0.0, 1.20, 0.24, 2.05, pal["birch_plywood"])
    mb.add_box(-1.20, -0.24, 0.0, -1.14, 0.24, 2.05, pal["birch_plywood"])
    mb.add_box(1.14, -0.24, 0.0, 1.20, 0.24, 2.05, pal["birch_plywood"])
    mb.add_box(-1.20, -0.24, 0.0, 1.20, 0.24, 0.10, pal["birch_plywood"])
    mb.add_box(-1.20, -0.24, 2.00, 1.20, 0.24, 2.05, pal["birch_plywood"])
    book_mats = [pal["court_blue"], pal["wall_coral_accent"], pal["wall_mint_accent"], pal["gold_emblem"], pal["fabric_burgundy"]]
    for shelf_i in range(5):
        sz = 0.10 + shelf_i * 0.38
        mb.add_box(-1.14, -0.23, sz, 1.14, 0.18, sz + 0.03, pal["oak_wood"])
        for bi in range(12):
            bx = -1.08 + bi * 0.18
            bh = 0.24 + (bi % 3) * 0.04
            mb.add_box(bx, -0.20, sz + 0.03, bx + 0.14, 0.16, sz + 0.03 + bh, book_mats[(shelf_i + bi) % len(book_mats)])
    props["library_bookshelf"] = mb.build_mesh_data()

    mb = MeshBuilder("Prop_BookCafeLounge")
    # Birch cafe table + two facing cushioned sofas
    mb.add_box(-0.75, -0.38, 0.0, 0.75, 0.38, 0.68, pal["birch_plywood"])
    for sy in (-0.78, 0.78):
        mb.add_box(-0.80, sy - 0.28, 0.0, 0.80, sy + 0.28, 0.44, pal["fabric_mint"])
        back_y = sy - 0.24 if sy < 0 else sy + 0.24
        mb.add_box(-0.80, back_y - 0.06, 0.44, 0.80, back_y + 0.06, 0.86, pal["birch_plywood"])
    props["bookcafe_lounge"] = mb.build_mesh_data()

    # 13. 3F Science Lab Island Table + 3F Art Easel & Plaster Bust + 4F Grand Piano
    mb = MeshBuilder("Prop_ScienceLabTable")
    mb.add_box(-1.35, -0.55, 0.0, 1.35, 0.55, 0.84, pal["birch_plywood"], top_mat=pal["plastic_black"])
    mb.add_box(-1.20, -0.18, 0.84, -0.80, 0.18, 0.86, pal["stainless"])
    mb.add_cylinder_z(-1.00, 0.0, 0.86, 1.16, 0.02, 8, pal["stainless"])
    for sx in (-0.85, 0.0, 0.85):
        for sy in (-0.80, 0.80):
            mb.add_cylinder_z(sx, sy, 0.0, 0.54, 0.03, 8, pal["metal_frame_dark"])
            mb.add_cylinder_z(sx, sy, 0.54, 0.59, 0.16, 10, pal["fabric_navy"])
    props["science_lab_table"] = mb.build_mesh_data()

    mb = MeshBuilder("Prop_ArtEasel")
    mb.add_box(-0.28, -0.25, 0.0, -0.22, 0.25, 1.55, pal["oak_wood"])
    mb.add_box(0.22, -0.25, 0.0, 0.28, 0.25, 1.55, pal["oak_wood"])
    mb.add_box(-0.38, -0.06, 0.78, 0.38, 0.02, 1.48, pal["plastic_white"])
    mb.add_box(0.55, -0.18, 0.0, 0.92, 0.18, 0.95, pal["wall_eco_white"])
    mb.add_cylinder_z(0.735, 0.0, 0.95, 1.38, 0.14, 12, pal["plastic_white"])
    props["art_easel"] = mb.build_mesh_data()

    mb = MeshBuilder("Prop_GrandPiano")
    piano_poly = [(-0.78, -0.85), (0.78, -0.85), (0.78, 0.15), (0.25, 0.95), (-0.78, 0.95)]
    mb.add_oriented_prism(piano_poly, 0.68, 0.98, pal["car_black"])
    for lx, ly in [(-0.68, -0.75), (0.68, -0.75), (-0.50, 0.82)]:
        mb.add_cylinder_z(lx, ly, 0.0, 0.68, 0.055, 10, pal["car_black"])
    mb.add_box(-0.68, -0.96, 0.72, 0.68, -0.82, 0.78, pal["plastic_white"])
    mb.add_box(-0.42, -1.42, 0.0, 0.42, -1.10, 0.48, pal["car_black"])
    props["grand_piano"] = mb.build_mesh_data()

    # 14. 1F Teachers' Office 4-Desk Cluster & Infirmary Hospital Bed
    mb = MeshBuilder("Prop_TeacherDeskCluster")
    mb.add_box(-1.40, -0.75, 0.71, 1.40, 0.75, 0.75, pal["birch_plywood"])
    mb.add_box(-1.40, -0.03, 0.75, 1.40, 0.03, 1.18, pal["wall_mint_accent"])
    mb.add_box(-0.03, -0.75, 0.75, 0.03, 0.75, 1.18, pal["wall_mint_accent"])
    for lx in (-1.34, 0.0, 1.34):
        for ly in (-0.70, 0.70):
            mb.add_box(lx - 0.03, ly - 0.03, 0.0, lx + 0.03, ly + 0.03, 0.71, pal["metal_frame_dark"])
    for dx in (-0.70, 0.70):
        for dy, sgn in ((-0.38, -1), (0.38, 1)):
            mb.add_box(dx - 0.24, dy - sgn * 0.24, 0.84, dx + 0.24, dy - sgn * 0.21, 1.14, pal["plastic_black"])
            mb.add_box(dx - 0.23, dy + sgn * 0.35, 0.44, dx + 0.23, dy + sgn * 0.75, 0.49, pal["fabric_navy"])
            mb.add_cylinder_z(dx, dy + sgn * 0.55, 0.0, 0.44, 0.04, 8, pal["metal_frame_dark"])
    props["teacher_cluster"] = mb.build_mesh_data()

    mb = MeshBuilder("Prop_InfirmaryBed")
    mb.add_box(-0.48, -1.00, 0.48, 0.48, 1.00, 0.66, pal["plastic_white"])
    mb.add_box(-0.48, -0.40, 0.66, 0.48, 1.00, 0.70, pal["wall_mint_accent"])
    mb.add_box(-0.34, -0.92, 0.66, 0.34, -0.60, 0.75, pal["plastic_white"])
    mb.add_box(-0.50, -1.04, 0.0, 0.50, -0.98, 0.96, pal["birch_plywood"])
    mb.add_box(-0.50, 0.98, 0.0, 0.50, 1.04, 0.78, pal["birch_plywood"])
    props["infirmary_bed"] = mb.build_mesh_data()

    # 15. Changjo-gwan 1F SMT Surface-Mount Production Line & 2F Volleyball Gym Weight Rack / Treadmill
    mb = MeshBuilder("Prop_SMTProductionLine")
    # 7.6m automated SMT line: Loader -> Paste Printer -> Chip Mounter -> 6-Zone Reflow Oven -> Unloader
    mb.add_box(-3.80, -0.60, 0.0, -2.10, 0.60, 1.48, pal["plastic_white"])
    mb.add_box(-2.95, -0.62, 0.95, -2.25, -0.58, 1.32, pal["glass_curtain"])
    mb.add_box(-2.00, -0.68, 0.0, 0.20, 0.68, 1.62, pal["pcb_green"])
    mb.add_box(-1.80, -0.70, 0.95, 0.0, -0.66, 1.44, pal["glass_clear"])
    mb.add_box(0.30, -0.65, 0.0, 3.80, 0.65, 1.52, pal["metal_panel_silver"])
    # Exhaust stacks & status beacons on Reflow Oven & Mounter
    for ex in (1.10, 2.90):
        mb.add_cylinder_z(ex, 0.0, 1.52, 2.55, 0.11, 12, pal["stainless"])
    for bx in (-2.5, -0.9, 1.8):
        mb.add_cylinder_z(bx, -0.45, 1.52, 1.85, 0.04, 8, pal["turf_field"])
    props["smt_line"] = mb.build_mesh_data()

    mb = MeshBuilder("Prop_GymPowerRack")
    for px in (-0.62, 0.62):
        for py in (-0.55, 0.55):
            mb.add_box(px - 0.04, py - 0.04, 0.0, px + 0.04, py + 0.04, 2.25, pal["metal_frame_dark"])
        mb.add_box(px - 0.04, -0.55, 2.18, px + 0.04, 0.55, 2.25, pal["metal_frame_dark"])
    mb.add_box(-0.62, 0.51, 2.18, 0.62, 0.59, 2.25, pal["court_orange"])
    # Olympic barbell + weight plates + bench
    mb.add_box(-1.10, 0.46, 1.38, 1.10, 0.50, 1.42, pal["stainless"])
    for wx in (-0.88, -0.80, 0.80, 0.88):
        mb.add_box(wx - 0.025, 0.26, 1.18, wx + 0.025, 0.70, 1.62, pal["car_black"])
    mb.add_box(-0.18, -0.65, 0.42, 0.18, 0.45, 0.49, pal["fabric_burgundy"])
    mb.add_box(-0.12, -0.55, 0.0, 0.12, 0.35, 0.42, pal["metal_frame_dark"])
    props["gym_power_rack"] = mb.build_mesh_data()

    mb = MeshBuilder("Prop_GymTreadmill")
    mb.add_box(-0.44, -0.95, 0.0, 0.44, 0.95, 0.20, pal["plastic_black"])
    mb.add_box(-0.36, -0.85, 0.20, 0.36, 0.65, 0.22, pal["floor_rubber_dark"])
    mb.add_box(-0.44, 0.65, 0.20, -0.36, 0.75, 1.35, pal["metal_frame_dark"])
    mb.add_box(0.36, 0.65, 0.20, 0.44, 0.75, 1.35, pal["metal_frame_dark"])
    mb.add_box(-0.42, 0.55, 1.28, 0.42, 0.85, 1.46, pal["plastic_black"])
    mb.add_box(-0.24, 0.53, 1.32, 0.24, 0.56, 1.44, pal["screen_code"])
    props["gym_treadmill"] = mb.build_mesh_data()

    # 16. Bommaru Cafeteria 8-Seat Dining Table & Commercial Kitchen Soup Kettle Range
    mb = MeshBuilder("Prop_CafeteriaTable8")
    mb.add_box(-1.15, -0.42, 0.72, 1.15, 0.42, 0.76, pal["birch_plywood"])
    for lx in (-0.95, 0.95):
        mb.add_box(lx - 0.035, -0.35, 0.0, lx + 0.035, 0.35, 0.72, pal["stainless"])
    for ix in range(4):
        sx = -0.84 + ix * 0.56
        for sy, m_seat in ((-0.68, pal["fabric_mint"]), (0.68, pal["fabric_navy"])):
            mb.add_cylinder_z(sx, sy, 0.42, 0.46, 0.17, 10, m_seat)
            mb.add_cylinder_z(sx, sy, 0.0, 0.42, 0.025, 8, pal["stainless"])
    props["cafeteria_table"] = mb.build_mesh_data()

    mb = MeshBuilder("Prop_KitchenKettleRange")
    mb.add_box(-1.60, -0.55, 0.0, 1.60, 0.55, 0.88, pal["stainless"])
    for kx in (-0.85, 0.85):
        mb.add_cylinder_z(kx, 0.0, 0.55, 1.18, 0.46, 16, pal["stainless"])
        mb.add_cylinder_z(kx, 0.0, 1.18, 1.24, 0.48, 16, pal["metal_frame_dark"])
    # Overhead commercial exhaust hood
    mb.add_box(-1.75, -0.68, 1.95, 1.75, 0.68, 2.45, pal["stainless"])
    props["kitchen_kettle"] = mb.build_mesh_data()

    # 17. Hanbom School Tree: Ginkgo Tree (교목 은행나무) & Chrysanthemum Planter (교화 국화)
    mb = MeshBuilder("Prop_GinkgoTree")
    mb.add_cylinder_z(0.0, 0.0, 0.0, 3.2, 0.22, 10, pal["tree_bark"])
    mb.add_cylinder_z(0.0, 0.0, 2.8, 5.8, 1.85, 12, pal["ginkgo_leaf"])
    mb.add_cylinder_z(0.3, -0.2, 4.4, 7.2, 1.45, 12, pal["ginkgo_gold"])
    mb.add_cylinder_z(-0.25, 0.25, 5.8, 8.3, 0.95, 10, pal["ginkgo_gold"])
    props["ginkgo_tree"] = mb.build_mesh_data()

    mb = MeshBuilder("Prop_ChrysanthemumPlanter")
    mb.add_box(-1.40, -0.55, 0.0, 1.40, 0.55, 0.42, pal["granite_base"])
    mb.add_box(-1.30, -0.45, 0.38, 1.30, 0.45, 0.44, pal["tree_bark"])
    for fx in (-1.05, -0.52, 0.0, 0.52, 1.05):
        for fy in (-0.22, 0.22):
            mb.add_cylinder_z(fx, fy, 0.42, 0.64, 0.20, 8, pal["ginkgo_leaf"])
            mb.add_cylinder_z(fx, fy, 0.60, 0.76, 0.16, 8, pal["chrysanthemum"])
    props["chrysanthemum_planter"] = mb.build_mesh_data()

    # 18. Streetlamp & Traffic Signal Pole
    mb = MeshBuilder("Prop_StreetLamp")
    mb.add_cylinder_z(0.0, 0.0, 0.0, 7.2, 0.09, 8, pal["metal_panel_silver"])
    mb.add_box(-0.08, 0.0, 7.05, 0.08, 1.85, 7.20, pal["metal_panel_silver"])
    mb.add_box(-0.18, 1.45, 6.96, 0.18, 1.95, 7.06, pal["headlight"])
    props["streetlamp"] = mb.build_mesh_data()

    # 19. GTA Vehicles (facing +Y forward, wheels on Z=0)
    def make_car(name: str, body_mat, length: float, width: float, roof_z: float, sporty: bool = False, police: bool = False):
        cm = MeshBuilder(name)
        hw = 0.5 * width
        hl = 0.5 * length
        # Chassis & lower body
        cm.add_box(-hw, -hl, 0.22, hw, hl, 0.82, body_mat)
        # Front grille, headlights, rear taillights
        cm.add_box(-hw * 0.65, hl - 0.03, 0.34, hw * 0.65, hl + 0.02, 0.58, pal["plastic_black"])
        for sx in (-1, 1):
            cm.add_box(sx * hw * 0.58 - 0.14, hl - 0.02, 0.54, sx * hw * 0.58 + 0.14, hl + 0.03, 0.72, pal["headlight"])
            cm.add_box(sx * hw * 0.58 - 0.16, -hl - 0.03, 0.56, sx * hw * 0.58 + 0.16, -hl + 0.02, 0.72, pal["taillight"])
        # Cabin greenhouse
        cab_pts = [(-hw * 0.86, -hl * 0.52), (hw * 0.86, -hl * 0.52), (hw * 0.86, hl * 0.32), (-hw * 0.86, hl * 0.32)]
        cm.add_oriented_prism(cab_pts, 0.82, roof_z, pal["glass_curtain"], top_mat=body_mat)
        if sporty:
            cm.add_box(-hw * 0.90, -hl + 0.05, 0.82, hw * 0.90, -hl + 0.28, 1.02, pal["car_black"])
        if police:
            cm.add_box(-0.48, -0.15, roof_z, 0.0, 0.15, roof_z + 0.14, pal["taillight"])
            cm.add_box(0.0, -0.15, roof_z, 0.48, 0.15, roof_z + 0.14, pal["screen_code"])
        # 4 Wheels
        for wx in (-hw - 0.04, hw - 0.16):
            for wy in (-hl * 0.62, hl * 0.62):
                cm.add_box(wx, wy - 0.34, 0.0, wx + 0.20, wy + 0.34, 0.66, pal["plastic_black"])
                cm.add_box(wx - 0.01, wy - 0.18, 0.16, wx + 0.21, wy + 0.18, 0.50, pal["metal_panel_silver"])
        return cm.build_mesh_data()

    def make_bus(name: str, bus_mat):
        bm = MeshBuilder(name)
        hw, hl = 1.26, 5.45  # 10.9m Korean city bus (#27 / #88 / #3003)
        bm.add_box(-hw, -hl, 0.36, hw, hl, 1.25, bus_mat)
        bm.add_box(-hw, -hl, 1.25, hw, hl, 2.55, pal["glass_curtain"])
        bm.add_box(-hw, -hl, 2.55, hw, hl, 3.05, bus_mat, top_mat=pal["plastic_white"])
        # Rooftop AC pod & LED destination sign
        bm.add_box(-0.85, -1.60, 3.05, 0.85, 1.80, 3.28, pal["plastic_white"])
        bm.add_box(-0.75, hl - 0.02, 2.60, 0.75, hl + 0.03, 2.92, pal["court_orange"])
        for sx in (-1, 1):
            bm.add_box(sx * 0.88 - 0.18, hl - 0.02, 0.62, sx * 0.88 + 0.18, hl + 0.03, 0.84, pal["headlight"])
            bm.add_box(sx * 0.88 - 0.18, -hl - 0.03, 0.68, sx * 0.88 + 0.18, -hl + 0.02, 1.05, pal["taillight"])
        for wx in (-hw - 0.04, hw - 0.22):
            for wy in (-3.25, 3.25):
                bm.add_box(wx, wy - 0.48, 0.0, wx + 0.26, wy + 0.48, 0.96, pal["plastic_black"])
        return bm.build_mesh_data()

    props["car_sedan_white"] = make_car("GTA_Car_SedanWhite", pal["car_white"], 4.65, 1.86, 1.44)
    props["car_sedan_black"] = make_car("GTA_Car_SedanBlack", pal["car_black"], 4.82, 1.88, 1.46)
    props["car_sports_red"] = make_car("GTA_Car_SportsRed", pal["car_red"], 4.55, 1.96, 1.28, sporty=True)
    props["car_police"] = make_car("GTA_Car_SuwonPolice", pal["police_blue"], 4.75, 1.88, 1.46, police=True)
    props["bus_suwon_green"] = make_bus("GTA_Bus_Suwon27_Green", pal["bus_green"])
    props["bus_suwon_red"] = make_bus("GTA_Bus_Express3003_Red", pal["bus_red"])

    return props
