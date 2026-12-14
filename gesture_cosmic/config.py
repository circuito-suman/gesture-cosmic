"""Configuration loader and live COSMIC Desktop state detector."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .presets import PROFILES

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.yaml"
COSMIC_COMP_CONFIG_DIR = Path.home() / ".config" / "cosmic" / "com.system76.CosmicComp" / "v1"


def detect_cosmic_workspace_layout() -> str:
    """Read COSMIC's active workspace_layout ('vertical' or 'horizontal')."""
    ws_file = COSMIC_COMP_CONFIG_DIR / "workspaces"
    if ws_file.exists():
        try:
            text = ws_file.read_text(encoding="utf-8", errors="ignore")
            if re.search(r"workspace_layout\s*:\s*Horizontal", text):
                return "horizontal"
            if re.search(r"workspace_layout\s*:\s*Vertical", text):
                return "vertical"
        except OSError:
            pass
    return "vertical"


def detect_cosmic_natural_scroll() -> bool:
    """Read COSMIC's active touchpad natural_scroll setting (defaults True)."""
    tp_file = COSMIC_COMP_CONFIG_DIR / "input_touchpad"
    if tp_file.exists():
        try:
            text = tp_file.read_text(encoding="utf-8", errors="ignore")
            m = re.search(r"natural_scroll\s*:\s*Some\(\s*(true|false)\s*\)", text)
            if m:
                return m.group(1) == "true"
        except OSError:
            pass
    return True


@dataclass
class TwoFingerScrollConfig:
    enabled: bool = False
    threshold: float = 180.0
    dominance_ratio: float = 3.5
    cooldown_ms: int = 550


@dataclass
class GestureThresholds:
    swipe_threshold: float = 42.0
    axis_lock_threshold: float = 10.0
    pinch_in_scale: float = 0.72
    pinch_out_scale: float = 1.35
    rotate_angle_deg: float = 32.0
    tap_max_ms: int = 230
    hold_min_ms: int = 380
    cooldown_ms: int = 350


@dataclass
class AppConfig:
    profile: str = "hybrid"
    natural_swipe: bool | None = None  # None = follow COSMIC setting
    respect_cosmic_native_4f: bool = True
    osd_notifications: bool = False
    devices: list[str] = field(default_factory=list)  # empty = auto-detect
    thresholds: GestureThresholds = field(default_factory=GestureThresholds)
    two_finger_swipe: TwoFingerScrollConfig = field(default_factory=TwoFingerScrollConfig)
    gestures: dict[str, str] = field(default_factory=dict)

    def effective_natural_swipe(self) -> bool:
        if self.natural_swipe is not None:
            return self.natural_swipe
        return detect_cosmic_natural_scroll()

    def resolved_gestures(self) -> dict[str, str]:
        base = dict(PROFILES.get(self.profile, PROFILES["hybrid"]))
        for k, v in self.gestures.items():
            if v is not None:
                base[str(k)] = str(v)
        return base


def load_config(path: str | Path | None = None) -> AppConfig:
    cfg_path = Path(path) if path else Path(os.environ.get("GESTURE_COSMIC_CONFIG", DEFAULT_CONFIG_PATH))
    raw: dict[str, Any] = {}
    if cfg_path.exists():
        with cfg_path.open("r", encoding="utf-8") as f:
            loaded = yaml.safe_load(f) or {}
            if isinstance(loaded, dict):
                raw = loaded

    th_raw = raw.get("thresholds") or {}
    thresholds = GestureThresholds(
        swipe_threshold=float(th_raw.get("swipe_threshold", 42.0)),
        axis_lock_threshold=float(th_raw.get("axis_lock_threshold", 10.0)),
        pinch_in_scale=float(th_raw.get("pinch_in_scale", 0.72)),
        pinch_out_scale=float(th_raw.get("pinch_out_scale", 1.35)),
        rotate_angle_deg=float(th_raw.get("rotate_angle_deg", 32.0)),
        tap_max_ms=int(th_raw.get("tap_max_ms", 230)),
        hold_min_ms=int(th_raw.get("hold_min_ms", 380)),
        cooldown_ms=int(th_raw.get("cooldown_ms", 350)),
    )

    tf_raw = raw.get("two_finger_swipe") or {}
    two_finger = TwoFingerScrollConfig(
        enabled=bool(tf_raw.get("enabled", False)),
        threshold=float(tf_raw.get("threshold", 180.0)),
        dominance_ratio=float(tf_raw.get("dominance_ratio", 3.5)),
        cooldown_ms=int(tf_raw.get("cooldown_ms", 550)),
    )

    profile = str(raw.get("profile", "hybrid")).lower()
    if profile not in PROFILES:
        profile = "hybrid"

    nat = raw.get("natural_swipe", None)
    if nat is not None:
        nat = bool(nat)

    return AppConfig(
        profile=profile,
        natural_swipe=nat,
        respect_cosmic_native_4f=bool(raw.get("respect_cosmic_native_4f", True)),
        osd_notifications=bool(raw.get("osd_notifications", False)),
        devices=[str(d) for d in (raw.get("devices") or [])],
        thresholds=thresholds,
        two_finger_swipe=two_finger,
        gestures={str(k): str(v) for k, v in (raw.get("gestures") or {}).items() if v is not None},
    )
