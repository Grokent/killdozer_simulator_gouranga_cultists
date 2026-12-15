#!/usr/bin/env bash
# Restore the original Killdozer Simulator PCK from the backup made by install.sh.
# Usage: ./uninstall.sh [/path/to/KILLDOZER SIMULATOR]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GAME_DIR="${1:-${KILLDOZER_GAME_DIR:-$HOME/.local/share/Steam/steamapps/common/KILLDOZER SIMULATOR}}"
BACKUP_PCK="$ROOT/backup/killdozer_simulator.pck.orig"
TARGET_PCK="$GAME_DIR/killdozer_simulator.pck"
ORIG_MD5="78ff335314dc93cb00323ec8cfc25a25"
ORIG_SIZE="117550768"

[ -f "$BACKUP_PCK" ] || { echo "Backup not found: $BACKUP_PCK" >&2; exit 1; }
bak_md5="$(md5sum "$BACKUP_PCK" | awk '{print $1}')"
bak_size="$(stat -c%s "$BACKUP_PCK")"
if [ "$bak_md5" != "$ORIG_MD5" ] || [ "$bak_size" != "$ORIG_SIZE" ]; then
  echo "Backup verification failed (md5 $bak_md5, size $bak_size); refusing to restore." >&2
  exit 1
fi
cp -p "$BACKUP_PCK" "$TARGET_PCK.kd_tmp"
mv -f "$TARGET_PCK.kd_tmp" "$TARGET_PCK"
inst_md5="$(md5sum "$TARGET_PCK" | awk '{print $1}')"
[ "$inst_md5" = "$ORIG_MD5" ] || { echo "Restore verification failed." >&2; exit 1; }
echo "Restored original Killdozer Simulator PCK (md5 $inst_md5)."
