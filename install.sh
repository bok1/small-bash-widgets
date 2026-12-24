#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${HOME}/.local/bin"
EE_INPUT_DIR="${HOME}/.config/easyeffects/input"

mkdir -p "${BIN_DIR}"
ln -sf "${REPO_DIR}/mic-tui/mic-tui" "${BIN_DIR}/mic-tui"
ln -sf "${REPO_DIR}/mic-tui/rode-mic-test" "${BIN_DIR}/rode-mic-test"
ln -sf "${REPO_DIR}/cam-tui/cam-tui" "${BIN_DIR}/cam-tui"
ln -sf "${REPO_DIR}/bam-tui/bam-tui" "${BIN_DIR}/bam-tui"
ln -sf "${REPO_DIR}/render-tui/render-tui" "${BIN_DIR}/render-tui"
ln -sf "${REPO_DIR}/dorado-tui/dorado-tui" "${BIN_DIR}/dorado-tui"
ln -sf "${REPO_DIR}/align-tui/align-tui" "${BIN_DIR}/align-tui"
chmod +x "${REPO_DIR}/mic-tui/mic-tui" "${REPO_DIR}/mic-tui/rode-mic-test" "${REPO_DIR}/cam-tui/cam-tui" "${REPO_DIR}/bam-tui/bam-tui" "${REPO_DIR}/render-tui/render-tui" "${REPO_DIR}/dorado-tui/dorado-tui" "${REPO_DIR}/align-tui/align-tui"

if command -v easyeffects >/dev/null 2>&1 || [ -d "${HOME}/.config/easyeffects" ]; then
    mkdir -p "${EE_INPUT_DIR}"
    cp -f "${REPO_DIR}/mic-tui/presets/RODE-NT-USB-Studio.json" "${EE_INPUT_DIR}/RODE-NT-USB-Studio.json"
    echo "Installed EasyEffects preset -> ${EE_INPUT_DIR}/RODE-NT-USB-Studio.json"
fi

echo "Linked widgets into ${BIN_DIR}:"
echo "  mic-tui       -> ${REPO_DIR}/mic-tui/mic-tui"
echo "  rode-mic-test -> ${REPO_DIR}/mic-tui/rode-mic-test"
echo "  cam-tui       -> ${REPO_DIR}/cam-tui/cam-tui"
echo "  bam-tui       -> ${REPO_DIR}/bam-tui/bam-tui"
echo "  render-tui    -> ${REPO_DIR}/render-tui/render-tui"
echo "  dorado-tui    -> ${REPO_DIR}/dorado-tui/dorado-tui"
echo "  align-tui     -> ${REPO_DIR}/align-tui/align-tui"
echo ""
echo "Run 'mic-tui', 'cam-tui --kitty', 'bam-tui --demo', 'render-tui <dir> --kitty', 'dorado-tui [dir]', or 'align-tui'!"
