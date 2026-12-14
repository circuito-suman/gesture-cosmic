"""Action dispatcher: virtual keyboard/mouse via /dev/uinput and COSMIC commands."""

from __future__ import annotations

import logging
import subprocess
import time
from typing import Sequence

import evdev
from evdev import UInput, ecodes as e

from .config import detect_cosmic_workspace_layout

LOG = logging.getLogger("gesture-cosmic.dispatcher")

KEY_ALIASES: dict[str, int] = {
    "super": e.KEY_LEFTMETA,
    "meta": e.KEY_LEFTMETA,
    "win": e.KEY_LEFTMETA,
    "cmd": e.KEY_LEFTMETA,
    "ctrl": e.KEY_LEFTCTRL,
    "control": e.KEY_LEFTCTRL,
    "alt": e.KEY_LEFTALT,
    "shift": e.KEY_LEFTSHIFT,
    "tab": e.KEY_TAB,
    "esc": e.KEY_ESC,
    "escape": e.KEY_ESC,
    "enter": e.KEY_ENTER,
    "return": e.KEY_ENTER,
    "space": e.KEY_SPACE,
    "backspace": e.KEY_BACKSPACE,
    "slash": e.KEY_SLASH,
    "equal": e.KEY_EQUAL,
    "plus": e.KEY_EQUAL,
    "minus": e.KEY_MINUS,
    "left": e.KEY_LEFT,
    "right": e.KEY_RIGHT,
    "up": e.KEY_UP,
    "down": e.KEY_DOWN,
    "pageup": e.KEY_PAGEUP,
    "pagedown": e.KEY_PAGEDOWN,
    "home": e.KEY_HOME,
    "end": e.KEY_END,
    "print": e.KEY_SYSRQ,
    "f1": e.KEY_F1,
    "f2": e.KEY_F2,
    "f3": e.KEY_F3,
    "f4": e.KEY_F4,
    "f5": e.KEY_F5,
    "f6": e.KEY_F6,
    "f7": e.KEY_F7,
    "f8": e.KEY_F8,
    "f9": e.KEY_F9,
    "f10": e.KEY_F10,
    "f11": e.KEY_F11,
    "f12": e.KEY_F12,
    "xf86audioraisevolume": e.KEY_VOLUMEUP,
    "xf86audiolowervolume": e.KEY_VOLUMEDOWN,
    "xf86audiomute": e.KEY_MUTE,
    "xf86audiomicmute": e.KEY_MICMUTE,
    "xf86monbrightnessup": e.KEY_BRIGHTNESSUP,
    "xf86monbrightnessdown": e.KEY_BRIGHTNESSDOWN,
    "xf86audioplay": e.KEY_PLAYPAUSE,
    "xf86audionext": e.KEY_NEXTSONG,
    "xf86audioprev": e.KEY_PREVIOUSSONG,
    "0": e.KEY_0,
    "1": e.KEY_1,
    "2": e.KEY_2,
    "3": e.KEY_3,
    "4": e.KEY_4,
    "5": e.KEY_5,
    "6": e.KEY_6,
    "7": e.KEY_7,
    "8": e.KEY_8,
    "9": e.KEY_9,
}

# Add a-z
for _ch in "abcdefghijklmnopqrstuvwxyz":
    KEY_ALIASES[_ch] = getattr(e, f"KEY_{_ch.upper()}")


def _all_supported_keys() -> list[int]:
    keys = set(KEY_ALIASES.values())
    keys.update(
        {
            e.BTN_LEFT,
            e.BTN_RIGHT,
            e.BTN_MIDDLE,
            e.KEY_LEFTMETA,
            e.KEY_RIGHTMETA,
            e.KEY_LEFTCTRL,
            e.KEY_RIGHTCTRL,
            e.KEY_LEFTALT,
            e.KEY_RIGHTALT,
            e.KEY_LEFTSHIFT,
            e.KEY_RIGHTSHIFT,
        }
    )
    return sorted(keys)


def parse_key_combo(combo: str) -> list[int]:
    codes: list[int] = []
    for part in combo.split("+"):
        token = part.strip().lower()
        if not token:
            continue
        code = KEY_ALIASES.get(token)
        if code is None:
            raise ValueError(f"Unknown key token '{part}' in combo '{combo}'")
        codes.append(code)
    if not codes:
        raise ValueError(f"Empty key combo '{combo}'")
    return codes


class ActionDispatcher:
    """Executes COSMIC, desktop, and app actions via UInput or async subprocess."""

    def __init__(self, dry_run: bool = False, osd_notifications: bool = False) -> None:
        self.dry_run = dry_run
        self.osd_notifications = osd_notifications
        self._uinput: UInput | None = None
        if not dry_run:
            self._uinput = UInput(
                events={e.EV_KEY: _all_supported_keys()},
                name="gesture-cosmic-uinput",
                vendor=0x1209,
                product=0x0001,
            )
            # Brief settle so compositor registers the virtual device on startup
            time.sleep(0.15)

    def close(self) -> None:
        if self._uinput is not None:
            try:
                self._uinput.close()
            except Exception:
                pass
            self._uinput = None

    def send_keys(self, keycodes: Sequence[int]) -> None:
        if not keycodes:
            return
        if self.dry_run or self._uinput is None:
            LOG.info("[dry-run] keys: %s", keycodes)
            return

        mods = keycodes[:-1]
        main_key = keycodes[-1]

        for m in mods:
            self._uinput.write(e.EV_KEY, m, 1)
            self._uinput.syn()
        if mods:
            time.sleep(0.010)

        self._uinput.write(e.EV_KEY, main_key, 1)
        self._uinput.syn()
        time.sleep(0.012)

        self._uinput.write(e.EV_KEY, main_key, 0)
        self._uinput.syn()
        if mods:
            time.sleep(0.008)

        for m in reversed(mods):
            self._uinput.write(e.EV_KEY, m, 0)
            self._uinput.syn()

    def send_click(self, button_code: int) -> None:
        if self.dry_run or self._uinput is None:
            LOG.info("[dry-run] click: %s", button_code)
            return
        self._uinput.write(e.EV_KEY, button_code, 1)
        self._uinput.syn()
        time.sleep(0.010)
        self._uinput.write(e.EV_KEY, button_code, 0)
        self._uinput.syn()

    def spawn_cmd(self, cmd: str) -> None:
        if self.dry_run:
            LOG.info("[dry-run] cmd: %s", cmd)
            return
        try:
            subprocess.Popen(
                ["/bin/sh", "-c", cmd],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except Exception as exc:
            LOG.warning("Failed to run command %r: %s", cmd, exc)

    def notify(self, title: str, body: str = "") -> None:
        if not self.osd_notifications or self.dry_run:
            return
        try:
            subprocess.Popen(
                ["notify-send", "-t", "900", "-a", "gesture-cosmic", title, body],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except Exception:
            pass

    def dispatch(self, action: str, gesture_label: str = "") -> bool:
        """Dispatch a semantic action, 'key:...', or 'cmd:...'. Returns True if handled."""
        action = (action or "").strip()
        if not action or action == "none":
            return False

        LOG.info("Gesture %-18s -> %s", gesture_label, action)

        if action.startswith("key:"):
            combo = action[4:].strip()
            try:
                self.send_keys(parse_key_combo(combo))
                return True
            except ValueError as exc:
                LOG.warning("%s", exc)
                return False

        if action.startswith("cmd:"):
            self.spawn_cmd(action[4:].strip())
            return True

        layout = detect_cosmic_workspace_layout()
        next_ws_key = e.KEY_DOWN if layout == "vertical" else e.KEY_RIGHT
        prev_ws_key = e.KEY_UP if layout == "vertical" else e.KEY_LEFT

        semantic_keys: dict[str, list[int]] = {
            "cosmic_overview": [e.KEY_LEFTMETA, e.KEY_W],
            "cosmic_overview_or_apps": [e.KEY_LEFTMETA, e.KEY_W],
            "cosmic_escape_or_overview": [e.KEY_ESC],
            "cosmic_app_library": [e.KEY_LEFTMETA, e.KEY_A],
            "cosmic_launcher": [e.KEY_LEFTMETA, e.KEY_SLASH],
            "cosmic_window_switcher_next": [e.KEY_LEFTALT, e.KEY_TAB],
            "cosmic_window_switcher_prev": [e.KEY_LEFTALT, e.KEY_LEFTSHIFT, e.KEY_TAB],
            "cosmic_next_workspace": [e.KEY_LEFTMETA, e.KEY_LEFTCTRL, next_ws_key],
            "cosmic_prev_workspace": [e.KEY_LEFTMETA, e.KEY_LEFTCTRL, prev_ws_key],
            "cosmic_move_to_next_workspace": [
                e.KEY_LEFTMETA,
                e.KEY_LEFTSHIFT,
                e.KEY_LEFTCTRL,
                next_ws_key,
            ],
            "cosmic_move_to_prev_workspace": [
                e.KEY_LEFTMETA,
                e.KEY_LEFTSHIFT,
                e.KEY_LEFTCTRL,
                prev_ws_key,
            ],
            "cosmic_last_workspace": [e.KEY_LEFTMETA, e.KEY_0],
            "cosmic_maximize": [e.KEY_LEFTMETA, e.KEY_M],
            "cosmic_fullscreen": [e.KEY_LEFTMETA, e.KEY_F11],
            "cosmic_close_window": [e.KEY_LEFTMETA, e.KEY_Q],
            "cosmic_toggle_floating": [e.KEY_LEFTMETA, e.KEY_G],
            "cosmic_toggle_tiling": [e.KEY_LEFTMETA, e.KEY_Y],
            "cosmic_toggle_stacking": [e.KEY_LEFTMETA, e.KEY_S],
            "cosmic_focus_left": [e.KEY_LEFTMETA, e.KEY_LEFT],
            "cosmic_focus_right": [e.KEY_LEFTMETA, e.KEY_RIGHT],
            "cosmic_focus_up": [e.KEY_LEFTMETA, e.KEY_UP],
            "cosmic_focus_down": [e.KEY_LEFTMETA, e.KEY_DOWN],
            "cosmic_zoom_in": [e.KEY_LEFTMETA, e.KEY_EQUAL],
            "cosmic_zoom_out": [e.KEY_LEFTMETA, e.KEY_MINUS],
            "cosmic_screenshot": [e.KEY_SYSRQ],
            "cosmic_lock": [e.KEY_LEFTMETA, e.KEY_ESC],
            "cosmic_escape": [e.KEY_ESC],
            "browser_back": [e.KEY_LEFTALT, e.KEY_LEFT],
            "browser_forward": [e.KEY_LEFTALT, e.KEY_RIGHT],
            "tab_next": [e.KEY_LEFTCTRL, e.KEY_TAB],
            "tab_prev": [e.KEY_LEFTCTRL, e.KEY_LEFTSHIFT, e.KEY_TAB],
            "app_zoom_in": [e.KEY_LEFTCTRL, e.KEY_EQUAL],
            "app_zoom_out": [e.KEY_LEFTCTRL, e.KEY_MINUS],
            "volume_up": [e.KEY_VOLUMEUP],
            "volume_down": [e.KEY_VOLUMEDOWN],
            "volume_mute": [e.KEY_MUTE],
            "brightness_up": [e.KEY_BRIGHTNESSUP],
            "brightness_down": [e.KEY_BRIGHTNESSDOWN],
            "media_play_pause": [e.KEY_PLAYPAUSE],
            "media_next": [e.KEY_NEXTSONG],
            "media_prev": [e.KEY_PREVIOUSSONG],
        }

        if action == "middle_click":
            self.send_click(e.BTN_MIDDLE)
            return True

        keys = semantic_keys.get(action)
        if keys is not None:
            self.send_keys(keys)
            return True

        LOG.warning("Unknown action '%s' for gesture '%s'", action, gesture_label)
        return False
