#!/usr/bin/env bash
# Idempotent headless Blender 5.4 + bpy Python 3.13 + low-token Claude/MCP setup.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
PARENT_DIR="$(dirname "$REPO_ROOT")"
HEADLESS_BUILD="${HEADLESS_BUILD:-$PARENT_DIR/build_linux_headless}"
BPY_BUILD="${BPY_BUILD:-$PARENT_DIR/build_linux_headless_bpy}"
BPY_ENV="${BPY_ENV:-$HOME/.venoxal/bpyenv}"
JOBS="${JOBS:-$(nproc)}"

SUDO=""
if [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null 2>&1; then
  SUDO="sudo"
fi

PKGS=(
  build-essential gcc-14 g++-14 git git-lfs cmake ninja-build ccache mold patch bzip2 xz-utils
  libx11-dev libxxf86vm-dev libxcursor-dev libxi-dev libxrandr-dev libxinerama-dev
  libxkbcommon-dev libwayland-dev wayland-protocols libdbus-1-dev
  libgl-dev libegl-dev libglu1-mesa-dev libgl1-mesa-dri libegl-mesa0 mesa-vulkan-drivers
  ffmpeg
)

missing_pkgs=()
for p in "${PKGS[@]}"; do
  if ! dpkg -s "$p" >/dev/null 2>&1; then
    missing_pkgs+=("$p")
  fi
done
if [ "${#missing_pkgs[@]}" -gt 0 ]; then
  echo "[setup_headless] Installing missing system packages: ${missing_pkgs[*]}"
  $SUDO apt-get update -qq
  $SUDO DEBIAN_FRONTEND=noninteractive apt-get install -y "${missing_pkgs[@]}"
fi

cd "$REPO_ROOT"
ccache --max-size=20G >/dev/null 2>&1 || true

# Ensure Blender precompiled libraries & LFS assets are present idempotently
if ! git remote get-url lfs-fallback >/dev/null 2>&1; then
  git remote add lfs-fallback https://projects.blender.org/blender/blender.git
fi
if [ ! -d "$REPO_ROOT/lib/linux_x64/python/bin" ]; then
  python3 ./build_files/utils/make_update.py --no-blender
  git lfs pull lfs-fallback main || true
fi

# 1. Headless CLI Blender build
if [ ! -f "$HEADLESS_BUILD/build.ninja" ]; then
  CC=gcc-14 CXX=g++-14 cmake \
    -C "$REPO_ROOT/build_files/cmake/config/blender_headless.cmake" \
    -DWITH_COMPILER_CCACHE=YES \
    -G Ninja -S "$REPO_ROOT" -B "$HEADLESS_BUILD" \
    -DCMAKE_BUILD_TYPE_INIT:STRING=Release
fi
ninja -C "$HEADLESS_BUILD" -j "$JOBS" install

# 2. bpy Python 3.13 module build
if [ ! -f "$BPY_BUILD/build.ninja" ]; then
  CC=gcc-14 CXX=g++-14 cmake \
    -C "$REPO_ROOT/build_files/cmake/config/blender_headless.cmake" \
    -C "$REPO_ROOT/build_files/cmake/config/bpy_module.cmake" \
    -DWITH_COMPILER_CCACHE=YES \
    -G Ninja -S "$REPO_ROOT" -B "$BPY_BUILD" \
    -DCMAKE_BUILD_TYPE_INIT:STRING=Release
fi
ninja -C "$BPY_BUILD" -j "$JOBS" install

# 3. Wire Python 3.13 venv & PATH tools cleanly
PY313="$REPO_ROOT/lib/linux_x64/python/bin/python3.13"
if [ ! -x "$BPY_ENV/bin/python" ]; then
  mkdir -p "$(dirname "$BPY_ENV")"
  "$PY313" -m venv "$BPY_ENV"
fi
SITE_DIR="$("$BPY_ENV/bin/python" -c 'import site; print(site.getsitepackages()[0])')"
printf "%s\n%s\n" "$BPY_BUILD/bin" "$REPO_ROOT/lib/linux_x64/python/lib/python3.13/site-packages" > "$SITE_DIR/venoxal_bpy.pth"

mkdir -p "$HOME/.local/bin"
chmod +x "$REPO_ROOT/tools/claude/"*.py "$REPO_ROOT/build_files/linux/setup_headless.sh"
ln -sf "$HEADLESS_BUILD/bin/blender" "$HOME/.local/bin/blender"
ln -sf "$REPO_ROOT/tools/claude/blender_run.py" "$HOME/.local/bin/blender-run"
ln -sf "$REPO_ROOT/tools/claude/blender_qa.py" "$HOME/.local/bin/blender-qa"
ln -sf "$REPO_ROOT/tools/claude/blender_mcp.py" "$HOME/.local/bin/blender-mcp"

if ! grep -qxF 'export PATH="$HOME/.local/bin:$PATH"' "$HOME/.bashrc" 2>/dev/null; then
  echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc"
fi
if ! grep -qxF 'export BLENDER_PYTHON="$HOME/.venoxal/bpyenv/bin/python"' "$HOME/.bashrc" 2>/dev/null; then
  echo 'export BLENDER_PYTHON="$HOME/.venoxal/bpyenv/bin/python"' >> "$HOME/.bashrc"
fi

"$HOME/.local/bin/blender" --version | head -n 1
"$BPY_ENV/bin/python" -c "import bpy; print('bpy ready:', bpy.app.version_string)"
