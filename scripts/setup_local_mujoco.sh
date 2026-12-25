#!/usr/bin/env bash
set -euo pipefail

# Lightweight no-GPU local MuJoCo setup for macOS (Apple Silicon / Intel) & Linux laptops (~60s).
#   - Skips NVIDIA Isaac Sim (~25 GB), PyTorch, Warp, and CUDA completely.
#   - Sparse-checkouts ONLY the pinned Unitree H2 URDF/meshes and Sharpa Wave 22-DoF MJCF/meshes.
#   - Compiles the unified 58-DoF MuJoCo MJCF and verifies offscreen 3x RGB-D rendering locally.
#   - On laptops without CUDA/GraspQP, pressing `Space` automatically uses the built-in tactile
#     compliant grasp fallback while keeping full 14-DoF collision-safe QP-IK & 6-stream RGB-D.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ASSET_ROOT="${DEX_ISAAC_ROOT:-${ROOT_DIR}/.assets/dex_root}"

# Verified upstream commits matching scripts/setup_isaaclab_sharpa_4090.sh
UNITREE_ROS_COMMIT="743b282fe037feace1e4a4b7e3439fbbdb16c4b6"
SHARPA_ASSETS_COMMIT="8007f8aba499373bf6cae0e5c2d8fd10148cae36"

pick_python() {
  local cand
  for cand in \
    "${PYTHON_BIN:-}" \
    "${VIRTUAL_ENV:+${VIRTUAL_ENV}/bin/python}" \
    "${ROOT_DIR}/.venv/bin/python" \
    "python3.12" "python3.11" "python3.13" "python3"; do
    [[ -z "${cand}" ]] && continue
    if command -v "${cand}" >/dev/null 2>&1 || [[ -x "${cand}" ]]; then
      if "${cand}" -c 'import sys; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] < (3, 14) else 1)' 2>/dev/null; then
        echo "${cand}"
        return 0
      fi
    fi
  done
  return 1
}

echo "=== [1/4] Checking Python (3.11–3.13) & lightweight MuJoCo dependencies ==="
PY="$(pick_python || true)"
if [[ -z "${PY}" ]]; then
  echo "ERROR: Python 3.11–3.13 is required (found none in PATH or .venv)." >&2
  echo "Install Python 3.12 (e.g. 'brew install python@3.12' or 'uv venv -p 3.12') and retry." >&2
  exit 1
fi

if [[ -z "${VIRTUAL_ENV:-}" && ! -x "${ROOT_DIR}/.venv/bin/python" ]]; then
  echo "Creating local virtual environment at ${ROOT_DIR}/.venv using ${PY} ..."
  "${PY}" -m venv "${ROOT_DIR}/.venv"
  PY="${ROOT_DIR}/.venv/bin/python"
fi

echo "Using Python: $("${PY}" --version) (${PY})"
if ! "${PY}" -c "import dex_skydive, mujoco, fastapi, uvicorn, numpy, scipy, PIL" 2>/dev/null; then
  echo "Installing dex-skydive (CPU/MuJoCo lightweight dependencies only) ..."
  "${PY}" -m pip install -e "${ROOT_DIR}"
fi

echo "=== [2/4] Fetching pinned Unitree H2 & Sharpa Wave MJCF assets (sparse checkout) ==="
mkdir -p "${ASSET_ROOT}/assets"

H2_REPO="${ASSET_ROOT}/assets/unitree_ros"
if [[ ! -d "${H2_REPO}/.git" ]]; then
  git clone --filter=blob:none --sparse https://github.com/unitreerobotics/unitree_ros.git "${H2_REPO}"
  git -C "${H2_REPO}" sparse-checkout set robots/h2_description
fi
git -C "${H2_REPO}" checkout -q "${UNITREE_ROS_COMMIT}"

SHARPA_REPO="${ASSET_ROOT}/assets/sharpa-urdf-usd-xml"
if [[ ! -d "${SHARPA_REPO}/.git" ]]; then
  git clone --filter=blob:none --sparse https://github.com/sharpa-robotics/sharpa-urdf-usd-xml.git "${SHARPA_REPO}"
fi
git -C "${SHARPA_REPO}" sparse-checkout set wave_01/left_sharpa_wave wave_01/right_sharpa_wave
git -C "${SHARPA_REPO}" checkout -q "${SHARPA_ASSETS_COMMIT}"

echo "=== [3/4] Compiling unified Unitree H2 + Dual Sharpa 22-DoF MJCF ==="
DEX_ISAAC_ROOT="${ASSET_ROOT}" "${PY}" -m dex_skydive.envs.h2_builder

echo "=== [4/4] Smoke-testing local MuJoCo cockpit & 6-stream RGB-D renderer ==="
DEX_ISAAC_ROOT="${ASSET_ROOT}" "${PY}" - <<'PY'
import os
import platform
from pathlib import Path

if not os.environ.get("MUJOCO_GL") and platform.system() == "Linux":
    os.environ["MUJOCO_GL"] = "egl" if Path("/usr/share/glvnd/egl_vendor.d/10_nvidia.json").is_file() else "osmesa"

from dex_skydive.envs.pick_place import PickPlaceTask

env = PickPlaceTask(seed=0, render_width=320, render_height=240)
try:
    st = env.state()
    bundle = env.render_rgbd_fast(jpeg_quality=75)
    assert len(bundle["composite"]) > 4000, "Unexpected empty RGB-D composite render"
    backend = st["cerebellum"]["backend_label"]
    print(
        f"OK | engine={st['engine']} | grasp={backend} | "
        f"cameras={list(bundle['rgb_imgs'].keys())} | composite={len(bundle['composite']) // 1024} KB"
    )
finally:
    env.close()
PY

cat <<EOF

=== LOCAL MUJOCO SETUP COMPLETE ===
Assets stored in: ${ASSET_ROOT}

Launch the interactive 58-DoF web cockpit right now (no GPU needed):
  source "${ROOT_DIR}/.venv/bin/activate"
  dex-skydive serve --task pick_place

Then open http://127.0.0.1:8765 in your browser!
  - Move arms: W/S/A/D/Q/E, rotate: I/K/J/L/U/O, switch L/R/Both: [ / ] / \\
  - Grasp / release: Space / C (uses CPU tactile compliant grasp when CUDA/GraspQP is absent)
EOF
