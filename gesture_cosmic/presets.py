"""Preset gesture profiles (Hybrid GNOME+macOS, GNOME, macOS) for COSMIC Desktop."""

from __future__ import annotations

# Built-in gesture profiles.
# Keys:
#   swipe_<fingers>_<dir>   (fingers: 3, 4, 5; dir: up, down, left, right)
#   pinch_<fingers>_in      (fingers: 2, 3, 4, 5)
#   pinch_<fingers>_out
#   rotate_<fingers>_cw     (fingers: 2, 3, 4)
#   rotate_<fingers>_ccw
#   hold_<fingers>          (fingers: 3, 4, 5)
#   tap_<fingers>           (fingers: 3, 4, 5)
#   scroll_2_left / scroll_2_right (optional 2-finger horizontal flick)

PROFILES: dict[str, dict[str, str]] = {
    # Hybrid: Combines GNOME's 3-finger overview/workspaces with macOS's
    # Launchpad/Show-Desktop pinches, App Expose, Spotlight, & Back/Forward,
    # while yielding smoothly to COSMIC's native 4-finger workspace swipe.
    "hybrid": {
        # 3-finger swipes (GNOME + macOS Mission Control)
        "swipe_3_up": "cosmic_overview",
        "swipe_3_down": "cosmic_window_switcher_next",
        "swipe_3_left": "cosmic_next_workspace",
        "swipe_3_right": "cosmic_prev_workspace",
        # 4-finger swipes:
        # Note: along COSMIC's workspace axis (up/down in Vertical, left/right in Horizontal),
        # cosmic-comp natively handles 1:1 animated workspace switching when
        # respect_cosmic_native_4f is true. The perpendicular axis handles browser/app nav!
        "swipe_4_up": "cosmic_prev_workspace",
        "swipe_4_down": "cosmic_next_workspace",
        "swipe_4_left": "browser_back",
        "swipe_4_right": "browser_forward",
        # 5-finger swipes (Power user)
        "swipe_5_up": "cosmic_fullscreen",
        "swipe_5_down": "cosmic_screenshot",
        "swipe_5_left": "cosmic_move_to_prev_workspace",
        "swipe_5_right": "cosmic_move_to_next_workspace",
        # Pinches
        # 2-finger pinch is natively forwarded by cosmic-comp to apps (Zoom in browser/PDFs)
        "pinch_2_in": "none",
        "pinch_2_out": "none",
        # 3-finger pinch: Window Maximize / Toggle Floating (macOS/GNOME feel)
        "pinch_3_in": "cosmic_toggle_floating",
        "pinch_3_out": "cosmic_maximize",
        # 4-finger pinch: macOS Launchpad (App Library) & Show Desktop (Empty Workspace)
        "pinch_4_in": "cosmic_app_library",
        "pinch_4_out": "cosmic_last_workspace",
        # 5-finger pinch
        "pinch_5_in": "cosmic_lock",
        "pinch_5_out": "cosmic_overview",
        # Rotations (macOS trackpad rotate)
        "rotate_3_cw": "tab_next",
        "rotate_3_ccw": "tab_prev",
        "rotate_4_cw": "volume_up",
        "rotate_4_ccw": "volume_down",
        # Multi-finger taps & holds
        "tap_3": "none",  # libinput LeftRightMiddle already handles 3-finger tap = middle click
        "tap_4": "cosmic_launcher",  # macOS Spotlight / COSMIC Launcher
        "hold_3": "cosmic_launcher",
        "hold_4": "cosmic_overview",
        # Optional 2-finger flick navigation (disabled by default to protect horizontal scroll)
        "scroll_2_left": "browser_back",
        "scroll_2_right": "browser_forward",
    },
    # Pure GNOME 40-47 touchpad experience adapted to COSMIC
    "gnome": {
        "swipe_3_up": "cosmic_overview_or_apps",
        "swipe_3_down": "cosmic_escape_or_overview",
        "swipe_3_left": "cosmic_next_workspace",
        "swipe_3_right": "cosmic_prev_workspace",
        "swipe_4_up": "cosmic_prev_workspace",
        "swipe_4_down": "cosmic_next_workspace",
        "swipe_4_left": "cosmic_window_switcher_prev",
        "swipe_4_right": "cosmic_window_switcher_next",
        "swipe_5_up": "cosmic_app_library",
        "swipe_5_down": "cosmic_screenshot",
        "swipe_5_left": "cosmic_move_to_prev_workspace",
        "swipe_5_right": "cosmic_move_to_next_workspace",
        "pinch_2_in": "none",
        "pinch_2_out": "none",
        "pinch_3_in": "cosmic_zoom_out",
        "pinch_3_out": "cosmic_zoom_in",
        "pinch_4_in": "cosmic_app_library",
        "pinch_4_out": "cosmic_overview",
        "pinch_5_in": "cosmic_lock",
        "pinch_5_out": "cosmic_overview",
        "rotate_3_cw": "none",
        "rotate_3_ccw": "none",
        "rotate_4_cw": "none",
        "rotate_4_ccw": "none",
        "tap_3": "none",
        "tap_4": "cosmic_launcher",
        "hold_3": "none",
        "hold_4": "cosmic_overview",
        "scroll_2_left": "browser_back",
        "scroll_2_right": "browser_forward",
    },
    # Pure macOS trackpad experience adapted to COSMIC
    "macos": {
        # Mission Control (3f up), App Expose (3f down), Back/Forward (3f L/R)
        "swipe_3_up": "cosmic_overview",
        "swipe_3_down": "cosmic_window_switcher_next",
        "swipe_3_left": "browser_back",
        "swipe_3_right": "browser_forward",
        # Spaces (4f)
        "swipe_4_up": "cosmic_prev_workspace",
        "swipe_4_down": "cosmic_next_workspace",
        "swipe_4_left": "cosmic_prev_workspace",
        "swipe_4_right": "cosmic_next_workspace",
        # 5f
        "swipe_5_up": "cosmic_fullscreen",
        "swipe_5_down": "cosmic_screenshot",
        "swipe_5_left": "cosmic_move_to_prev_workspace",
        "swipe_5_right": "cosmic_move_to_next_workspace",
        # Pinches: Launchpad (4f pinch in), Show Desktop (4f pinch out)
        "pinch_2_in": "none",
        "pinch_2_out": "none",
        "pinch_3_in": "cosmic_toggle_floating",
        "pinch_3_out": "cosmic_maximize",
        "pinch_4_in": "cosmic_app_library",
        "pinch_4_out": "cosmic_last_workspace",
        "pinch_5_in": "cosmic_lock",
        "pinch_5_out": "cosmic_last_workspace",
        # Rotations
        "rotate_3_cw": "tab_next",
        "rotate_3_ccw": "tab_prev",
        "rotate_4_cw": "volume_up",
        "rotate_4_ccw": "volume_down",
        # Spotlight / Look up
        "tap_3": "none",
        "tap_4": "cosmic_launcher",
        "hold_3": "cosmic_launcher",
        "hold_4": "cosmic_app_library",
        "scroll_2_left": "browser_back",
        "scroll_2_right": "browser_forward",
    },
}
