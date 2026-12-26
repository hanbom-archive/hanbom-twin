"""
Custom 3D Architectural Landmarks of Suwon-si (수원특례시 대표 랜드마크 3D 구현)
placed at their exact real-world GPS-projected meter coordinates relative to Hanbom High School (0,0,0).

Includes:
  - UNESCO World Heritage Suwon Hwaseong Fortress (수원 화성 성곽 여장 + 팔달문·장안문·화서문·창룡문·화홍문·화성행궁·플라잉수원 열기구)
  - Suwon World Cup Stadium 'Big Bird' (수원월드컵경기장 빅버드)
  - Suwon KT Wiz Park Baseball Stadium (수원KT위즈파크)
  - Galleria Gwanggyo & Gyeonggi Provincial Government / Lake Observatory (갤러리아 광교 · 경기도청 · 프라이부르크 전망대)
  - Samsung Digital City R4/R5 High-Tech Research Towers (삼성디지털시티)
  - Suwon Station & AK Plaza Mega Concourse (수원역 복합환승센터)
  - Gwonseon Administrative Town Neighborhood (권선구청 · 수원서부경찰서 · 권선구보건소 · 한국산업인력공단)
  - 16 Suwon Train & Subway Station Canopies & 3D Korean Landmark Beacons
"""
import math
import bpy
from .mesh_utils import MeshBuilder, ensure_collection


def _add_korean_gatehouse(mb: MeshBuilder, cx: float, cy: float, cz: float, yaw_deg: float, scale: float, pal: dict, with_ongseong: bool = True):
    """Build a traditional Joseon-era Suwon Hwaseong Fortress Gate (석축 홍예문 + 옹성 + 2층 단청 누각 + 기와지붕)."""
    ca, sa = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))

    def tr(lx, ly, lz):
        return (cx + (lx * ca - ly * sa) * scale, cy + (lx * sa + ly * ca) * scale, cz + lz * scale)

    def box_loc(x0, y0, z0, x1, y1, z1, mat, top_mat=None):
        tm = top_mat or mat
        p000, p100, p110, p010 = tr(x0, y0, z0), tr(x1, y0, z0), tr(x1, y1, z0), tr(x0, y1, z0)
        p001, p101, p111, p011 = tr(x0, y0, z1), tr(x1, y0, z1), tr(x1, y1, z1), tr(x0, y1, z1)
        mb.add_quad(p000, p010, p110, p100, mat)
        mb.add_quad(p001, p101, p111, p011, tm)
        mb.add_quad(p000, p100, p101, p001, mat)
        mb.add_quad(p100, p110, p111, p101, mat)
        mb.add_quad(p110, p010, p011, p111, mat)
        mb.add_quad(p010, p000, p001, p011, mat)

    # Massive granite fortress base (석축) with central arched passageway (홍예문)
    box_loc(-13.0, -7.5, -1.5, -3.2, 7.5, 6.8, pal["hwaseong_stone"])
    box_loc(3.2, -7.5, -1.5, 13.0, 7.5, 6.8, pal["hwaseong_stone"])
    box_loc(-3.2, -7.5, 4.6, 3.2, 7.5, 6.8, pal["hwaseong_stone"])

    # Semi-circular Ongseong (옹성) barbican rampart in front (+Y)
    if with_ongseong:
        n_seg = 12
        r_in, r_out = 12.0, 14.4
        for i in range(n_seg):
            if i in (5, 6):
                continue  # front opening of ongseong
            a0 = math.pi * i / n_seg
            a1 = math.pi * (i + 1) / n_seg
            q0 = tr(r_in * math.cos(a0), 5.5 + r_in * math.sin(a0), -1.0)
            q1 = tr(r_out * math.cos(a0), 5.5 + r_out * math.sin(a0), -1.0)
            q2 = tr(r_out * math.cos(a1), 5.5 + r_out * math.sin(a1), -1.0)
            q3 = tr(r_in * math.cos(a1), 5.5 + r_in * math.sin(a1), -1.0)
            t0 = (q0[0], q0[1], cz + 6.2 * scale)
            t1 = (q1[0], q1[1], cz + 6.2 * scale)
            t2 = (q2[0], q2[1], cz + 6.2 * scale)
            t3 = (q3[0], q3[1], cz + 6.2 * scale)
            mb.add_quad(t0, t1, t2, t3, pal["hwaseong_stone"])
            mb.add_quad(q1, q2, t2, t1, pal["hwaseong_stone"])
            mb.add_quad(q3, q0, t0, t3, pal["hwaseong_stone"])

    # 1st & 2nd tier Dancheong red wooden columns & pavilions + Sweeping Giwa tiled roofs!
    for lx in (-9.5, -4.8, 0.0, 4.8, 9.5):
        for ly in (-4.5, 4.5):
            box_loc(lx - 0.35, ly - 0.35, 6.8, lx + 0.35, ly + 0.35, 10.6, pal["hanok_dancheong"])
    box_loc(-9.2, -4.2, 7.2, 9.2, 4.2, 10.4, pal["hanok_dancheong"])

    # Lower Giwa Roof Tier (curved eaves)
    e0, e1, r0, r1 = 10.3, 12.2, 12.5, 6.8
    mb.add_quad(tr(-r0, -r1, e0), tr(r0, -r1, e0), tr(9.5, -3.8, e1), tr(-9.5, -3.8, e1), pal["hanok_tile"])
    mb.add_quad(tr(r0, r1, e0), tr(-r0, r1, e0), tr(-9.5, 3.8, e1), tr(9.5, 3.8, e1), pal["hanok_tile"])
    mb.add_quad(tr(-r0, r1, e0), tr(-r0, -r1, e0), tr(-9.5, -3.8, e1), tr(-9.5, 3.8, e1), pal["hanok_tile"])
    mb.add_quad(tr(r0, -r1, e0), tr(r0, r1, e0), tr(9.5, 3.8, e1), tr(9.5, -3.8, e1), pal["hanok_tile"])

    # Upper 2nd Story Pavilion & Hip-and-Gable Giwa Roof (팔작지붕)
    box_loc(-7.8, -3.2, 12.0, 7.8, 3.2, 14.8, pal["hanok_dancheong"])
    mb.add_quad(tr(-10.6, -5.4, 14.5), tr(10.6, -5.4, 14.5), tr(6.2, 0.0, 17.6), tr(-6.2, 0.0, 17.6), pal["hanok_tile"])
    mb.add_quad(tr(10.6, 5.4, 14.5), tr(-10.6, 5.4, 14.5), tr(-6.2, 0.0, 17.6), tr(6.2, 0.0, 17.6), pal["hanok_tile"])
    mb.add_quad(tr(-10.6, 5.4, 14.5), tr(-10.6, -5.4, 14.5), tr(-6.2, 0.0, 17.6), tr(-6.2, 0.0, 17.6), pal["hanok_tile"])
    mb.add_quad(tr(10.6, -5.4, 14.5), tr(10.6, 5.4, 14.5), tr(6.2, 0.0, 17.6), tr(6.2, 0.0, 17.6), pal["hanok_tile"])


def add_world_3d_sign(name: str, text: str, col, x: float, y: float, z: float, size: float, mat, font_path="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"):
    curve = bpy.data.curves.new(name=f"{name}_Curve", type="FONT")
    curve.body = text
    curve.size = size
    curve.extrude = size * 0.08
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    try:
        import os
        if os.path.exists(font_path):
            curve.font = bpy.data.fonts.load(font_path, check_existing=True)
    except Exception:
        pass
    if mat:
        curve.materials.append(mat)
    obj = bpy.data.objects.new(name, curve)
    obj.location = (x, y, z)
    obj.rotation_euler = (0.5 * math.pi, 0.0, 0.0)
    col.objects.link(obj)
    return obj


def build_suwon_landmarks(pal: dict, fortress_walls_gis: list, stations_gis: list, dem_sampler_fn, root_col=None):
    """Build custom 3D Suwon landmarks into collections."""
    if root_col is None:
        root_col = ensure_collection("03_Suwon_Landmarks")

    mb = MeshBuilder("SW_Hero_Landmarks_Mesh", use_campus_uv=False)

    # 1. UNESCO World Heritage Suwon Hwaseong Fortress Walls (수원 화성 성곽)
    # Connect real OSM fortress wall polylines + complete historic Paldalsan-Janganmun-Changnyongmun-Paldalmun circuit!
    for fw in fortress_walls_gis:
        pts = fw.get("pts")
        if pts and len(pts) >= 2:
            for i in range(len(pts) - 1):
                x0, y0, z0 = pts[i]
                x1, y1, z1 = pts[i + 1]
                dx, dy = x1 - x0, y1 - y0
                L = math.hypot(dx, dy)
                if L < 0.5:
                    continue
                nx, ny = -dy / L * 1.8, dx / L * 1.8
                b0, b1, b2, b3 = (x0 - nx, y0 - ny, z0 - 1.5), (x0 + nx, y0 + ny, z0 - 1.5), (x1 + nx, y1 + ny, z1 - 1.5), (x1 - nx, y1 - ny, z1 - 1.5)
                t0, t1, t2, t3 = (x0 - nx, y0 - ny, z0 + 5.8), (x0 + nx, y0 + ny, z0 + 5.8), (x1 + nx, y1 + ny, z1 + 5.8), (x1 - nx, y1 - ny, z1 + 5.8)
                mb.add_quad(t0, t1, t2, t3, pal["hwaseong_stone"])
                mb.add_quad(b0, b3, t3, t0, pal["hwaseong_stone"])
                mb.add_quad(b1, t1, t2, b2, pal["hwaseong_stone"])

    # Complete continuous 5.7km Hwaseong Fortress Ring connecting the exact historic bastions around Haenggung!
    hwaseong_ring_xy = [
        (4082.0, 2075.0),  # Paldalmun (팔달문 - South Gate)
        (3760.0, 2190.0),  # Paldalsan South slope
        (3565.0, 2495.0),  # Seojangdae (서장대 - West Command Post on Paldalsan peak!)
        (3490.0, 2860.0),  # Hwaseomun (화서문 - West Gate)
        (3810.0, 3230.0),
        (4175.0, 3335.0),  # Janganmun (장안문 - North Gate)
        (4281.0, 3144.0),  # Hwahongmun (화홍문 & 방화수류정)
        (4768.0, 3220.0),  # Yeonmudae (연무대)
        (4985.0, 2945.0),  # Changnyongmun (창룡문 - East Gate)
        (4760.0, 2420.0),
        (4340.0, 2130.0),
        (4082.0, 2075.0),
    ]
    for i in range(len(hwaseong_ring_xy) - 1):
        ax, ay = hwaseong_ring_xy[i]
        bx, by = hwaseong_ring_xy[i + 1]
        seg_len = math.hypot(bx - ax, by - ay)
        steps = max(2, int(seg_len / 45.0))
        for s in range(steps):
            t0, t1 = s / steps, (s + 1) / steps
            x0, y0 = ax + (bx - ax) * t0, ay + (by - ay) * t0
            x1, y1 = ax + (bx - ax) * t1, ay + (by - ay) * t1
            z0 = dem_sampler_fn(x0, y0)
            z1 = dem_sampler_fn(x1, y1)
            dx, dy = x1 - x0, y1 - y0
            L = max(0.1, math.hypot(dx, dy))
            nx, ny = -dy / L * 2.1, dx / L * 2.1
            mb.add_quad((x0 - nx, y0 - ny, z0 + 5.6), (x0 + nx, y0 + ny, z0 + 5.6), (x1 + nx, y1 + ny, z1 + 5.6), (x1 - nx, y1 - ny, z1 + 5.6), pal["hwaseong_stone"])
            mb.add_quad((x0 - nx, y0 - ny, z0 - 2.0), (x1 - nx, y1 - ny, z1 - 2.0), (x1 - nx, y1 - ny, z1 + 5.6), (x0 - nx, y0 - ny, z0 + 5.6), pal["hwaseong_stone"])
            mb.add_quad((x0 + nx, y0 + ny, z0 - 2.0), (x0 + nx, y0 + ny, z0 + 5.6), (x1 + nx, y1 + ny, z1 + 5.6), (x1 + nx, y1 + ny, z1 - 2.0), pal["hwaseong_stone"])
            # Crenellations (여장) along outer top edge
            xm, ym, zm = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
            mb.add_box(xm - 1.2, ym - 1.2, zm + 5.6, xm + 1.2, ym + 1.2, zm + 6.9, pal["hwaseong_stone"])

    # Four Great Gates of Suwon Hwaseong + Hwahongmun + Seojangdae + Hwaseong Haenggung Palace!
    gates = [
        ("팔달문 (Paldalmun)", 4082.0, 2075.0, 180.0, 1.35, True),
        ("장안문 (Janganmun)", 4175.0, 3335.0, 0.0, 1.40, True),
        ("화서문 (Hwaseomun)", 3490.0, 2860.0, 90.0, 1.05, True),
        ("창룡문 (Changnyongmun)", 4985.0, 2945.0, -90.0, 1.15, True),
        ("화홍문·방화수류정", 4281.0, 3144.0, 15.0, 0.95, False),
        ("서장대 (Seojangdae)", 3565.0, 2495.0, -30.0, 0.85, False),
    ]
    for gname, gx, gy, gyaw, gsc, gong in gates:
        gz = dem_sampler_fn(gx, gy)
        _add_korean_gatehouse(mb, gx, gy, gz, gyaw, gsc, pal, with_ongseong=gong)
        add_world_3d_sign(f"Sign_{gname[:3]}", gname, root_col, gx, gy, gz + 26.0 * gsc, 9.0, pal["gold_emblem"])

    # Hwaseong Haenggung Royal Palace Courtyard Complex (화성행궁: 3936, 2513)
    hx, hy = 3936.0, 2513.0
    hz = dem_sampler_fn(hx, hy)
    mb.add_box(hx - 75, hy - 95, hz - 1.0, hx + 75, hy + 95, hz + 0.3, pal["sand_pitch"])
    _add_korean_gatehouse(mb, hx + 68, hy, hz, -90.0, 0.80, pal, with_ongseong=False)  # Sinpungnu Main Gate
    for hall_x, hall_y, hw_s in ((hx, hy, 1.0), (hx - 28, hy, 0.85), (hx, hy + 38, 0.75), (hx, hy - 38, 0.75)):
        _add_korean_gatehouse(mb, hall_x, hall_y, hz - 4.0, -90.0, hw_s, pal, with_ongseong=False)
    add_world_3d_sign("Sign_Haenggung", "화성행궁", root_col, hx, hy, hz + 22.0, 10.0, pal["gold_emblem"])

    # Flying Suwon Helium Sightseeing Balloon (플라잉수원 열기구 floating 135m above Changnyongmun!)
    bx, by = 5060.0, 2880.0
    bz = dem_sampler_fn(bx, by) + 135.0
    mb.add_cylinder_z(bx, by, bz - 11.0, bz + 11.0, 11.5, 20, pal["balloon_yellow"])
    mb.add_cylinder_z(bx, by, bz - 14.5, bz - 11.0, 7.2, 16, pal["balloon_yellow"])
    mb.add_cylinder_z(bx, by, bz + 11.0, bz + 14.5, 7.2, 16, pal["balloon_yellow"])
    mb.add_cylinder_z(bx, by, bz - 22.0, bz - 18.5, 3.2, 12, pal["metal_panel_navy"])  # Gondola basket

    # 2. Suwon World Cup Stadium "Big Bird" (수원월드컵경기장 빅버드: 6160, 2970)
    wx, wy = 6160.0, 2970.0
    wz = dem_sampler_fn(wx, wy)
    # Oval stadium bowl + green World Cup pitch + signature Big Bird wing roof trusses + 4 light towers!
    n_oval = 32
    for i in range(n_oval):
        a0 = 2 * math.pi * i / n_oval
        a1 = 2 * math.pi * (i + 1) / n_oval
        rx_o, ry_o = 145.0, 115.0
        rx_i, ry_i = 82.0, 58.0
        p0 = (wx + rx_o * math.cos(a0), wy + ry_o * math.sin(a0), wz - 2.0)
        p1 = (wx + rx_o * math.cos(a1), wy + ry_o * math.sin(a1), wz - 2.0)
        t0 = (wx + rx_o * math.cos(a0), wy + ry_o * math.sin(a0), wz + 28.0)
        t1 = (wx + rx_o * math.cos(a1), wy + ry_o * math.sin(a1), wz + 28.0)
        in0 = (wx + rx_i * math.cos(a0), wy + ry_i * math.sin(a0), wz + 3.0)
        in1 = (wx + rx_i * math.cos(a1), wy + ry_i * math.sin(a1), wz + 3.0)
        mb.add_quad(p0, p1, t1, t0, pal["concrete_light"])
        mb.add_quad(in0, t0, t1, in1, pal["court_blue"])
        # Big Bird Wing Roof Canopy on West & East grandstands
        if abs(math.cos(a0)) > 0.32:
            rf0 = (wx + (rx_i - 14) * math.cos(a0), wy + (ry_i - 10) * math.sin(a0), wz + 39.0)
            rf1 = (wx + (rx_i - 14) * math.cos(a1), wy + (ry_i - 10) * math.sin(a1), wz + 39.0)
            mb.add_quad(t0, t1, rf1, rf0, pal["stadium_roof"])
    mb.add_box(wx - 56, wy - 38, wz - 0.5, wx + 56, wy + 38, wz + 0.5, pal["turf_field"])
    add_world_3d_sign("Sign_BigBird", "수원월드컵경기장 (빅버드)", root_col, wx, wy, wz + 52.0, 14.0, pal["plastic_white"])

    # 3. Suwon KT Wiz Park Baseball Stadium (수원KT위즈파크: 3560, 4620)
    kx, ky = 3560.0, 4620.0
    kz = dem_sampler_fn(kx, ky)
    mb.add_cylinder_z(kx, ky, kz - 1.5, kz + 21.0, 88.0, 24, pal["concrete_dark"])
    mb.add_cylinder_z(kx, ky, kz + 0.2, kz + 1.2, 66.0, 24, pal["turf_field"])
    mb.add_cylinder_z(kx, ky - 22.0, kz + 1.2, kz + 1.4, 28.0, 16, pal["sand_pitch"])
    for l_ang in (35, 145, 225, 315):
        lx = kx + 92.0 * math.cos(math.radians(l_ang))
        ly = ky + 92.0 * math.sin(math.radians(l_ang))
        mb.add_cylinder_z(lx, ly, kz, kz + 44.0, 1.4, 8, pal["metal_panel_silver"])
        mb.add_box(lx - 6.0, ly - 1.5, kz + 42.0, lx + 6.0, ly + 1.5, kz + 47.0, pal["headlight"])
    add_world_3d_sign("Sign_KTWiz", "수원KT위즈파크", root_col, kx, ky, kz + 48.0, 13.0, pal["taillight"])

    # 4. Galleria Gwanggyo, Gyeonggi Provincial Government & Gwanggyo Lake Park (광교신도시: 8150, 2850)
    gx_g, gy_g = 7960.0, 2780.0
    gz_g = dem_sampler_fn(gx_g, gy_g)
    # Galleria Gwanggyo faceted stone cube + glowing spiral glass loop!
    mb.add_box(gx_g - 38, gy_g - 38, gz_g - 2.0, gx_g + 38, gy_g + 38, gz_g + 56.0, pal["granite_base"])
    for sp_i in range(6):
        sz0 = gz_g + 6.0 + sp_i * 7.8
        mb.add_box(gx_g - 40, gy_g - 40, sz0, gx_g + 40, gy_g + 40, sz0 + 3.6, pal["glass_curtain"])
    # Gyeonggi Provincial Government Twin Glass Towers (경기도청 신청사)
    mb.add_box(gx_g - 260, gy_g + 240, gz_g - 2.0, gx_g - 175, gy_g + 305, gz_g + 108.0, pal["comm_glass_tower"])
    mb.add_box(gx_g - 155, gy_g + 240, gz_g - 2.0, gx_g - 95, gy_g + 295, gz_g + 84.0, pal["comm_glass_tower"])
    # Freiburg Observatory Tower at Gwanggyo Lake Park (광교호수공원 전망대)
    mb.add_cylinder_z(8620.0, 3150.0, dem_sampler_fn(8620.0, 3150.0), dem_sampler_fn(8620.0, 3150.0) + 36.0, 9.5, 16, pal["birch_plywood"])
    add_world_3d_sign("Sign_Gwanggyo", "광교호수공원 · 경기도청", root_col, 8150.0, 2950.0, gz_g + 122.0, 15.0, pal["screen_code"])

    # 5. Samsung Digital City R3/R4/R5 High-Rise R&D Complex (삼성디지털시티 영통 매탄동: 7450, -250)
    sx, sy = 7450.0, -250.0
    sz = dem_sampler_fn(sx, sy)
    for ti, (tx_off, ty_off, th) in enumerate([(-110, 0, 148.0), (0, 0, 166.0), (120, 45, 154.0), (60, -110, 138.0)]):
        mb.add_box(sx + tx_off - 32, sy + ty_off - 24, sz - 2.0, sx + tx_off + 32, sy + ty_off + 24, sz + th, pal["comm_glass_tower"])
        mb.add_box(sx + tx_off - 22, sy + ty_off - 16, sz + th, sx + tx_off + 22, sy + ty_off + 16, sz + th + 8.0, pal["metal_panel_silver"])
    add_world_3d_sign("Sign_Samsung", "삼성디지털시티", root_col, sx, sy, sz + 185.0, 15.0, pal["screen_code"])

    # 6. Suwon Station & AK Plaza Mega Transfer Center (수원역: 2740, 740)
    stx, sty = 2740.0, 740.0
    stz = dem_sampler_fn(stx, sty)
    mb.add_box(stx - 65, sty - 135, stz - 2.0, stx + 65, sty + 135, stz + 36.0, pal["comm_glass_tower"], top_mat=pal["stadium_roof"])
    mb.add_cylinder_z(stx, sty, stz + 36.0, stz + 44.0, 48.0, 20, pal["stadium_roof"])
    add_world_3d_sign("Sign_SuwonStation", "수원역 (Suwon Station)", root_col, stx, sty, stz + 58.0, 14.0, pal["gold_emblem"])

    # 7. Immediate Neighborhood 3D Labels in Gwonseon Administrative Town (right around Hanbom High School!)
    neighborhood_labels = [
        ("한봄고등학교 (HANBOM HIGH SCHOOL)", 4.6, 20.0, 32.0, 7.5, pal["gold_emblem"]),
        ("권선구청", 239.0, -173.0, 28.0, 6.0, pal["plastic_white"]),
        ("권선구보건소", 162.0, -49.0, 24.0, 4.8, pal["plastic_white"]),
        ("서수원우체국", 57.0, -124.0, 24.0, 4.8, pal["plastic_white"]),
        ("한국산업인력공단", -59.0, -108.0, 22.0, 4.5, pal["plastic_white"]),
        ("황구지천", -115.0, 65.0, 12.0, 5.5, pal["screen_code"]),
    ]
    for nl_txt, nx, ny, nz_rel, nsz, nmat in neighborhood_labels:
        add_world_3d_sign(f"Sign_Local_{nl_txt[:4]}", nl_txt, root_col, nx, ny, dem_sampler_fn(nx, ny) + nz_rel, nsz, nmat)

    # 8. All 16 Real Suwon Rail/Subway Stations Canopies & Signs
    seen_st = set()
    for st in stations_gis:
        sname = st["name"]
        if sname in seen_st or sname == "수원":
            continue
        seen_st.add(sname)
        sx_i, sy_i, sz_i = st["x"], st["y"], st["z"]
        mb.add_box(sx_i - 16, sy_i - 8, sz_i, sx_i + 16, sy_i + 8, sz_i + 7.5, pal["glass_curtain"], top_mat=pal["metal_panel_navy"])
        add_world_3d_sign(f"Sign_St_{sname}", f"{sname}역", root_col, sx_i, sy_i, sz_i + 16.0, 6.5, pal["line_yellow"])

    mb.build_object(root_col)
