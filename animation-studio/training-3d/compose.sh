#!/bin/bash
# テロップ合成: renders/frames/frame_####.png + poses/triangle-choke.json -> triangle-choke.mp4
set -euo pipefail
cd "$(dirname "$0")"
FONT="/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
POSE="poses/triangle-choke.json"
FPS=30

# JSONからステップ時間帯とテロップを読み、ffmpeg drawtextフィルタを生成
python3 - "$POSE" > /tmp/telop_filter.txt <<'PYEOF'
import json, sys
data = json.load(open(sys.argv[1]))
steps = data["steps"]
tech_jp = data.get("technique_jp", "")
tech_en = data.get("technique_en", "")
FONT = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
def esc(s):
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'").replace("%", "\\%")
filters = []
# 上部: 技名（全編）
filters.append(f"drawtext=fontfile={FONT}:text='{esc(tech_jp)}  {esc(tech_en)}':fontsize=64:fontcolor=white:borderw=3:bordercolor=black@0.7:x=(w-text_w)/2:y=70")
filters.append(f"drawtext=fontfile={FONT}:text='FLAT UP GYM':fontsize=34:fontcolor=0x00C853:borderw=2:bordercolor=black@0.7:x=(w-text_w)/2:y=150")
t = 0.0
for i, s in enumerate(steps, 1):
    dur = s["duration_sec"]
    en = f"between(t,{t:.2f},{t+dur:.2f})"
    # 下部: ステップ番号＋日本語（2行目に英語）
    filters.append(f"drawtext=fontfile={FONT}:text='STEP {i}  {esc(s['telop_jp'])}':fontsize=40:fontcolor=white:borderw=3:bordercolor=black@0.75:box=1:boxcolor=black@0.45:boxborderw=18:x=(w-text_w)/2:y=h-300:enable='{en}'")
    filters.append(f"drawtext=fontfile={FONT}:text='{esc(s['telop_en'])}':fontsize=30:fontcolor=0xB9F6CA:borderw=2:bordercolor=black@0.7:x=(w-text_w)/2:y=h-190:enable='{en}'")
    t += dur
print(",".join(filters))
PYEOF

FILTER=$(cat /tmp/telop_filter.txt)
ffmpeg -y -framerate $FPS -i renders/frames/frame_%04d.png \
  -vf "$FILTER" \
  -c:v libx264 -pix_fmt yuv420p -r $FPS -crf 19 -preset medium \
  -movflags +faststart triangle-choke.mp4
echo "WROTE triangle-choke.mp4"
ffprobe -v error -show_entries format=duration -show_entries stream=width,height,r_frame_rate,nb_frames -of default=noprint_wrappers=1 triangle-choke.mp4
