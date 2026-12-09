# -*- coding: utf-8 -*-
"""ポーズJSON -> キーフレームアニメーション -> レンダリング
使い方:
  blender-softwaregl -b scene.blend --python render.py -- poses/triangle-choke.json stills
  blender-softwaregl -b scene.blend --python render.py -- poses/triangle-choke.json full
stills: 各ステップ保持区間の中央フレームを renders/stills/stepN.png に出力
full  : 全フレームを renders/frames/frame_####.png に出力
"""
import bpy, math, os, json, sys, time
from mathutils import Vector

BASE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:]
pose_path = argv[0] if len(argv) > 0 else os.path.join(BASE, "poses", "triangle-choke.json")
mode = argv[1] if len(argv) > 1 else "stills"
if not os.path.isabs(pose_path):
    pose_path = os.path.join(BASE, pose_path)

data = json.load(open(pose_path))
steps = data["steps"]
fps = data.get("fps", 30)
scene = bpy.context.scene
scene.render.fps = fps

# ---------- theme apply ----------
themes = json.load(open(os.path.join(BASE, "themes.json")))
theme_name = data.get("theme", "dark")
theme = themes.get(theme_name, themes["dark"])
world = scene.world
if world and world.use_nodes:
    world.node_tree.nodes["Background"].inputs[0].default_value = theme["world_color"]
floor = bpy.data.objects.get("floor")
if floor and floor.data.materials:
    m = floor.data.materials[0]
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE':
            n.image = bpy.data.images.load(os.path.join(BASE, theme["floor_texture"]))
        if n.type == 'BSDF_PRINCIPLED':
            n.inputs["Emission Strength"].default_value = theme["floor_emission_strength"]
for lname, key in (("spot_top", "spot_energy"), ("key_area", "key_energy"), ("rim_green", "rim_energy")):
    lo = bpy.data.objects.get(lname)
    if lo:
        lo.data.energy = theme[key]
rim = bpy.data.objects.get("rim_green")
if rim:
    rim.data.color = theme["rim_color"]

# ---------- animation ----------
hero = bpy.data.objects["hero"]
opp = bpy.data.objects["opponent"]
cam = bpy.data.objects["Camera"]

# clear existing animation
for obj in (hero, opp, cam):
    if obj.animation_data:
        obj.animation_data_clear()
for arm in (hero, opp):
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)

TRANSITION_SEC = 1.1  # ステップ間遷移時間（残りは保持）

def apply_pose(arm, spec, frame):
    arm.location = spec.get("root_loc", [0, 0, 0])
    arm.rotation_euler = tuple(math.radians(a) for a in spec.get("root_rot", [0, 0, 0]))
    arm.keyframe_insert("location", frame=frame)
    arm.keyframe_insert("rotation_euler", frame=frame)
    bones = spec.get("bones", {})
    for pb in arm.pose.bones:
        rot = bones.get(pb.name, [0, 0, 0])
        pb.rotation_euler = tuple(math.radians(a) for a in rot)
        pb.keyframe_insert("rotation_euler", frame=frame)

def apply_camera(spec, frame):
    az = math.radians(spec.get("azimuth_deg", 0))
    dist = spec.get("distance", 3.0)
    height = spec.get("height", 1.4)
    look = Vector(spec.get("look_at", [0, -0.75, 0.45]))
    cam.location = (look.x + dist * math.sin(az), look.y + dist * math.cos(az), height)
    direction = look - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert("location", frame=frame)
    cam.keyframe_insert("rotation_euler", frame=frame)

frame_cursor = 1
step_mid_frames = []
for i, step in enumerate(steps):
    dur_frames = int(round(step["duration_sec"] * fps))
    trans_frames = int(round(TRANSITION_SEC * fps)) if i > 0 else 0
    start = frame_cursor
    hold_start = start + trans_frames
    end = start + dur_frames - 1
    if i == 0:
        apply_pose(hero, step["hero"], start)
        apply_pose(opp, step["opponent"], start)
        apply_camera(step["camera"], start)
    apply_pose(hero, step["hero"], hold_start)
    apply_pose(opp, step["opponent"], hold_start)
    apply_camera(step["camera"], hold_start)
    apply_pose(hero, step["hero"], end)
    apply_pose(opp, step["opponent"], end)
    apply_camera(step["camera"], end)
    step_mid_frames.append((hold_start + end) // 2)
    frame_cursor = end + 1

total_frames = frame_cursor - 1
scene.frame_start = 1
scene.frame_end = total_frames

# smooth interpolation
for obj in (hero, opp, cam):
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
                kp.handle_left_type = 'AUTO_CLAMPED'
                kp.handle_right_type = 'AUTO_CLAMPED'

# ---------- render settings ----------
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'

engine_used = None
def try_engine(name):
    try:
        scene.render.engine = name
        if name == 'BLENDER_EEVEE_NEXT':
            scene.eevee.taa_render_samples = 32
            scene.eevee.use_shadow = True
        if name == 'BLENDER_WORKBENCH':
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
        if name == 'CYCLES':
            scene.cycles.samples = 24
            scene.cycles.use_denoising = True
            scene.cycles.device = 'CPU'
        return True
    except Exception as e:
        print(f"ENGINE_FAIL {name}: {e}")
        return False

# Eeveeはheadless(llvmpipe)で320x240でも約100秒/枚と実用不能のため既定はWorkbench。
# GPUのある環境では FORCE_ENGINE=BLENDER_EEVEE_NEXT で切り替え可能。
forced = os.environ.get("FORCE_ENGINE")
if forced:
    try_engine(forced)
    engine_used = forced
else:
    try_engine('BLENDER_WORKBENCH')
    engine_used = 'BLENDER_WORKBENCH'
print("ENGINE:", engine_used)
print("TOTAL_FRAMES:", total_frames, "STEP_MID:", step_mid_frames)

t0 = time.time()
if mode == "stills":
    outdir = os.path.join(BASE, "renders", "stills")
    os.makedirs(outdir, exist_ok=True)
    for i, f in enumerate(step_mid_frames, 1):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(outdir, f"step{i}.png")
        bpy.ops.render.render(write_still=True)
        print(f"STILL step{i} frame{f} done {time.time()-t0:.1f}s")
elif mode == "full":
    outdir = os.path.join(BASE, "renders", "frames")
    os.makedirs(outdir, exist_ok=True)
    scene.render.filepath = os.path.join(outdir, "frame_")
    bpy.ops.render.render(animation=True)
    print(f"FULL done {time.time()-t0:.1f}s")
else:
    print("unknown mode:", mode)
print(f"RENDER_TIME_SEC {time.time()-t0:.1f}")
