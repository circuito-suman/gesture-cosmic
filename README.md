# gesture-cosmic

<p align="center">
  <strong>GNOME &amp; macOS multi-touch touchpad gestures for System76 COSMIC Desktop on Wayland</strong>
</p>

<p align="center">
  <img alt="Desktop" src="https://img.shields.io/badge/Desktop-COSMIC%20Wayland-blue?style=flat-square" />
  <img alt="Input" src="https://img.shields.io/badge/Input-libinput%20%2B%20uinput-orange?style=flat-square" />
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-green?style=flat-square" />
  <img alt="License" src="https://img.shields.io/badge/License-MIT-lightgrey?style=flat-square" />
</p>

---

**gesture-cosmic** adds full **GNOME** and **macOS**-style multi-touch touchpad gestures (3/4/5-finger swipes, pinches, rotations, holds, and taps) to **COSMIC Desktop (`cosmic-comp`)** on Wayland—without patching the compositor or requiring `ydotoold`.

## Features

- **Native `libinput` gesture decoding**: Uses a lightweight C helper ([`csrc/gesture_reader.c`](csrc/gesture_reader.c)) reading `/dev/input/event*` non-destructively (no `EVIOCGRAB`), so COSMIC keeps all built-in touchpad behavior.
- **Zero-daemon `/dev/uinput` injection**: Dispatches COSMIC shortcuts and application key chords directly via `python3-evdev` `UInput`.
- **Conflict-free with `cosmic-comp`**: Automatically detects COSMIC's live `workspace_layout` (`Vertical` vs `Horizontal`) and `natural_scroll` from `~/.config/cosmic/com.system76.CosmicComp/v1/`, yielding 4-finger workspace-axis swipes to `cosmic-comp`'s native 1:1 smooth animation so nothing double-fires.
- **Three built-in profiles**:
  - `hybrid` *(default)* — Best of GNOME + macOS + native COSMIC
  - `gnome` — GNOME 40–47 touchpad workflow adapted to COSMIC
  - `macos` — macOS Trackpad workflow adapted to COSMIC
- **Fully customizable**: Remap any gesture in [`config.yaml`](config.yaml) to semantic COSMIC actions, `key:<MOD+KEY>` chords, or `cmd:<shell command>`.

## Architecture

```text
Touchpad (/dev/input/event*)
   │
   ├──► cosmic-comp (Wayland compositor: 2f scroll, 2f app pinch, native 4f workspace swipe)
   │
   └──► bin/gesture-reader (C / libinput read-only stream)
             │ JSON events (swipe, pinch, rotate, hold, scroll_finger)
             ▼
        gesture_cosmic.engine (thresholds, axis lock, natural scroll, 4f native yield)
             │ semantic action / key chord / command
             ▼
        gesture_cosmic.dispatcher (/dev/uinput virtual keyboard & mouse) ──► cosmic-comp / apps
```

## Prerequisites

- **OS**: Linux running **COSMIC Desktop** on Wayland (tested on Ubuntu 24.04 LTS + `cosmic-comp 1.0.0`)
- **Packages**: `gcc`, `libinput-dev` (`libinput10`), `python3`, `python3-evdev`, `python3-yaml`
- **Permissions**: Your user must belong to the `input` group so it can read `/dev/input/event*` and write to `/dev/uinput`:
  ```bash
  sudo usermod -aG input "$USER"
  # Log out and back in if you were just added to the input group
  ```

On Ubuntu / Debian:
```bash
sudo apt install -y gcc libinput-dev python3-evdev python3-yaml
```

## Quick Install

```bash
git clone https://github.com/circuito-suman/gesture-cosmic.git
cd gesture-cosmic
./install.sh
```

`install.sh` will:
1. Compile `csrc/gesture_reader.c` to `bin/gesture-reader`
2. Verify Python dependencies (`evdev`, `yaml`) and `input` group membership
3. Symlink `gesture-cosmic` into `~/.local/bin/gesture-cosmic`
4. Install and enable `gesture-cosmic.service` under `systemd --user`

## Gesture Cheat Sheet

### `hybrid` Profile (Default — GNOME + macOS)

| Gesture | Action | Notes |
|---|---|---|
| **2-Finger Scroll / Pinch** | Smooth Scroll & In-App Zoom | Handled natively by `cosmic-comp` |
| **3-Finger Swipe Up** | Workspace Overview (`Super+w`) | GNOME Overview / macOS Mission Control |
| **3-Finger Swipe Down** | Window Switcher (`Alt+Tab`) | macOS App Exposé |
| **3-Finger Swipe Left / Right** | Previous / Next Workspace | Layout-aware (`Super+Ctrl+Up/Down` or `Left/Right`) |
| **4-Finger Swipe (Workspace Axis)** | **Native 1:1 Workspace Switch** | Automatically yields to `cosmic-comp` |
| **4-Finger Swipe (Perpendicular Axis)** | Browser / File Manager Back & Forward (`Alt+Left` / `Alt+Right`) | macOS navigation |
| **4-Finger Pinch In** | App Library (`Super+a`) | macOS Launchpad |
| **4-Finger Pinch Out (Spread)** | Empty Desktop Workspace (`Super+0`) | macOS Show Desktop |
| **3-Finger Pinch Out / In** | Maximize (`Super+m`) / Toggle Floating (`Super+g`) | Window management |
| **3-Finger Rotate CW / CCW** | Next / Previous Tab (`Ctrl+Tab` / `Ctrl+Shift+Tab`) | macOS trackpad rotate |
| **4-Finger Rotate CW / CCW** | Volume Up / Down | Media control |
| **3-Finger Hold / 4-Finger Tap** | COSMIC Launcher (`Super+/`) | macOS Spotlight |
| **5-Finger Swipe Up / Down** | Fullscreen (`Super+F11`) / Screenshot (`Print`) | Power gestures |
| **5-Finger Swipe Left / Right** | Move Window to Prev / Next Workspace | Power gestures |
| **5-Finger Pinch In / Out** | Lock Screen (`Super+Esc`) / Overview (`Super+w`) | Power gestures |

<details>
<summary><strong><code>gnome</code> and <code>macos</code> profiles</strong></summary>

- **`gnome`**:
  - 3-Finger Swipe Up/Down: Overview (`Super+w`) / Escape
  - 3-Finger Swipe Left/Right: Previous / Next Workspace
  - 4-Finger Swipe Left/Right: Window Switcher (`Alt+Shift+Tab` / `Alt+Tab`)
  - 3-Finger Pinch In/Out: Desktop Zoom Out / In (`Super+-` / `Super+=`)
  - 4-Finger Pinch In/Out: App Library (`Super+a`) / Overview (`Super+w`)
- **`macos`**:
  - 3-Finger Swipe Up/Down: Mission Control (`Super+w`) / Window Switcher (`Alt+Tab`)
  - 3-Finger Swipe Left/Right: Browser Back / Forward (`Alt+Left` / `Alt+Right`)
  - 4-Finger Swipe: Workspace Switching (yields on active workspace axis, sends workspace shortcuts on perpendicular axis)
  - 4-Finger Pinch In/Out: Launchpad (`Super+a`) / Empty Desktop (`Super+0`)
  - 3-Finger Hold / 4-Finger Tap: Spotlight (`Super+/`)

</details>

## CLI Usage

```bash
gesture-cosmic status          # Check systemd user service status
gesture-cosmic logs            # Follow live service logs
gesture-cosmic test            # Dry-run + monitor raw detected gestures (no keys injected)
gesture-cosmic show-state      # Show detected touchpad(s) & COSMIC layout/scroll config
gesture-cosmic profile gnome   # Switch profile: hybrid | gnome | macos
gesture-cosmic start | stop | restart
```

## Configuration

Edit [`config.yaml`](config.yaml) and run `gesture-cosmic restart`:

```yaml
profile: hybrid
natural_swipe: null            # null = match COSMIC Settings automatically
respect_cosmic_native_4f: true # yield 4f workspace-axis swipes to cosmic-comp
osd_notifications: false

two_finger_swipe:
  enabled: false               # set true for 2-finger flick Alt+Left / Alt+Right

gestures:
  swipe_3_down: cosmic_escape
  pinch_4_out: key:Super+0
  hold_3: cmd:cosmic-term
```

<details>
<summary><strong>All supported action names</strong></summary>

- **COSMIC**: `cosmic_overview`, `cosmic_app_library`, `cosmic_launcher`, `cosmic_window_switcher_next`, `cosmic_window_switcher_prev`, `cosmic_next_workspace`, `cosmic_prev_workspace`, `cosmic_move_to_next_workspace`, `cosmic_move_to_prev_workspace`, `cosmic_last_workspace`, `cosmic_maximize`, `cosmic_fullscreen`, `cosmic_close_window`, `cosmic_toggle_floating`, `cosmic_toggle_tiling`, `cosmic_toggle_stacking`, `cosmic_focus_left`, `cosmic_focus_right`, `cosmic_focus_up`, `cosmic_focus_down`, `cosmic_zoom_in`, `cosmic_zoom_out`, `cosmic_screenshot`, `cosmic_lock`, `cosmic_escape`
- **Apps & Media**: `browser_back`, `browser_forward`, `tab_next`, `tab_prev`, `app_zoom_in`, `app_zoom_out`, `volume_up`, `volume_down`, `volume_mute`, `brightness_up`, `brightness_down`, `media_play_pause`, `media_next`, `media_prev`, `middle_click`, `none`
- **Custom**: `key:<MOD+KEY>` (e.g. `key:Super+Shift+q`), `cmd:<shell command>`

</details>

## Uninstall / Disable

```bash
systemctl --user disable --now gesture-cosmic.service
rm -f ~/.config/systemd/user/gesture-cosmic.service ~/.local/bin/gesture-cosmic
systemctl --user daemon-reload
```

## License

[MIT](LICENSE)
