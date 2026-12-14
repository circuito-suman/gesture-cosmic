"""Touchpad auto-discovery and libinput event stream reader."""

from __future__ import annotations

import json
import logging
import select
import subprocess
from pathlib import Path
from typing import Iterator

import evdev
from evdev import ecodes as e

LOG = logging.getLogger("gesture-cosmic.reader")

READER_BIN = Path(__file__).resolve().parent.parent / "bin" / "gesture-reader"


def discover_touchpads() -> list[str]:
    """Find all touchpad /dev/input/event* device paths (excluding touchscreens/pens)."""
    touchpads: list[str] = []
    for path in sorted(evdev.list_devices()):
        try:
            dev = evdev.InputDevice(path)
            caps = dev.capabilities()
            props = dev.input_props()
        except OSError:
            continue

        has_mt = e.EV_ABS in caps and any(
            code == e.ABS_MT_POSITION_X for code, _ in caps[e.EV_ABS]
        )
        has_finger = e.EV_KEY in caps and e.BTN_TOOL_FINGER in caps[e.EV_KEY]
        is_direct_touchscreen = e.INPUT_PROP_DIRECT in props

        if has_mt and has_finger and not is_direct_touchscreen:
            LOG.info("Detected touchpad: %s (%s)", path, dev.name)
            touchpads.append(path)
    return touchpads


class LibinputReader:
    """Streams parsed JSON events from the compiled C gesture-reader helper."""

    def __init__(self, devices: list[str], reader_bin: Path = READER_BIN) -> None:
        self.devices = devices
        self.reader_bin = reader_bin
        self._proc: subprocess.Popen[str] | None = None

    def start(self) -> None:
        if not self.reader_bin.exists():
            raise FileNotFoundError(
                f"gesture-reader binary not found at {self.reader_bin}. Run ./install.sh first."
            )
        if not self.devices:
            raise RuntimeError("No touchpad devices found.")

        cmd = [str(self.reader_bin), *self.devices]
        self._proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )

    def stop(self) -> None:
        if self._proc is not None:
            if self._proc.poll() is None:
                self._proc.terminate()
                try:
                    self._proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    self._proc.kill()
            self._proc = None

    def poll_events(self, timeout_sec: float = 0.05) -> Iterator[dict]:
        """Yield parsed JSON events, waking up periodically so hold timers can fire."""
        if self._proc is None or self._proc.stdout is None:
            return
        fd = self._proc.stdout.fileno()
        while self._proc.poll() is None:
            ready, _, _ = select.select([fd], [], [], timeout_sec)
            if not ready:
                yield {"type": "__tick__"}
                continue
            line = self._proc.stdout.readline()
            if not line:
                break
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                LOG.debug("Ignoring non-JSON line: %s", line)
