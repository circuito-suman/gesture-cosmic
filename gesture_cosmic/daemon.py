"""Main daemon & CLI runner for gesture-cosmic."""

from __future__ import annotations

import argparse
import logging
import signal
import sys
import time
from pathlib import Path

from .config import (
    DEFAULT_CONFIG_PATH,
    detect_cosmic_natural_scroll,
    detect_cosmic_workspace_layout,
    load_config,
)
from .dispatcher import ActionDispatcher
from .engine import GestureEngine
from .input_reader import LibinputReader, discover_touchpads
from .presets import PROFILES

LOG = logging.getLogger("gesture-cosmic")


def run_daemon(
    config_path: str | None = None,
    dry_run: bool = False,
    monitor: bool = False,
    profile_override: str | None = None,
) -> int:
    cfg = load_config(config_path)
    if profile_override:
        if profile_override not in PROFILES:
            LOG.error("Unknown profile %r. Available: %s", profile_override, ", ".join(PROFILES))
            return 2
        cfg.profile = profile_override

    devices = cfg.devices or discover_touchpads()
    if not devices:
        LOG.error("No touchpad detected on /dev/input/event*. Make sure user is in 'input' group.")
        return 1

    layout = detect_cosmic_workspace_layout()
    nat = cfg.effective_natural_swipe()
    LOG.info(
        "Starting gesture-cosmic | profile=%s | layout=%s | natural_swipe=%s | native_4f_yield=%s | devices=%s",
        cfg.profile,
        layout,
        nat,
        cfg.respect_cosmic_native_4f,
        devices,
    )

    dispatcher = ActionDispatcher(dry_run=dry_run, osd_notifications=cfg.osd_notifications)
    engine = GestureEngine(cfg, dispatcher)
    reader = LibinputReader(devices)

    stopping = False

    def _on_signal(signum: int, _frame) -> None:
        nonlocal stopping
        LOG.info("Received signal %d, shutting down...", signum)
        stopping = True
        reader.stop()

    def _on_reload(signum: int, _frame) -> None:
        LOG.info("Received SIGHUP, reloading config...")
        new_cfg = load_config(config_path)
        engine.reload_config(new_cfg)

    signal.signal(signal.SIGINT, _on_signal)
    signal.signal(signal.SIGTERM, _on_signal)
    signal.signal(signal.SIGHUP, _on_reload)

    try:
        reader.start()
        for ev in reader.poll_events(timeout_sec=0.05):
            if stopping:
                break
            if ev.get("type") == "__tick__":
                engine.tick()
                continue
            if monitor:
                etype = ev.get("type", "")
                if etype not in ("swipe_update", "pinch_update", "scroll_finger"):
                    LOG.info("EVENT: %s", ev)
            engine.handle_event(ev)
    finally:
        reader.stop()
        dispatcher.close()

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="gesture-cosmic",
        description="GNOME & macOS multi-touch touchpad gestures for COSMIC Desktop (Wayland)",
    )
    parser.add_argument("-c", "--config", default=str(DEFAULT_CONFIG_PATH), help="Path to config.yaml")
    parser.add_argument(
        "-p", "--profile", choices=sorted(PROFILES.keys()), help="Override gesture profile"
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Recognize gestures and log actions without injecting keys"
    )
    parser.add_argument(
        "--monitor", action="store_true", help="Log raw begin/end gesture events for debugging"
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging")
    parser.add_argument(
        "--list-devices", action="store_true", help="List auto-detected touchpad devices and exit"
    )
    parser.add_argument(
        "--show-cosmic-state", action="store_true", help="Show detected COSMIC workspace/touchpad settings"
    )

    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    if args.list_devices:
        for dev in discover_touchpads():
            print(dev)
        return 0

    if args.show_cosmic_state:
        print(f"workspace_layout: {detect_cosmic_workspace_layout()}")
        print(f"natural_scroll:   {detect_cosmic_natural_scroll()}")
        print(f"touchpads:        {discover_touchpads()}")
        return 0

    return run_daemon(
        config_path=args.config,
        dry_run=args.dry_run,
        monitor=args.monitor,
        profile_override=args.profile,
    )


if __name__ == "__main__":
    sys.exit(main())
