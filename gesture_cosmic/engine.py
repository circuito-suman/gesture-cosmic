"""Stateful libinput gesture classifier for GNOME & macOS touchpad gestures."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

from .config import AppConfig, detect_cosmic_workspace_layout
from .dispatcher import ActionDispatcher


@dataclass
class ActiveSwipe:
    fingers: int
    dx: float = 0.0
    dy: float = 0.0
    locked_dir: str | None = None
    fired: bool = False


@dataclass
class ActivePinch:
    fingers: int
    scale: float = 1.0
    angle_acc: float = 0.0
    mode: str | None = None  # "pinch" or "rotate"
    fired: bool = False


@dataclass
class ActiveHold:
    fingers: int
    start_ts: float = 0.0
    fired_hold: bool = False


@dataclass
class ActiveTwoFingerScroll:
    dx: float = 0.0
    dy: float = 0.0
    last_ts: float = 0.0
    fired: bool = False


class GestureEngine:
    """Transforms libinput gesture events into semantic desktop/app actions."""

    def __init__(self, config: AppConfig, dispatcher: ActionDispatcher) -> None:
        self.config = config
        self.dispatcher = dispatcher
        self.gesture_map = config.resolved_gestures()

        self._swipe: ActiveSwipe | None = None
        self._pinch: ActivePinch | None = None
        self._hold: ActiveHold | None = None
        self._scroll2: ActiveTwoFingerScroll | None = None
        self._last_fire_ts: float = 0.0
        self._last_2f_fire_ts: float = 0.0

    def reload_config(self, config: AppConfig) -> None:
        self.config = config
        self.gesture_map = config.resolved_gestures()

    def _in_cooldown(self, now: float) -> bool:
        return (now - self._last_fire_ts) * 1000.0 < self.config.thresholds.cooldown_ms

    def _should_yield_to_cosmic_4f(self, fingers: int, direction: str) -> bool:
        """Yield 4-finger workspace-axis swipes to cosmic-comp's native 1:1 animation."""
        if not self.config.respect_cosmic_native_4f or fingers != 4:
            return False
        layout = detect_cosmic_workspace_layout()
        if layout == "vertical" and direction in ("up", "down"):
            return True
        if layout == "horizontal" and direction in ("left", "right"):
            return True
        return False

    def _apply_natural_swipe_dir(self, raw_dir: str, action: str) -> str:
        """
        Align workspace/navigation semantics with natural scrolling.

        libinput reports finger movement direction:
          raw_dir == 'left'  -> fingers moved left
          raw_dir == 'right' -> fingers moved right
          raw_dir == 'up'    -> fingers moved up
          raw_dir == 'down'  -> fingers moved down

        In our gesture map, 'swipe_3_left' means "fingers moved left" (next workspace in
        natural scroll). If natural_swipe is False (traditional/reverse), invert left<->right
        and up<->down for workspace/navigation swipes if desired.
        """
        if self.config.effective_natural_swipe():
            return raw_dir
        # Only invert workspace/scroll-like directions when natural scroll is off
        if action in (
            "cosmic_next_workspace",
            "cosmic_prev_workspace",
            "cosmic_move_to_next_workspace",
            "cosmic_move_to_prev_workspace",
            "browser_back",
            "browser_forward",
        ):
            invert = {"left": "right", "right": "left", "up": "down", "down": "up"}
            return invert.get(raw_dir, raw_dir)
        return raw_dir

    def _fire(self, gesture_key: str, now: float) -> bool:
        action = self.gesture_map.get(gesture_key, "none")
        if not action or action == "none":
            return False
        if self._in_cooldown(now):
            return False
        handled = self.dispatcher.dispatch(action, gesture_label=gesture_key)
        if handled:
            self._last_fire_ts = now
        return handled

    def tick(self, now: float | None = None) -> None:
        """Periodic check for hold gestures that exceed hold_min_ms while fingers stay down."""
        now = now if now is not None else time.monotonic()
        if self._hold is not None and not self._hold.fired_hold:
            elapsed_ms = (now - self._hold.start_ts) * 1000.0
            if elapsed_ms >= self.config.thresholds.hold_min_ms:
                key = f"hold_{self._hold.fingers}"
                self._hold.fired_hold = True
                self._fire(key, now)

    def handle_event(self, ev: dict) -> None:
        etype = ev.get("type")
        now = time.monotonic()

        if etype == "swipe_begin":
            self._hold = None
            self._scroll2 = None
            self._swipe = ActiveSwipe(fingers=int(ev.get("fingers", 0)))

        elif etype == "swipe_update":
            sw = self._swipe
            if sw is None or sw.fired:
                return
            sw.dx += float(ev.get("dx", 0.0))
            sw.dy += float(ev.get("dy", 0.0))
            mag = math.hypot(sw.dx, sw.dy)

            th = self.config.thresholds
            if sw.locked_dir is None and mag >= th.axis_lock_threshold:
                if abs(sw.dx) >= abs(sw.dy):
                    sw.locked_dir = "right" if sw.dx > 0 else "left"
                else:
                    sw.locked_dir = "down" if sw.dy > 0 else "up"

            if sw.locked_dir is not None and mag >= th.swipe_threshold:
                sw.fired = True
                if self._should_yield_to_cosmic_4f(sw.fingers, sw.locked_dir):
                    return
                raw_key = f"swipe_{sw.fingers}_{sw.locked_dir}"
                action_preview = self.gesture_map.get(raw_key, "none")
                eff_dir = self._apply_natural_swipe_dir(sw.locked_dir, action_preview)
                self._fire(f"swipe_{sw.fingers}_{eff_dir}", now)

        elif etype == "swipe_end":
            sw = self._swipe
            self._swipe = None
            if sw is not None and not sw.fired and not ev.get("cancelled", False):
                mag = math.hypot(sw.dx, sw.dy)
                # Catch brisk flicks slightly below live threshold on lift
                if mag >= self.config.thresholds.swipe_threshold * 0.68:
                    direction = sw.locked_dir
                    if direction is None:
                        if abs(sw.dx) >= abs(sw.dy):
                            direction = "right" if sw.dx > 0 else "left"
                        else:
                            direction = "down" if sw.dy > 0 else "up"
                    if not self._should_yield_to_cosmic_4f(sw.fingers, direction):
                        raw_key = f"swipe_{sw.fingers}_{direction}"
                        action_preview = self.gesture_map.get(raw_key, "none")
                        eff_dir = self._apply_natural_swipe_dir(direction, action_preview)
                        self._fire(f"swipe_{sw.fingers}_{eff_dir}", now)

        elif etype == "pinch_begin":
            self._hold = None
            self._scroll2 = None
            self._pinch = ActivePinch(fingers=int(ev.get("fingers", 0)))

        elif etype == "pinch_update":
            pn = self._pinch
            if pn is None or pn.fired:
                return
            pn.scale = float(ev.get("scale", 1.0))
            pn.angle_acc += float(ev.get("angle", 0.0))
            th = self.config.thresholds

            # Decide whether user is rotating or pinching
            if pn.mode is None:
                if abs(pn.angle_acc) >= th.rotate_angle_deg * 0.55 and abs(pn.scale - 1.0) < 0.14:
                    pn.mode = "rotate"
                elif pn.scale <= th.pinch_in_scale or pn.scale >= th.pinch_out_scale:
                    pn.mode = "pinch"

            if pn.mode == "rotate" and abs(pn.angle_acc) >= th.rotate_angle_deg:
                pn.fired = True
                rot_dir = "cw" if pn.angle_acc > 0 else "ccw"
                self._fire(f"rotate_{pn.fingers}_{rot_dir}", now)
            elif pn.mode == "pinch" or (pn.mode is None and (pn.scale <= th.pinch_in_scale or pn.scale >= th.pinch_out_scale)):
                if pn.scale <= th.pinch_in_scale:
                    pn.fired = True
                    self._fire(f"pinch_{pn.fingers}_in", now)
                elif pn.scale >= th.pinch_out_scale:
                    pn.fired = True
                    self._fire(f"pinch_{pn.fingers}_out", now)

        elif etype == "pinch_end":
            self._pinch = None

        elif etype == "hold_begin":
            self._scroll2 = None
            self._hold = ActiveHold(fingers=int(ev.get("fingers", 0)), start_ts=now)

        elif etype == "hold_end":
            hd = self._hold
            self._hold = None
            if hd is None or hd.fired_hold or ev.get("cancelled", False):
                return
            elapsed_ms = (now - hd.start_ts) * 1000.0
            if elapsed_ms <= self.config.thresholds.tap_max_ms:
                self._fire(f"tap_{hd.fingers}", now)
            elif elapsed_ms >= self.config.thresholds.hold_min_ms:
                self._fire(f"hold_{hd.fingers}", now)

        elif etype == "scroll_finger":
            tf = self.config.two_finger_swipe
            if not tf.enabled:
                return
            dx = float(ev.get("dx", 0.0))
            dy = float(ev.get("dy", 0.0))
            # libinput sends (0, 0) to terminate finger scroll
            if dx == 0.0 and dy == 0.0:
                self._scroll2 = None
                return

            if self._scroll2 is None or (now - self._scroll2.last_ts) > 0.25:
                self._scroll2 = ActiveTwoFingerScroll(last_ts=now)
            sc = self._scroll2
            sc.last_ts = now
            if sc.fired:
                return
            sc.dx += dx
            sc.dy += dy

            if (now - self._last_2f_fire_ts) * 1000.0 < tf.cooldown_ms:
                return

            if abs(sc.dx) >= tf.threshold and abs(sc.dx) >= tf.dominance_ratio * max(abs(sc.dy), 1.0):
                sc.fired = True
                # Scroll finger axis obeys natural scroll; map physical swipe left/right
                direction = "right" if sc.dx > 0 else "left"
                action = self.gesture_map.get(f"scroll_2_{direction}", "none")
                if action and action != "none":
                    if self.dispatcher.dispatch(action, gesture_label=f"scroll_2_{direction}"):
                        self._last_2f_fire_ts = now
