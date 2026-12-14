#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "[1/4] Building C libinput gesture-reader..."
mkdir -p "$ROOT/bin"
gcc -O2 -Wall -Wextra -Werror "$ROOT/csrc/gesture_reader.c" -o "$ROOT/bin/gesture-reader" -linput

echo "[2/4] Checking permissions & Python deps..."
python3 -c "import evdev, yaml" >/dev/null
if ! id -nG | tr ' ' '\n' | grep -qx input; then
    echo "WARNING: current user is not in 'input' group."
    echo "Run: sudo usermod -aG input \$USER  (then log out and back in)"
fi
chmod +x "$ROOT/gesture-cosmic"

echo "[3/4] Installing CLI symlink to ~/.local/bin/gesture-cosmic..."
mkdir -p "$HOME/.local/bin"
ln -sf "$ROOT/gesture-cosmic" "$HOME/.local/bin/gesture-cosmic"

echo "[4/4] Installing & starting systemd user service..."
mkdir -p "$HOME/.config/systemd/user"
sed "s|__REPO_DIR__|$ROOT|g" "$ROOT/systemd/gesture-cosmic.service" > "$HOME/.config/systemd/user/gesture-cosmic.service"
systemctl --user daemon-reload
systemctl --user enable --now gesture-cosmic.service

echo ""
echo "Done! Status:"
systemctl --user status gesture-cosmic.service --no-pager -l || true
