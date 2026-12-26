"""
Blender 4.0 PBR Procedural Material Library for Hanbom High School & Suwon-si Open World.
Designed to render richly in Cycles / EEVEE AND export cleanly to glTF 2.0 (.glb).
"""
import bpy


def _set_input(node, names, value):
    for name in names:
        if name in node.inputs:
            node.inputs[name].default_value = value
            return


def get_or_create_pbr(
    name: str,
    base_color=(0.8, 0.8, 0.8, 1.0),
    roughness: float = 0.5,
    metallic: float = 0.0,
    alpha: float = 1.0,
    transmission: float = 0.0,
    emission_color=None,
    emission_strength: float = 0.0,
    noise_scale: float = 0.0,
    noise_bump: float = 0.0,
    brick_mortar: bool = False,
):
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (base_color[0], base_color[1], base_color[2], alpha)

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (420, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    rgba = (base_color[0], base_color[1], base_color[2], 1.0)
    _set_input(bsdf, ["Base Color"], rgba)
    _set_input(bsdf, ["Roughness"], roughness)
    _set_input(bsdf, ["Metallic"], metallic)
    _set_input(bsdf, ["Alpha"], alpha)

    if transmission > 0.0:
        _set_input(bsdf, ["Transmission Weight", "Transmission"], transmission)
        _set_input(bsdf, ["IOR"], 1.48)

    if alpha < 0.999:
        mat.blend_method = "BLEND"
        if hasattr(mat, "shadow_method"):
            mat.shadow_method = "HASHED"

    if emission_color is not None and emission_strength > 0.0:
        ec = (emission_color[0], emission_color[1], emission_color[2], 1.0)
        _set_input(bsdf, ["Emission Color", "Emission"], ec)
        _set_input(bsdf, ["Emission Strength"], emission_strength)

    if brick_mortar:
        tex_coord = nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-920, 0)
        sep = nodes.new("ShaderNodeSeparateXYZ")
        sep.location = (-740, 60)
        add_xy = nodes.new("ShaderNodeMath")
        add_xy.operation = "ADD"
        add_xy.location = (-580, 120)
        comb = nodes.new("ShaderNodeCombineXYZ")
        comb.location = (-420, 60)
        links.new(tex_coord.outputs["Object"], sep.inputs["Vector"])
        links.new(sep.outputs["X"], add_xy.inputs[0])
        links.new(sep.outputs["Y"], add_xy.inputs[1])
        links.new(add_xy.outputs["Value"], comb.inputs["X"])
        links.new(sep.outputs["Z"], comb.inputs["Y"])

        brick = nodes.new("ShaderNodeTexBrick")
        brick.location = (-240, 80)
        brick.inputs["Color1"].default_value = rgba
        brick.inputs["Color2"].default_value = (
            min(1.0, rgba[0] * 0.84),
            min(1.0, rgba[1] * 0.80),
            min(1.0, rgba[2] * 0.78),
            1.0,
        )
        brick.inputs["Mortar"].default_value = (0.66, 0.64, 0.60, 1.0)
        brick.inputs["Scale"].default_value = 3.2
        brick.inputs["Mortar Size"].default_value = 0.015
        brick.inputs["Brick Width"].default_value = 0.60
        brick.inputs["Row Height"].default_value = 0.22
        links.new(comb.outputs["Vector"], brick.inputs["Vector"])
        links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])

        bump = nodes.new("ShaderNodeBump")
        bump.location = (-60, -180)
        bump.inputs["Strength"].default_value = 0.14
        links.new(brick.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    elif noise_scale > 0.0:
        tex_coord = nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-680, 0)
        noise = nodes.new("ShaderNodeTexNoise")
        noise.location = (-450, 40)
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 5.0
        links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.location = (-200, 120)
        mix.inputs[0].default_value = 0.18
        mix.inputs[6].default_value = rgba
        mix.inputs[7].default_value = (
            rgba[0] * 0.84,
            rgba[1] * 0.84,
            rgba[2] * 0.84,
            1.0,
        )
        links.new(noise.outputs["Fac"], mix.inputs[0])
        links.new(mix.outputs[2], bsdf.inputs["Base Color"])

        if noise_bump > 0.0:
            bump = nodes.new("ShaderNodeBump")
            bump.location = (-180, -160)
            bump.inputs["Strength"].default_value = noise_bump
            links.new(noise.outputs["Fac"], bump.inputs["Height"])
            links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def build_palette() -> dict:
    """Create and return the full Hanbom High School & Suwon City PBR material palette."""
    return {
        # Architectural Exteriors
        "brick_red": get_or_create_pbr("HB_Brick_WarmRed", (0.56, 0.24, 0.19), roughness=0.78, brick_mortar=True),
        "brick_cream": get_or_create_pbr("HB_Brick_CreamStone", (0.83, 0.79, 0.72), roughness=0.70, brick_mortar=True),
        "concrete_light": get_or_create_pbr("HB_Concrete_Light", (0.76, 0.76, 0.74), roughness=0.75, noise_scale=8.0, noise_bump=0.06),
        "concrete_dark": get_or_create_pbr("HB_Concrete_Dark", (0.38, 0.39, 0.41), roughness=0.80, noise_scale=6.0, noise_bump=0.08),
        "granite_base": get_or_create_pbr("HB_Granite_Base", (0.48, 0.47, 0.46), roughness=0.55, noise_scale=28.0, noise_bump=0.10),
        "roof_green": get_or_create_pbr("HB_Roof_WaterproofGreen", (0.18, 0.44, 0.26), roughness=0.65, noise_scale=5.0),
        "metal_panel_silver": get_or_create_pbr("HB_Metal_SilverPanel", (0.75, 0.78, 0.81), roughness=0.32, metallic=0.75),
        "metal_panel_navy": get_or_create_pbr("HB_Metal_HanbomNavy", (0.11, 0.20, 0.36), roughness=0.36, metallic=0.55),
        "metal_frame_dark": get_or_create_pbr("HB_WindowFrame_Charcoal", (0.14, 0.15, 0.17), roughness=0.35, metallic=0.80),
        "stainless": get_or_create_pbr("HB_Stainless_Steel", (0.82, 0.84, 0.86), roughness=0.22, metallic=0.92),
        "glass_clear": get_or_create_pbr("HB_Glass_Architectural", (0.68, 0.83, 0.92), roughness=0.06, metallic=0.05, alpha=0.28, transmission=0.82),
        "glass_curtain": get_or_create_pbr("HB_Glass_CurtainWall", (0.45, 0.70, 0.86), roughness=0.08, metallic=0.15, alpha=0.36, transmission=0.74),
        "mirror": get_or_create_pbr("HB_Mirror_Chrome", (0.94, 0.95, 0.97), roughness=0.02, metallic=0.99),

        # Architectural Interiors (Yeonhwa Architects Birch Plywood & Eco Paint + Terrazzo + Maple)
        "wall_eco_white": get_or_create_pbr("HB_Wall_EcoCreamWhite", (0.93, 0.92, 0.89), roughness=0.62),
        "wall_mint_accent": get_or_create_pbr("HB_Wall_PastelMint", (0.76, 0.87, 0.84), roughness=0.58),
        "wall_coral_accent": get_or_create_pbr("HB_Wall_SpringCoral", (0.94, 0.76, 0.71), roughness=0.58),
        "wall_acoustic_wood": get_or_create_pbr("HB_Wall_AcousticSlats", (0.68, 0.49, 0.31), roughness=0.52, noise_scale=24.0),
        "birch_plywood": get_or_create_pbr("HB_Birch_Plywood", (0.84, 0.71, 0.52), roughness=0.45, noise_scale=16.0),
        "oak_wood": get_or_create_pbr("HB_Oak_Wood", (0.55, 0.37, 0.21), roughness=0.46, noise_scale=14.0),
        "floor_terrazzo": get_or_create_pbr("HB_Floor_Terrazzo", (0.78, 0.78, 0.76), roughness=0.32, noise_scale=40.0),
        "floor_classroom_wood": get_or_create_pbr("HB_Floor_ClassroomWood", (0.63, 0.46, 0.29), roughness=0.40, noise_scale=18.0),
        "floor_lab_antistatic": get_or_create_pbr("HB_Floor_AntistaticTile", (0.68, 0.73, 0.77), roughness=0.35),
        "floor_gym_maple": get_or_create_pbr("HB_Floor_GymMaple", (0.79, 0.59, 0.34), roughness=0.24, noise_scale=22.0),
        "floor_rubber_dark": get_or_create_pbr("HB_Floor_GymRubber", (0.14, 0.15, 0.17), roughness=0.72),
        "floor_tile_kitchen": get_or_create_pbr("HB_Floor_HygienicTile", (0.84, 0.87, 0.88), roughness=0.28),
        "ceiling_acoustic": get_or_create_pbr("HB_Ceiling_AcousticGrid", (0.95, 0.95, 0.95), roughness=0.78),

        # Props, Screens, Equipment & Emissives
        "led_panel": get_or_create_pbr("HB_LED_CeilingPanel", (1.0, 0.98, 0.94), roughness=0.2, emission_color=(1.0, 0.98, 0.93), emission_strength=4.5),
        "led_warm": get_or_create_pbr("HB_LED_WarmCafe", (1.0, 0.86, 0.65), roughness=0.2, emission_color=(1.0, 0.84, 0.58), emission_strength=5.5),
        "screen_code": get_or_create_pbr("HB_Screen_IDE_Active", (0.10, 0.36, 0.68), roughness=0.15, emission_color=(0.16, 0.55, 0.95), emission_strength=2.2),
        "screen_design": get_or_create_pbr("HB_Screen_Creative_iMac", (0.85, 0.32, 0.52), roughness=0.12, emission_color=(0.92, 0.42, 0.64), emission_strength=2.2),
        "chalkboard": get_or_create_pbr("HB_Chalkboard_Green", (0.11, 0.28, 0.20), roughness=0.62),
        "whiteboard": get_or_create_pbr("HB_Whiteboard_Gloss", (0.96, 0.97, 0.98), roughness=0.12),
        "plastic_black": get_or_create_pbr("HB_Plastic_MatteBlack", (0.09, 0.09, 0.10), roughness=0.48),
        "plastic_white": get_or_create_pbr("HB_Plastic_CleanWhite", (0.92, 0.93, 0.94), roughness=0.35),
        "fabric_navy": get_or_create_pbr("HB_Fabric_NavyChair", (0.13, 0.22, 0.40), roughness=0.75),
        "fabric_mint": get_or_create_pbr("HB_Fabric_SalonMint", (0.24, 0.62, 0.56), roughness=0.60),
        "fabric_burgundy": get_or_create_pbr("HB_Fabric_StageCurtain", (0.48, 0.09, 0.14), roughness=0.82),
        "court_blue": get_or_create_pbr("HB_Volleyball_CourtBlue", (0.14, 0.38, 0.68), roughness=0.34),
        "court_orange": get_or_create_pbr("HB_Volleyball_CourtOrange", (0.86, 0.44, 0.18), roughness=0.34),
        "line_white": get_or_create_pbr("HB_Line_CrispWhite", (0.96, 0.96, 0.96), roughness=0.45),
        "line_yellow": get_or_create_pbr("HB_Line_SafetyYellow", (0.94, 0.76, 0.12), roughness=0.45),
        "pcb_green": get_or_create_pbr("HB_SMT_MachineTeal", (0.12, 0.46, 0.44), roughness=0.36, metallic=0.40),
        "gold_emblem": get_or_create_pbr("HB_Gold_TrophyEmblem", (0.88, 0.70, 0.22), roughness=0.22, metallic=0.92),

        # Campus Landscape & City Environment
        "asphalt": get_or_create_pbr("SW_Road_Asphalt", (0.17, 0.18, 0.20), roughness=0.86, noise_scale=30.0, noise_bump=0.06),
        "sidewalk_paver": get_or_create_pbr("SW_Sidewalk_BrickPaver", (0.64, 0.55, 0.49), roughness=0.78, brick_mortar=True),
        "turf_field": get_or_create_pbr("HB_Sports_TurfGreen", (0.19, 0.49, 0.22), roughness=0.82, noise_scale=25.0),
        "track_red": get_or_create_pbr("HB_RunningTrack_Urethane", (0.64, 0.22, 0.18), roughness=0.70),
        "sand_pitch": get_or_create_pbr("HB_Sand_Infield", (0.76, 0.67, 0.52), roughness=0.88, noise_scale=35.0),
        "ginkgo_leaf": get_or_create_pbr("HB_Ginkgo_GoldenGreen", (0.48, 0.64, 0.16), roughness=0.68),
        "ginkgo_gold": get_or_create_pbr("HB_Ginkgo_AutumnGold", (0.88, 0.68, 0.12), roughness=0.64),
        "chrysanthemum": get_or_create_pbr("HB_Chrysanthemum_Bloom", (0.95, 0.80, 0.18), roughness=0.60),
        "tree_bark": get_or_create_pbr("HB_Tree_Bark", (0.30, 0.23, 0.17), roughness=0.90),
        "grass_park": get_or_create_pbr("SW_Terrain_Grass", (0.24, 0.42, 0.19), roughness=0.88, noise_scale=12.0),
        "forest_mountain": get_or_create_pbr("SW_Terrain_MountainForest", (0.15, 0.31, 0.14), roughness=0.92, noise_scale=8.0),
        "water_river": get_or_create_pbr("SW_Water_RiverLake", (0.11, 0.33, 0.46), roughness=0.08, metallic=0.10, alpha=0.86, transmission=0.45),

        # Suwon City Building Archetypes & Landmarks
        "apt_facade": get_or_create_pbr("SW_Apt_KoreanComplex", (0.82, 0.81, 0.78), roughness=0.65, brick_mortar=True),
        "apt_accent": get_or_create_pbr("SW_Apt_BrandAccent", (0.24, 0.34, 0.46), roughness=0.55),
        "comm_glass_tower": get_or_create_pbr("SW_Comm_CurtainTower", (0.28, 0.46, 0.60), roughness=0.16, metallic=0.45),
        "res_lowrise": get_or_create_pbr("SW_Res_VillaBrick", (0.67, 0.45, 0.36), roughness=0.76, brick_mortar=True),
        "ind_warehouse": get_or_create_pbr("SW_Ind_SandwichPanel", (0.66, 0.70, 0.74), roughness=0.48, metallic=0.40),
        "hwaseong_stone": get_or_create_pbr("SW_Hwaseong_FortressGranite", (0.55, 0.53, 0.49), roughness=0.82, brick_mortar=True),
        "hanok_tile": get_or_create_pbr("SW_Hwaseong_GiwaTile", (0.18, 0.20, 0.23), roughness=0.48),
        "hanok_dancheong": get_or_create_pbr("SW_Hwaseong_DancheongRed", (0.58, 0.18, 0.15), roughness=0.55),
        "stadium_roof": get_or_create_pbr("SW_BigBird_MembraneWhite", (0.94, 0.95, 0.97), roughness=0.35),
        "balloon_yellow": get_or_create_pbr("SW_FlyingSuwon_Gold", (0.96, 0.76, 0.14), roughness=0.32, emission_color=(0.96, 0.76, 0.14), emission_strength=0.4),

        # GTA Vehicles
        "car_white": get_or_create_pbr("GTA_Car_PearlWhite", (0.92, 0.93, 0.95), roughness=0.16, metallic=0.35),
        "car_black": get_or_create_pbr("GTA_Car_ObsidianBlack", (0.07, 0.08, 0.09), roughness=0.14, metallic=0.55),
        "car_red": get_or_create_pbr("GTA_Car_SportsRed", (0.78, 0.09, 0.11), roughness=0.14, metallic=0.45),
        "bus_green": get_or_create_pbr("GTA_SuwonBus_GyeonggiGreen", (0.08, 0.52, 0.34), roughness=0.24, metallic=0.25),
        "bus_red": get_or_create_pbr("GTA_SuwonBus_ExpressRed", (0.76, 0.14, 0.16), roughness=0.24, metallic=0.25),
        "police_blue": get_or_create_pbr("GTA_Police_KoreanBlue", (0.10, 0.28, 0.68), roughness=0.20, metallic=0.35),
        "headlight": get_or_create_pbr("GTA_Headlight_Glow", (1.0, 0.97, 0.86), roughness=0.1, emission_color=(1.0, 0.97, 0.85), emission_strength=8.0),
        "taillight": get_or_create_pbr("GTA_Taillight_Glow", (1.0, 0.10, 0.08), roughness=0.1, emission_color=(1.0, 0.08, 0.05), emission_strength=6.0),
    }
