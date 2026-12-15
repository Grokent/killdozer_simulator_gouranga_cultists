#!/usr/bin/env bash
# Launcher for the Gouranga Cultists sideload mod.
#
# Works standalone:
#   ./run.sh [game arguments]
# and as a Steam launch option:
#   "/full/path/to/run.sh" %command%
set -euo pipefail

ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"

DEFAULT_GAME_DIR="${KILLDOZER_GAME_DIR:-$HOME/.local/share/Steam/steamapps/common/KILLDOZER SIMULATOR}"
BIN="${KILLDOZER_BIN:-$DEFAULT_GAME_DIR/killdozer_simulator.x86_64}"
ARGS=("$@")

# Steam substitutes %command% with the game executable followed by arguments.
if [ "${#ARGS[@]}" -ge 1 ]; then
  first="${ARGS[0]}"
  first_base="${first##*/}"
  case "$first_base" in
    killdozer_simulator*)
      if [ -f "$first" ] && [ -x "$first" ]; then
        BIN="$first"
        ARGS=("${ARGS[@]:1}")
      fi
      ;;
  esac
fi

if [ ! -x "$BIN" ]; then
  echo "[gouranga-cultists-mod] game executable not found: $BIN" >&2
  echo "Set KILLDOZER_GAME_DIR or KILLDOZER_BIN to your KILLDOZER SIMULATOR install." >&2
  exit 1
fi

GAME_DIR="$(cd "$(dirname "$BIN")" && pwd)"
BIN="$GAME_DIR/$(basename "$BIN")"

export KD_MOD_OVERLAY="${KD_MOD_OVERLAY:-$ROOT/overlay.kdp}"
export LD_PRELOAD="$ROOT/libkdmod_preload.so${LD_PRELOAD:+:$LD_PRELOAD}"

cd "$GAME_DIR"
exec "$BIN" "${ARGS[@]}"
