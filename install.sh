#!/usr/bin/env bash
# Install the Gouranga cultist mod PCK into Killdozer Simulator.
# Usage: ./install.sh [/path/to/KILLDOZER SIMULATOR]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GAME_DIR="${1:-${KILLDOZER_GAME_DIR:-$HOME/.local/share/Steam/steamapps/common/KILLDOZER SIMULATOR}}"
MOD_PCK="$ROOT/dist/killdozer_simulator.pck"
BACKUP_DIR="$ROOT/backup"
BACKUP_PCK="$BACKUP_DIR/killdozer_simulator.pck.orig"
TARGET_PCK="$GAME_DIR/killdozer_simulator.pck"
ORIG_MD5="78ff335314dc93cb00323ec8cfc25a25"
ORIG_SIZE="117550768"

[ -f "$MOD_PCK" ] || { echo "Missing $MOD_PCK - build it with tools/pack_pck.py first." >&2; exit 1; }
[ -d "$GAME_DIR" ] || { echo "Game directory not found: $GAME_DIR" >&2; exit 1; }
[ -f "$TARGET_PCK" ] || { echo "No killdozer_simulator.pck in $GAME_DIR" >&2; exit 1; }

cur_md5="$(md5sum "$TARGET_PCK" | awk '{print $1}')"
mod_md5="$(md5sum "$MOD_PCK" | awk '{print $1}')"

backup_ok=""
if [ -f "$BACKUP_PCK" ] && [ "$(md5sum "$BACKUP_PCK" | awk '{print $1}')" = "$ORIG_MD5" ] && [ "$(stat -c%s "$BACKUP_PCK")" = "$ORIG_SIZE" ]; then
  backup_ok="yes"
fi

if [ "$cur_md5" = "$mod_md5" ]; then
  echo "Mod is already installed (md5 $mod_md5)."
elif [ "$cur_md5" = "$ORIG_MD5" ] && [ "$(stat -c%s "$TARGET_PCK")" = "$ORIG_SIZE" ]; then
  mkdir -p "$BACKUP_DIR"
  if [ -f "$BACKUP_PCK" ]; then
    if [ "$backup_ok" != "yes" ]; then
      echo "Existing backup at $BACKUP_PCK is not the original PCK; refusing to overwrite it." >&2
      exit 1
    fi
  else
    cp -p "$TARGET_PCK" "$BACKUP_PCK"
    echo "Backed up original PCK to $BACKUP_PCK"
  fi
  cp "$MOD_PCK" "$TARGET_PCK.kd_tmp"
  mv -f "$TARGET_PCK.kd_tmp" "$TARGET_PCK"
  inst_md5="$(md5sum "$TARGET_PCK" | awk '{print $1}')"
  [ "$inst_md5" = "$mod_md5" ] || { echo "Install verification failed." >&2; exit 1; }
  echo "Installed Gouranga cultist mod (md5 $inst_md5) into $GAME_DIR"
elif [ "$backup_ok" = "yes" ]; then
  # Upgrade from an earlier mod build; the pristine original stays safely backed up.
  cp "$MOD_PCK" "$TARGET_PCK.kd_tmp"
  mv -f "$TARGET_PCK.kd_tmp" "$TARGET_PCK"
  inst_md5="$(md5sum "$TARGET_PCK" | awk '{print $1}')"
  [ "$inst_md5" = "$mod_md5" ] || { echo "Install verification failed." >&2; exit 1; }
  echo "Updated Gouranga cultist mod (md5 $inst_md5) in $GAME_DIR (original backup intact)"
else
  echo "Refusing to install: $TARGET_PCK is neither the known original nor this build (md5 $cur_md5)," >&2
  echo "and no verified original backup was found at $BACKUP_PCK." >&2
  echo "Restore a clean game directory or run with the original PCK present." >&2
  exit 1
fi
