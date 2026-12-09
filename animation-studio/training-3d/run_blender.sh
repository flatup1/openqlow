#!/bin/bash
# Blender headless起動ラッパー（EGL/llvmpipe環境を固定）
# 使い方: ./run_blender.sh -b --python build_characters.py
export LD_LIBRARY_PATH="$HOME/workspace/tools/egl-libs/root/usr/lib/x86_64-linux-gnu:$HOME/workspace/tools/blender/lib/mesa${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export __EGL_VENDOR_LIBRARY_DIRS="$HOME/workspace/tools/egl-libs/root/usr/share/glvnd/egl_vendor.d"
export LIBGL_DRIVERS_PATH="/usr/lib/x86_64-linux-gnu/dri"
export EGL_PLATFORM=surfaceless
exec "$HOME/workspace/tools/blender/blender" "$@"
