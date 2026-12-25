"""Unitree H2 and Sharpa Wave conventions shared by both simulators and GraspQP."""
import os
from pathlib import Path
from typing import Literal

import numpy as np

_LEGACY_ISAAC_ROOT = Path("/data/isaac")
_REPO_ROOT = Path(__file__).resolve().parents[2]
_LOCAL_ASSET_ROOT = _REPO_ROOT / ".assets" / "dex_root"
_USER_CACHE_ROOT = Path.home() / ".cache" / "dex-skydive"


def resolve_asset_root() -> str:
    """Resolve the Unitree H2 / Sharpa Wave asset root across GPU servers and local laptops.

    Priority:
      1. Explicit ``DEX_ISAAC_ROOT`` environment variable.
      2. Existing ``/data/isaac`` installation (default Ubuntu GPU host layout).
      3. Repo-local ``.assets/dex_root`` when running from a cloned repository (gitignored).
      4. User cache directory ``~/.cache/dex-skydive`` for non-editable installs.
    """
    env_root = os.environ.get("DEX_ISAAC_ROOT", "").strip()
    if env_root:
        return env_root.rstrip("/")
    if (_LEGACY_ISAAC_ROOT / "assets" / "unitree_ros" / "robots" / "h2_description" / "H2.urdf").is_file():
        return str(_LEGACY_ISAAC_ROOT)
    if _LOCAL_ASSET_ROOT.is_dir() or (_REPO_ROOT / "pyproject.toml").is_file():
        return str(_LOCAL_ASSET_ROOT)
    return str(_USER_CACHE_ROOT)


def get_asset_paths(asset_root: str | None = None) -> dict[str, str]:
    """Return resolved Unitree H2, Sharpa Wave, MJCF, USD, and GraspQP cache paths."""
    root = (asset_root or resolve_asset_root()).rstrip("/")
    return {
        "asset_root": root,
        "h2_desc_dir": f"{root}/assets/unitree_ros/robots/h2_description",
        "sharpa_wave01_dir": f"{root}/assets/sharpa-urdf-usd-xml/wave_01",
        "h2_mjcf_out_dir": f"{root}/h2_dual_sharpa_mjcf",
        "h2_usd_asset_dir": f"{root}/h2_sharpa_assets",
        "graspqp_dual_cache": f"{root}/graspqp_dual_sharpa",
    }


DEFAULT_ISAAC_ROOT = resolve_asset_root()
DEFAULT_H2_DESC_DIR = f"{DEFAULT_ISAAC_ROOT}/assets/unitree_ros/robots/h2_description"
DEFAULT_SHARPA_WAVE01_DIR = f"{DEFAULT_ISAAC_ROOT}/assets/sharpa-urdf-usd-xml/wave_01"
DEFAULT_H2_MJCF_OUT_DIR = f"{DEFAULT_ISAAC_ROOT}/h2_dual_sharpa_mjcf"
DEFAULT_H2_USD_ASSET_DIR = f"{DEFAULT_ISAAC_ROOT}/h2_sharpa_assets"
DEFAULT_GRASPQP_DUAL_CACHE = f"{DEFAULT_ISAAC_ROOT}/graspqp_dual_sharpa"

SIDES: tuple[Literal["left", "right"], ...] = ("left", "right")
ARM_JOINT_SUFFIXES = (
    "shoulder_pitch_joint", "shoulder_roll_joint", "shoulder_yaw_joint", "elbow_joint",
    "wrist_roll_joint", "wrist_pitch_joint", "wrist_yaw_joint",
)
SHARPA_JOINT_SUFFIXES: tuple[str, ...] = (
    "thumb_CMC_FE", "thumb_CMC_AA", "thumb_MCP_FE", "thumb_MCP_AA", "thumb_IP",
    "index_MCP_FE", "index_MCP_AA", "index_PIP", "index_DIP",
    "middle_MCP_FE", "middle_MCP_AA", "middle_PIP", "middle_DIP",
    "ring_MCP_FE", "ring_MCP_AA", "ring_PIP", "ring_DIP",
    "pinky_CMC", "pinky_MCP_FE", "pinky_MCP_AA", "pinky_PIP", "pinky_DIP",
)


ARM_JOINTS_BY_SIDE = {
    side: tuple(f"{side}_{suffix}" for suffix in ARM_JOINT_SUFFIXES) for side in SIDES
}
HAND_JOINTS_BY_SIDE = {
    side: tuple(f"{side}_{suffix}" for suffix in SHARPA_JOINT_SUFFIXES) for side in SIDES
}
ACTIVE_ARM_JOINTS = ARM_JOINTS_BY_SIDE["left"] + ARM_JOINTS_BY_SIDE["right"]

FIXED_POSTURE_Q = {"head_pitch_joint": 0.42}
WRIST_MOUNT_POS = (0.058, 0.0, 0.0)
WRIST_MOUNT_PITCH_DEG = 112.0

# Fingertip grasp centers in each hand's palm frame ({side}_hand_C_MC)
GRASP_SITE_LOCAL = {
    "left": (0.078, -0.018, 0.128),
    "right": (0.078, +0.018, 0.128),
}


# Natural relaxed elbow-down-forward null-space posture for H2's 7-DoF arms
ARM_REST_Q: dict[str, np.ndarray] = {
    "left": np.array([-0.22, +0.14, +0.08, +0.18, 0.0, 0.0, 0.0], dtype=np.float64),
    "right": np.array([-0.22, -0.14, -0.08, +0.18, 0.0, 0.0, 0.0], dtype=np.float64),
}

# Onboard RGB-D sensor suite shared by MuJoCo (8765) and Isaac Lab RTX (8766):
# 1 egocentric head camera + 2 dorsal wrist cameras (left & right), each with pixel-aligned Z-depth.
ONBOARD_CAMERAS: tuple[Literal["ego", "left_wrist", "right_wrist"], ...] = ("ego", "left_wrist", "right_wrist")
DEPTH_RANGE_M: dict[str, tuple[float, float]] = {
    "ego": (0.25, 1.35),
    "left_wrist": (0.04, 0.65),
    "right_wrist": (0.04, 0.65),
}
EGO_CAM_EYE_W: tuple[float, float, float] = (0.170, 0.0, 0.645)
EGO_CAM_TARGET_W: tuple[float, float, float] = (0.455, 0.0, 0.055)
# Palmar under-wrist cameras (+X side of {side}_hand_C_MC) framing BOTH full palm/fingers AND tabletop objects
WRIST_CAM_LOCAL: dict[str, tuple[tuple[float, float, float], tuple[float, float, float]]] = {
    "left": ((+0.074, +0.008, -0.025), (+0.102, -0.012, +0.152)),
    "right": ((+0.074, -0.008, -0.025), (+0.102, +0.012, +0.152)),
}
