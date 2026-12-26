"""
High-speed Blender 4.0 Mesh & Architectural Geometry Kernel.
Accumulates multi-material geometry buffers (vertices, faces, material indices) in pure Python/bmesh
so complex multi-story interiors with thousands of doorways, windows, stairs, and rooms build in seconds.
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

# Exact satellite-verified Campus Coordinate Frame for Hanbom High School
# Origin = midpoint of Main Building 74.08m South Facade: (4.595, 19.875, 0.0)
# Azimuth = +9.957 degrees CCW from East (+X)
CAMPUS_ORIGIN_X = 4.595
CAMPUS_ORIGIN_Y = 19.875
CAMPUS_AZIMUTH_RAD = math.radians(9.957)
COS_A = math.cos(CAMPUS_AZIMUTH_RAD)
SIN_A = math.sin(CAMPUS_AZIMUTH_RAD)


def uv_to_xy(u: float, v: float):
    """Convert campus-aligned (u, v) meters to Suwon world (x, y) meters."""
    x = CAMPUS_ORIGIN_X + u * COS_A - v * SIN_A
    y = CAMPUS_ORIGIN_Y + u * SIN_A + v * COS_A
    return x, y


def uvz_to_xyz(u: float, v: float, z: float):
    x = CAMPUS_ORIGIN_X + u * COS_A - v * SIN_A
    y = CAMPUS_ORIGIN_Y + u * SIN_A + v * COS_A
    return (x, y, z)


def ensure_collection(name: str, parent=None):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


class MeshBuilder:
    """
    Fast multi-material mesh accumulator. Can operate either in local coordinates (for reusable
    instanced furniture/vehicle assets) or directly in Campus (u, v, z) -> World (x, y, z) coordinates.
    """

    def __init__(self, name: str, use_campus_uv: bool = False):
        self.name = name
        self.use_campus_uv = use_campus_uv
        self.verts = []
        self.faces = []
        self.face_mats = []
        self.materials = []
        self._mat_index = {}

    def _pt(self, a: float, b: float, c: float):
        if self.use_campus_uv:
            return uvz_to_xyz(a, b, c)
        return (a, b, c)

    def mat_idx(self, mat) -> int:
        if mat is None:
            return 0
        mname = mat.name
        if mname not in self._mat_index:
            self._mat_index[mname] = len(self.materials)
            self.materials.append(mat)
        return self._mat_index[mname]

    def add_quad(self, p0, p1, p2, p3, mat):
        mi = self.mat_idx(mat)
        base = len(self.verts)
        self.verts.extend([self._pt(*p0), self._pt(*p1), self._pt(*p2), self._pt(*p3)])
        self.faces.append((base, base + 1, base + 2, base + 3))
        self.face_mats.append(mi)

    def add_ngon(self, pts_3d, mat, flip: bool = False):
        if len(pts_3d) < 3:
            return
        mi = self.mat_idx(mat)
        base = len(self.verts)
        for p in pts_3d:
            self.verts.append(self._pt(*p))
        idxs = list(range(base, base + len(pts_3d)))
        if flip:
            idxs.reverse()
        self.faces.append(tuple(idxs))
        self.face_mats.append(mi)

    def add_box(self, u0: float, v0: float, z0: float, u1: float, v1: float, z1: float, mat, top_mat=None, side_mat=None):
        if u0 > u1:
            u0, u1 = u1, u0
        if v0 > v1:
            v0, v1 = v1, v0
        if z0 > z1:
            z0, z1 = z1, z0
        if (u1 - u0) < 1e-5 or (v1 - v0) < 1e-5 or (z1 - z0) < 1e-5:
            return

        tm = top_mat or mat
        sm = side_mat or mat
        b000 = (u0, v0, z0)
        b100 = (u1, v0, z0)
        b110 = (u1, v1, z0)
        b010 = (u0, v1, z0)
        t001 = (u0, v0, z1)
        t101 = (u1, v0, z1)
        t111 = (u1, v1, z1)
        t011 = (u0, v1, z1)

        self.add_quad(b000, b010, b110, b100, mat)   # bottom
        self.add_quad(t001, t101, t111, t011, tm)    # top
        self.add_quad(b000, b100, t101, t001, sm)    # south (-v)
        self.add_quad(b100, b110, t111, t101, sm)    # east (+u)
        self.add_quad(b110, b010, t011, t111, sm)    # north (+v)
        self.add_quad(b010, b000, t001, t011, sm)    # west (-u)

    def add_oriented_prism(self, pts_2d, z0: float, z1: float, wall_mat, top_mat=None, bot_mat=None):
        """Extrude an arbitrary CCW 2D polygon [(u,v), ...] from z0 to z1."""
        ring = list(pts_2d)
        if len(ring) >= 2 and math.hypot(ring[0][0] - ring[-1][0], ring[0][1] - ring[-1][1]) < 1e-4:
            ring.pop()
        if len(ring) < 3:
            return
        # Ensure CCW winding
        area2 = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
        if area2 < 0:
            ring.reverse()

        tm = top_mat or wall_mat
        bm = bot_mat or wall_mat
        n = len(ring)
        bot_pts = [(u, v, z0) for u, v in ring]
        top_pts = [(u, v, z1) for u, v in ring]
        self.add_ngon(bot_pts, bm, flip=True)
        self.add_ngon(top_pts, tm, flip=False)
        for i in range(n):
            j = (i + 1) % n
            self.add_quad(bot_pts[i], bot_pts[j], top_pts[j], top_pts[i], wall_mat)

    def add_cylinder_z(self, uc: float, vc: float, z0: float, z1: float, radius: float, segments: int, mat):
        pts = [
            (uc + radius * math.cos(2 * math.pi * i / segments), vc + radius * math.sin(2 * math.pi * i / segments))
            for i in range(segments)
        ]
        self.add_oriented_prism(pts, z0, z1, mat)

    def add_slotted_slab(self, u0: float, v0: float, u1: float, v1: float, z0: float, z1: float, cutouts, bot_mat, top_mat, edge_mat=None):
        """
        Build a rectangular floor slab [u0..u1, v0..v1, z0..z1] with exact rectangular cutouts
        [(cu0, cv0, cu1, cv1), ...] punched cleanly through it (for walkable stairwells & shafts!).
        Splits along cutout U and V boundaries into exact non-overlapping sub-boxes.
        """
        us = sorted(set([u0, u1] + [max(u0, min(u1, c[0])) for c in cutouts] + [max(u0, min(u1, c[2])) for c in cutouts]))
        vs = sorted(set([v0, v1] + [max(v0, min(v1, c[1])) for c in cutouts] + [max(v0, min(v1, c[3])) for c in cutouts]))
        em = edge_mat or bot_mat
        for iu in range(len(us) - 1):
            ua, ub = us[iu], us[iu + 1]
            if ub - ua < 1e-4:
                continue
            um = 0.5 * (ua + ub)
            for iv in range(len(vs) - 1):
                va, vb = vs[iv], vs[iv + 1]
                if vb - va < 1e-4:
                    continue
                vm = 0.5 * (va + vb)
                inside_hole = any((c[0] - 1e-4 <= um <= c[2] + 1e-4) and (c[1] - 1e-4 <= vm <= c[3] + 1e-4) for c in cutouts)
                if not inside_hole:
                    self.add_box(ua, va, z0, ub, vb, z1, bot_mat, top_mat=top_mat, side_mat=em)

    def add_wall_u(
        self,
        u0: float,
        u1: float,
        v_center: float,
        z0: float,
        z1: float,
        thickness: float,
        wall_mat,
        openings=None,
        frame_mat=None,
        glass_mat=None,
        door_mat=None,
    ):
        """
        Build a wall running along U from u0 to u1 at v_center with real 3D punched openings!
        openings: list of (op_u0, op_u1, op_z0, op_z1, kind)
          kind in {'open', 'door_open', 'door_ajar', 'window', 'sliding_window'}
        """
        if u0 > u1:
            u0, u1 = u1, u0
        va, vb = v_center - 0.5 * thickness, v_center + 0.5 * thickness
        if not openings:
            self.add_box(u0, va, z0, u1, vb, z1, wall_mat)
            return

        ops = sorted(openings, key=lambda x: x[0])
        cur_u = u0
        fm = frame_mat or wall_mat
        dm = door_mat or fm

        for op_u0, op_u1, op_z0, op_z1, kind in ops:
            op_u0 = max(u0, op_u0)
            op_u1 = min(u1, op_u1)
            if op_u1 - op_u0 < 0.05:
                continue
            if op_u0 > cur_u + 1e-3:
                self.add_box(cur_u, va, z0, op_u0, vb, z1, wall_mat)
            # Sill below opening
            if op_z0 > z0 + 1e-3:
                self.add_box(op_u0, va, z0, op_u1, vb, op_z0, wall_mat)
            # Header above opening
            if z1 > op_z1 + 1e-3:
                self.add_box(op_u0, va, op_z1, op_u1, vb, z1, wall_mat)

            # Frame & glazing / door leaf
            ft = 0.055
            if kind in ("window", "sliding_window") and glass_mat is not None:
                self.add_box(op_u0, va - 0.01, op_z0, op_u1, vb + 0.01, op_z0 + ft, fm)
                self.add_box(op_u0, va - 0.01, op_z1 - ft, op_u1, vb + 0.01, op_z1, fm)
                self.add_box(op_u0, va - 0.01, op_z0, op_u0 + ft, vb + 0.01, op_z1, fm)
                self.add_box(op_u1 - ft, va - 0.01, op_z0, op_u1, vb + 0.01, op_z1, fm)
                # Center mullion(s)
                w_span = op_u1 - op_u0
                n_panes = max(1, int(round(w_span / 1.15)))
                for ip in range(1, n_panes):
                    mu = op_u0 + w_span * ip / n_panes
                    self.add_box(mu - 0.02, va, op_z0 + ft, mu + 0.02, vb, op_z1 - ft, fm)
                self.add_box(op_u0 + ft, v_center - 0.012, op_z0 + ft, op_u1 - ft, v_center + 0.012, op_z1 - ft, glass_mat)

            elif kind in ("door_open", "door_ajar"):
                # Jambs & header frame
                self.add_box(op_u0, va - 0.01, op_z0, op_u0 + ft, vb + 0.01, op_z1, fm)
                self.add_box(op_u1 - ft, va - 0.01, op_z0, op_u1, vb + 0.01, op_z1, fm)
                self.add_box(op_u0, va - 0.01, op_z1 - ft, op_u1, vb + 0.01, op_z1, fm)
                dw = (op_u1 - op_u0) - 2 * ft
                if kind == "door_open":
                    # Sliding Korean classroom door slid open beside wall so doorway is 100% walkable!
                    self.add_box(op_u1, vb + 0.005, op_z0 + 0.01, op_u1 + dw * 0.92, vb + 0.045, op_z1 - ft, dm)
                    if glass_mat is not None:
                        self.add_box(op_u1 + dw * 0.25, vb + 0.002, op_z0 + 1.15, op_u1 + dw * 0.70, vb + 0.048, op_z1 - 0.25, glass_mat)
                else:
                    # Swung open 85 degrees into room (-v or +v) so doorway remains clear & realistic
                    self.add_box(op_u0 + ft, vb, op_z0 + 0.01, op_u0 + ft + 0.045, vb + dw * 0.88, op_z1 - ft, dm)

            cur_u = op_u1

        if u1 > cur_u + 1e-3:
            self.add_box(cur_u, va, z0, u1, vb, z1, wall_mat)

    def add_wall_v(
        self,
        u_center: float,
        v0: float,
        v1: float,
        z0: float,
        z1: float,
        thickness: float,
        wall_mat,
        openings=None,
        frame_mat=None,
        glass_mat=None,
        door_mat=None,
    ):
        """Build a wall running along V from v0 to v1 at u_center with real 3D punched openings!"""
        if v0 > v1:
            v0, v1 = v1, v0
        ua, ub = u_center - 0.5 * thickness, u_center + 0.5 * thickness
        if not openings:
            self.add_box(ua, v0, z0, ub, v1, z1, wall_mat)
            return

        ops = sorted(openings, key=lambda x: x[0])
        cur_v = v0
        fm = frame_mat or wall_mat
        dm = door_mat or fm

        for op_v0, op_v1, op_z0, op_z1, kind in ops:
            op_v0 = max(v0, op_v0)
            op_v1 = min(v1, op_v1)
            if op_v1 - op_v0 < 0.05:
                continue
            if op_v0 > cur_v + 1e-3:
                self.add_box(ua, cur_v, z0, ub, op_v0, z1, wall_mat)
            if op_z0 > z0 + 1e-3:
                self.add_box(ua, op_v0, z0, ub, op_v1, op_z0, wall_mat)
            if z1 > op_z1 + 1e-3:
                self.add_box(ua, op_v0, op_z1, ub, op_v1, z1, wall_mat)

            ft = 0.055
            if kind in ("window", "sliding_window") and glass_mat is not None:
                self.add_box(ua - 0.01, op_v0, op_z0, ub + 0.01, op_v1, op_z0 + ft, fm)
                self.add_box(ua - 0.01, op_v0, op_z1 - ft, ub + 0.01, op_v1, op_z1, fm)
                self.add_box(ua - 0.01, op_v0, op_z0, ub + 0.01, op_v0 + ft, op_z1, fm)
                self.add_box(ua - 0.01, op_v1 - ft, op_z0, ub + 0.01, op_v1, op_z1, fm)
                w_span = op_v1 - op_v0
                n_panes = max(1, int(round(w_span / 1.15)))
                for ip in range(1, n_panes):
                    mv = op_v0 + w_span * ip / n_panes
                    self.add_box(ua, mv - 0.02, op_z0 + ft, ub, mv + 0.02, op_z1 - ft, fm)
                self.add_box(u_center - 0.012, op_v0 + ft, op_z0 + ft, u_center + 0.012, op_v1 - ft, op_z1 - ft, glass_mat)

            elif kind in ("door_open", "door_ajar"):
                self.add_box(ua - 0.01, op_v0, op_z0, ub + 0.01, op_v0 + ft, op_z1, fm)
                self.add_box(ua - 0.01, op_v1 - ft, op_z0, ub + 0.01, op_v1, op_z1, fm)
                self.add_box(ua - 0.01, op_v0, op_z1 - ft, ub + 0.01, op_v1, op_z1, fm)
                dw = (op_v1 - op_v0) - 2 * ft
                self.add_box(ub, op_v0 + ft, op_z0 + 0.01, ub + dw * 0.85, op_v0 + ft + 0.045, op_z1 - ft, dm)

            cur_v = op_v1

        if v1 > cur_v + 1e-3:
            self.add_box(ua, cur_v, z0, ub, v1, z1, wall_mat)

    def add_stair_flight(self, u0: float, u1: float, v_start: float, v_end: float, z_start: float, z_end: float, n_steps: int, step_mat, rail_mat):
        """Build a walkable 3D stair flight along V with treads, risers, stringer, and steel handrails."""
        dv = (v_end - v_start) / n_steps
        dz = (z_end - z_start) / n_steps
        for i in range(n_steps):
            va = v_start + i * dv
            vb = v_start + (i + 1) * dv
            za = z_start + i * dz
            zb = z_start + (i + 1) * dz
            self.add_box(u0, min(va, vb), za, u1, max(va, vb), zb, step_mat)
        # Handrail posts & sloped top rail
        for side_u in (u0 + 0.06, u1 - 0.06):
            for post_i in (0, n_steps // 2, n_steps - 1):
                vp = v_start + (post_i + 0.5) * dv
                zp = z_start + (post_i + 1) * dz
                self.add_box(side_u - 0.02, vp - 0.02, zp, side_u + 0.02, vp + 0.02, zp + 0.92, rail_mat)
            # Sloped top rail quad prism
            p_a0 = (side_u - 0.025, v_start, z_start + dz + 0.90)
            p_a1 = (side_u + 0.025, v_start, z_start + dz + 0.90)
            p_b1 = (side_u + 0.025, v_end, z_end + 0.90)
            p_b0 = (side_u - 0.025, v_end, z_end + 0.90)
            self.add_quad(p_a0, p_a1, p_b1, p_b0, rail_mat)
            self.add_quad(
                (p_a0[0], p_a0[1], p_a0[2] + 0.045),
                (p_b0[0], p_b0[1], p_b0[2] + 0.045),
                (p_b1[0], p_b1[1], p_b1[2] + 0.045),
                (p_a1[0], p_a1[1], p_a1[2] + 0.045),
                rail_mat,
            )

    def build_mesh_data(self) -> bpy.types.Mesh:
        mesh = bpy.data.meshes.new(self.name)
        if not self.verts:
            return mesh
        mesh.from_pydata(self.verts, [], self.faces)
        for mat in self.materials:
            mesh.materials.append(mat)
        if self.face_mats and len(mesh.polygons) == len(self.face_mats):
            mesh.polygons.foreach_set("material_index", self.face_mats)

        # Fix any concave n-gons safely via bmesh triangulation ONLY on >4-vert polygons
        has_ngon = any(len(f) > 4 for f in self.faces)
        if has_ngon:
            bm = bmesh.new()
            bm.from_mesh(mesh)
            ngons = [f for f in bm.faces if len(f.verts) > 4]
            if ngons:
                bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="EAR_CLIP")
            bm.normal_update()
            bm.to_mesh(mesh)
            bm.free()
        else:
            mesh.update()
        return mesh

    def build_object(self, collection, location=(0.0, 0.0, 0.0), rotation_z: float = 0.0) -> bpy.types.Object:
        mesh = self.build_mesh_data()
        obj = bpy.data.objects.new(self.name, mesh)
        obj.location = location
        if rotation_z != 0.0:
            obj.rotation_euler = (0.0, 0.0, rotation_z)
        collection.objects.link(obj)
        return obj


def instance_campus_object(name: str, mesh_data: bpy.types.Mesh, collection, u: float, v: float, z: float, yaw_local_deg: float = 0.0, scale=(1.0, 1.0, 1.0)):
    """Place a shared-mesh object at Campus coordinates (u, v, z) rotated into the Campus frame."""
    x, y = uv_to_xy(u, v)
    obj = bpy.data.objects.new(name, mesh_data)
    obj.location = (x, y, z)
    obj.rotation_euler = (0.0, 0.0, CAMPUS_AZIMUTH_RAD + math.radians(yaw_local_deg))
    obj.scale = scale
    collection.objects.link(obj)
    return obj


def add_3d_text_campus(
    name: str,
    text: str,
    collection,
    u: float,
    v: float,
    z: float,
    size: float,
    extrude: float,
    mat,
    facing: str = "south",
    font_path: str = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
):
    """Create crisp extruded 3D Korean/English architectural signage in Blender using Noto Sans CJK."""
    curve = bpy.data.curves.new(name=f"{name}_Curve", type="FONT")
    curve.body = text
    curve.size = size
    curve.extrude = extrude
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    try:
        import os
        if os.path.exists(font_path):
            curve.font = bpy.data.fonts.load(font_path, check_existing=True)
    except Exception:
        pass
    if mat is not None:
        curve.materials.append(mat)

    obj = bpy.data.objects.new(name, curve)
    x, y = uv_to_xy(u, v)
    obj.location = (x, y, z)

    # Orient upright facing requested campus direction
    if facing == "south":       # readable looking North (+V) at South facade
        yaw = CAMPUS_AZIMUTH_RAD
    elif facing == "north":     # readable looking South (-V) at North facade
        yaw = CAMPUS_AZIMUTH_RAD + math.pi
    elif facing == "east":      # readable looking West (-U) at East facade
        yaw = CAMPUS_AZIMUTH_RAD + 0.5 * math.pi
    elif facing == "west":      # readable looking East (+U) at West facade
        yaw = CAMPUS_AZIMUTH_RAD - 0.5 * math.pi
    else:
        yaw = CAMPUS_AZIMUTH_RAD

    obj.rotation_euler = (0.5 * math.pi, 0.0, yaw)
    collection.objects.link(obj)
    return obj
