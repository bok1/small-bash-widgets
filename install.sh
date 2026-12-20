#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${HOME}/.local/bin"
EE_INPUT_DIR="${HOME}/.config/easyeffects/input"

mkdir -p "${BIN_DIR}"
ln -sf "${REPO_DIR}/mic-tui/mic-tui" "${BIN_DIR}/mic-tui"
ln -sf "${REPO_DIR}/mic-tui/rode-mic-test" "${BIN_DIR}/rode-mic-test"
chmod +x "${REPO_DIR}/mic-tui/mic-tui" "${REPO_DIR}/mic-tui/rode-mic-test"

if command -v easyeffects >/dev/null 2>&1 || [ -d "${HOME}/.config/easyeffects" ]; then
    mkdir -p "${EE_INPUT_DIR}"
    cp -f "${REPO_DIR}/mic-tui/presets/RODE-NT-USB-Studio.json" "${EE_INPUT_DIR}/RODE-NT-USB-Studio.json"
    echo "Installed EasyEffects preset -> ${EE_INPUT_DIR}/RODE-NT-USB-Studio.json"
fi

echo "Linked widgets into ${BIN_DIR}:"
echo "  mic-tui       -> ${REPO_DIR}/mic-tui/mic-tui"
echo "  rode-mic-test -> ${REPO_DIR}/mic-tui/rode-mic-test"
echo ""
echo "Run 'mic-tui' in any terminal to start!"
