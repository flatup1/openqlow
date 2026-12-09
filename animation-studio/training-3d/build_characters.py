# -*- coding: utf-8 -*-
"""FLAT UP GYM 3Dトレーニングアニメ: キャラクター＋スタジオ生成
Blender headless: blender -b --python build_characters.py
出力: scene.blend / hero-reference.png
"""
import bpy, math, os, json
from mathutils import Vector

BASE = os.path.dirname(os.path.abspath(__file__))
D = math.radians

# ---------- scene reset ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- materials ----------
TEXDIR = os.path.join(BASE, "textures")

def mat(name, color, metallic=0.0, roughness=0.55, tex=None):
    """Principled + 画像テクスチャ（WorkbenchのTEXTURE表示でも色が出るよう併用）"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1.0)
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if tex:
        texnode = m.node_tree.nodes.new("ShaderNodeTexImage")
        texnode.image = bpy.data.images.load(os.path.join(TEXDIR, tex))
        m.node_tree.links.new(texnode.outputs["Color"], bsdf.inputs["Base Color"])
        m.node_tree.nodes.active = texnode
    return m

def stripe_mat(name, c1, c2, scale=6.0):
    """縞模様: 画像テクスチャ（Workbench互換）＋Waveテクスチャ併記（Eevee用）"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (0.45, 0.45, 0.45, 1.0)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    texnode = nt.nodes.new("ShaderNodeTexImage")
    texnode.image = bpy.data.images.load(os.path.join(TEXDIR, "stripes.png"))
    nt.links.new(texnode.outputs["Color"], bsdf.inputs["Base Color"])
    nt.nodes.active = texnode
    bsdf.inputs["Roughness"].default_value = 0.7
    return m

M = {
    "skin_h": mat("skin_hero", (0.96, 0.80, 0.68), roughness=0.6, tex="skin_h.png"),
    "skin_o": mat("skin_opp", (0.80, 0.58, 0.42), roughness=0.6, tex="skin_o.png"),
    "hair": mat("hair_ash_silver", (0.72, 0.74, 0.78), metallic=0.25, roughness=0.35, tex="hair.png"),
    "black": mat("black_cloth", (0.03, 0.03, 0.035), roughness=0.8, tex="black.png"),
    "vest": mat("vest_black", (0.05, 0.05, 0.06), roughness=0.65, tex="vest.png"),
    "shirt_in": mat("shirt_inner", (0.85, 0.85, 0.86), roughness=0.8, tex="shirt_in.png"),
    "pants": mat("pants_dark", (0.06, 0.06, 0.08), roughness=0.85, tex="pants.png"),
    "gold": mat("gold", (0.85, 0.62, 0.15), metallic=0.9, roughness=0.25, tex="gold.png"),
    "green_glove": mat("flatup_green", (0.0, 0.62, 0.30), roughness=0.45, tex="green.png"),
    "blue_glove": mat("blue_glove", (0.05, 0.20, 0.75), roughness=0.45, tex="blue.png"),
    "red_top": mat("red_top", (0.55, 0.06, 0.06), roughness=0.75, tex="red.png"),
    "cap": mat("cap_navy", (0.04, 0.05, 0.14), roughness=0.7, tex="cap.png"),
    "dark_hair": mat("hair_dark", (0.08, 0.05, 0.03), roughness=0.6, tex="dark_hair.png"),
    "eye": mat("eye_dark", (0.02, 0.02, 0.02), roughness=0.3, tex="eye.png"),
    "brow": mat("brow", (0.15, 0.12, 0.10), roughness=0.6, tex="brow.png"),
    "mouth": mat("mouth", (0.45, 0.15, 0.15), roughness=0.6, tex="mouth.png"),
    "stripe": stripe_mat("stripe_sleeve", (0.04, 0.04, 0.05), (0.9, 0.9, 0.9), scale=5.0),
    "white": mat("white", (0.92, 0.92, 0.92), roughness=0.7, tex="white.png"),
    "wall": mat("wall_dark", (0.02, 0.03, 0.04), roughness=0.9, tex="wall.png"),
}

# ---------- armature ----------
BONES = [
    # name, head, tail, parent
    ("hips",      (0, 0, 0.92), (0, 0, 1.08), None),
    ("spine",     (0, 0, 1.08), (0, 0, 1.24), "hips"),
    ("chest",     (0, 0, 1.24), (0, 0, 1.44), "spine"),
    ("neck",      (0, 0, 1.44), (0, 0, 1.54), "chest"),
    ("head",      (0, 0, 1.54), (0, 0, 1.78), "neck"),
    ("upperarm.L", (0.20, 0, 1.42), (0.26, 0, 1.14), "chest"),
    ("forearm.L",  (0.26, 0, 1.14), (0.29, 0, 0.90), "upperarm.L"),
    ("hand.L",     (0.29, 0, 0.90), (0.30, 0, 0.78), "forearm.L"),
    ("upperarm.R", (-0.20, 0, 1.42), (-0.26, 0, 1.14), "chest"),
    ("forearm.R",  (-0.26, 0, 1.14), (-0.29, 0, 0.90), "upperarm.R"),
    ("hand.R",     (-0.29, 0, 0.90), (-0.30, 0, 0.78), "forearm.R"),
    ("thigh.L",    (0.10, 0, 0.92), (0.12, 0, 0.50), "hips"),
    ("shin.L",     (0.12, 0, 0.50), (0.13, 0, 0.09), "thigh.L"),
    ("foot.L",     (0.13, 0, 0.09), (0.13, 0.15, 0.03), "shin.L"),
    ("thigh.R",    (-0.10, 0, 0.92), (-0.12, 0, 0.50), "hips"),
    ("shin.R",     (-0.12, 0, 0.50), (-0.13, 0, 0.09), "thigh.R"),
    ("foot.R",     (-0.13, 0, 0.09), (-0.13, 0.15, 0.03), "shin.R"),
]

def make_armature(name, scale=1.0, width=1.0):
    ad = bpy.data.armatures.new(name + "_arm")
    arm = bpy.data.objects.new(name, ad)
    scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    for bname, head, tail, parent in BONES:
        eb = ad.edit_bones.new(bname)
        eb.head = (head[0] * width, head[1], head[2] * scale)
        eb.tail = (tail[0] * width, tail[1], tail[2] * scale)
        if parent:
            eb.parent = ad.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm

# ---------- mesh helpers ----------
PARTS = []  # (obj, arm, bone)

def finish(obj, arm, bone, material):
    if material:
        obj.data.materials.append(material)
    for p in obj.data.polygons:
        p.use_smooth = True
    PARTS.append((obj, arm, bone))
    return obj

def parent_parts():
    """ボーンごとに一括でBONEペアレント（keep_transformで位置維持）"""
    from collections import defaultdict
    groups = defaultdict(list)
    for obj, arm, bone in PARTS:
        groups[(arm.name, bone)].append(obj)
    arms = {o.name: o for o in bpy.data.objects if o.type == 'ARMATURE'}
    for (arm_name, bone), objs in groups.items():
        arm = arms[arm_name]
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            o.select_set(True)
        arm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode='POSE')
        arm.data.bones.active = arm.data.bones[bone]
        bpy.ops.object.parent_set(type='BONE', keep_transform=True)
        bpy.ops.object.mode_set(mode='OBJECT')
    print(f"PARENTED {len(PARTS)} parts")

def box(name, loc, scale, arm, bone, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.rotation_euler = tuple(D(a) for a in rot)
    return finish(o, arm, bone, material)

def cyl(name, loc, radius, depth, arm, bone, material, rot=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, location=loc, vertices=20)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = tuple(D(a) for a in rot)
    o.scale = scale
    return finish(o, arm, bone, material)

def sph(name, loc, radius, arm, bone, material, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=loc, segments=24, ring_count=16)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    return finish(o, arm, bone, material)

def torus(name, loc, major, minor, arm, bone, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc,
                                     major_segments=24, minor_segments=10)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = tuple(D(a) for a in rot)
    return finish(o, arm, bone, material)

# ---------- hero (original female fighter) ----------
hero = make_armature("hero", scale=0.97, width=0.95)
S = 0.97
def hz(z): return z * S

# hips / belt
box("h_hips", (0, 0, hz(0.97)), (0.30, 0.19, 0.20), hero, "hips", M["pants"])
box("h_belt", (0, 0, hz(1.09)), (0.32, 0.21, 0.06), hero, "hips", M["black"])
box("h_buckle", (0, 0.108, hz(1.09)), (0.10, 0.015, 0.045), hero, "hips", M["gold"])
# torso: vest + inner shirt panel
box("h_spine", (0, 0, hz(1.16)), (0.28, 0.18, 0.14), hero, "spine", M["vest"])
box("h_chest", (0, 0, hz(1.34)), (0.32, 0.19, 0.24), hero, "chest", M["vest"])
box("h_shirt_in", (0, 0.098, hz(1.33)), (0.11, 0.012, 0.22), hero, "chest", M["shirt_in"])
box("h_logo", (0, -0.098, hz(1.36)), (0.14, 0.012, 0.05), hero, "chest", M["green_glove"])
# neck / head
cyl("h_neck", (0, 0, hz(1.50)), 0.042, 0.11, hero, "neck", M["skin_h"])
sph("h_head", (0, 0, hz(1.64)), 0.108, hero, "head", M["skin_h"], scale=(0.92, 0.95, 1.08))
# sharp eyes + angled brows (cool expression)
for side, sx in (("L", 1), ("R", -1)):
    box(f"h_eye.{side}", (sx * 0.038, 0.098, hz(1.66)), (0.030, 0.008, 0.011), hero, "head", M["eye"])
    box(f"h_brow.{side}", (sx * 0.042, 0.10, hz(1.695)), (0.05, 0.008, 0.009), hero, "head", M["brow"], rot=(0, 0, sx * -18))
box("h_mouth", (0, 0.10, hz(1.585)), (0.032, 0.008, 0.008), hero, "head", M["mouth"])
# bob hair: shell + side/back panels + fringe
sph("h_hair_top", (0, -0.035, hz(1.67)), 0.118, hero, "head", M["hair"], scale=(1.02, 1.0, 1.05))
box("h_hair_L", (0.108, -0.01, hz(1.57)), (0.035, 0.15, 0.20), hero, "head", M["hair"])
box("h_hair_R", (-0.108, -0.01, hz(1.57)), (0.035, 0.15, 0.20), hero, "head", M["hair"])
box("h_hair_back", (0, -0.105, hz(1.58)), (0.20, 0.035, 0.22), hero, "head", M["hair"])
box("h_fringe", (0, 0.08, hz(1.705)), (0.19, 0.03, 0.04), hero, "head", M["hair"], rot=(18, 0, 0))
# gold hoop earrings
torus("h_earring.L", (0.128, 0.01, hz(1.53)), 0.026, 0.006, hero, "head", M["gold"], rot=(0, 90, 0))
torus("h_earring.R", (-0.128, 0.01, hz(1.53)), 0.026, 0.006, hero, "head", M["gold"], rot=(0, 90, 0))
# striped long sleeves + green gloves
for side, sx in (("L", 1), ("R", -1)):
    sph(f"h_shoulder.{side}", (sx * 0.20, 0, hz(1.41)), 0.062, hero, f"upperarm.{side}", M["vest"], scale=(1.0, 0.95, 1.0))
    cyl(f"h_upperarm.{side}", (sx * 0.225, 0, hz(1.28)), 0.052, 0.29, hero, f"upperarm.{side}", M["stripe"], rot=(0, 0, sx * 7))
    cyl(f"h_forearm.{side}", (sx * 0.272, 0, hz(1.02)), 0.043, 0.25, hero, f"forearm.{side}", M["stripe"], rot=(0, 0, sx * 4))
    sph(f"h_glove.{side}", (sx * 0.29, 0, hz(0.85)), 0.055, hero, f"hand.{side}", M["green_glove"], scale=(0.85, 0.9, 1.15))
# dark pants + boots
for side, sx in (("L", 1), ("R", -1)):
    cyl(f"h_thigh.{side}", (sx * 0.105, 0, hz(0.71)), 0.072, 0.43, hero, f"thigh.{side}", M["pants"])
    cyl(f"h_shin.{side}", (sx * 0.125, 0, hz(0.30)), 0.052, 0.41, hero, f"shin.{side}", M["pants"])
    box(f"h_boot.{side}", (sx * 0.13, 0.045, hz(0.05)), (0.085, 0.23, 0.09), hero, f"foot.{side}", M["black"])
    box(f"h_boot_top.{side}", (sx * 0.13, 0.0, hz(0.13)), (0.09, 0.10, 0.10), hero, f"foot.{side}", M["black"])

# ---------- opponent (male, cap, red top, blue gloves) ----------
opp = make_armature("opponent", scale=1.05, width=1.18)
SO = 1.05
def oz(z): return z * SO
box("o_hips", (0, 0, oz(0.97)), (0.36, 0.22, 0.22), opp, "hips", M["black"])
box("o_spine", (0, 0, oz(1.16)), (0.34, 0.21, 0.14), opp, "spine", M["red_top"])
box("o_chest", (0, 0, oz(1.34)), (0.40, 0.23, 0.26), opp, "chest", M["red_top"])
cyl("o_neck", (0, 0, oz(1.50)), 0.055, 0.11, opp, "neck", M["skin_o"])
sph("o_head", (0, 0, oz(1.65)), 0.115, opp, "head", M["skin_o"], scale=(0.95, 0.98, 1.05))
for side, sx in (("L", 1), ("R", -1)):
    box(f"o_eye.{side}", (sx * 0.042, 0.105, oz(1.67)), (0.028, 0.008, 0.011), opp, "head", M["eye"])
    box(f"o_brow.{side}", (sx * 0.045, 0.107, oz(1.70)), (0.048, 0.008, 0.010), opp, "head", M["brow"])
box("o_mouth", (0, 0.107, oz(1.595)), (0.034, 0.008, 0.008), opp, "head", M["mouth"])
# cap + short hair
sph("o_cap", (0, -0.01, oz(1.74)), 0.12, opp, "head", M["cap"], scale=(1.0, 1.0, 0.55))
box("o_brim", (0, 0.15, oz(1.70)), (0.15, 0.11, 0.015), opp, "head", M["cap"])
box("o_hair_back", (0, -0.10, oz(1.64)), (0.16, 0.02, 0.07), opp, "head", M["dark_hair"])
for side, sx in (("L", 1), ("R", -1)):
    sph(f"o_shoulder.{side}", (sx * 0.26, 0, oz(1.42)), 0.075, opp, f"upperarm.{side}", M["red_top"])
    cyl(f"o_upperarm.{side}", (sx * 0.27, 0, oz(1.28)), 0.068, 0.30, opp, f"upperarm.{side}", M["red_top"], rot=(0, 0, sx * 8))
    cyl(f"o_forearm.{side}", (sx * 0.33, 0, oz(1.02)), 0.055, 0.26, opp, f"forearm.{side}", M["skin_o"], rot=(0, 0, sx * 5))
    sph(f"o_glove.{side}", (sx * 0.35, 0, oz(0.85)), 0.065, opp, f"hand.{side}", M["blue_glove"], scale=(0.9, 0.95, 1.15))
    cyl(f"o_thigh.{side}", (sx * 0.125, 0, oz(0.71)), 0.088, 0.44, opp, f"thigh.{side}", M["skin_o"])
    cyl(f"o_shin.{side}", (sx * 0.15, 0, oz(0.30)), 0.064, 0.42, opp, f"shin.{side}", M["skin_o"])
    box(f"o_foot.{side}", (sx * 0.155, 0.05, oz(0.04)), (0.09, 0.24, 0.07), opp, f"foot.{side}", M["skin_o"])

parent_parts()

# ---------- studio ----------
themes = json.load(open(os.path.join(BASE, "themes.json")))
theme = themes["dark"]

def floor_material(tex_name, emission_strength):
    m = bpy.data.materials.new("floor_grid")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(BASE, tex_name))
    tex.extension = 'REPEAT'
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(coord.outputs["UV"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emission_strength
    bsdf.inputs["Roughness"].default_value = 0.4
    return m

bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0, 0, 0))
floor = bpy.context.active_object
floor.name = "floor"
floor.data.materials.append(floor_material(theme["floor_texture"], theme["floor_emission_strength"]))

# back wall (subtle)
bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0, -4.5, 3.5))
wall = bpy.context.active_object
wall.name = "back_wall"
wall.rotation_euler = (D(90), 0, 0)
wall.data.materials.append(M["wall"])

# world
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = theme["world_color"]
world.node_tree.nodes["Background"].inputs[1].default_value = 0.6

def add_light(name, ltype, loc, energy, color=(1, 1, 1), rot=(0, 0, 0), size=2.0, spot_size=50):
    ld = bpy.data.lights.new(name, ltype)
    ld.energy = energy
    ld.color = color
    if ltype == 'SPOT':
        ld.spot_size = D(spot_size)
        ld.spot_blend = 0.4
    if ltype == 'AREA':
        ld.size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = tuple(D(a) for a in rot)
    scene.collection.objects.link(lo)
    return lo

add_light("spot_top", 'SPOT', (0, -0.4, 5.2), theme["spot_energy"], rot=(8, 0, 0), spot_size=55)
add_light("key_area", 'AREA', (2.6, 3.2, 2.4), theme["key_energy"], rot=(55, 0, 35), size=2.5)
add_light("rim_green", 'POINT', (-2.4, -2.2, 1.6), theme["rim_energy"], color=theme["rim_color"])
add_light("fill", 'POINT', (-2.0, 3.0, 1.2), 80)

# camera
cam_data = bpy.data.cameras.new("Camera")
cam = bpy.data.objects.new("Camera", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.lens = 42

def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

# ---------- render settings ----------
def setup_render():
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.image_settings.file_format = 'PNG'
    # Eeveeはheadless(llvmpipe)で320x240でも約100秒/枚と実用不能のためWorkbenchを使用
    scene.render.engine = 'BLENDER_WORKBENCH'
    sh = scene.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'TEXTURE'
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sh.background_type = 'WORLD'
    try:
        scene.display.render_aa = 'FXAA'
    except Exception:
        pass
    return "WORKBENCH (Eevee headless impractical: ~100s/frame at 320x240 measured)"

engine = setup_render()
print("RENDER_ENGINE:", engine)

# ---------- hero reference still ----------
opp.hide_render = True
for o in bpy.data.objects:
    if o.name.startswith("o_"):
        o.hide_render = True
hero.location = (0, 0, 0)
hero.rotation_euler = (0, 0, 0)
cam.location = (0, 3.4, 1.05)
look_at(cam, (0, 0, 0.88))
scene.render.filepath = os.path.join(BASE, "hero-reference.png")
bpy.ops.render.render(write_still=True)
print("WROTE hero-reference.png")

# restore for animation scene
opp.hide_render = False
for o in bpy.data.objects:
    if o.name.startswith("o_"):
        o.hide_render = False

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE, "scene.blend"))
print("WROTE scene.blend")
