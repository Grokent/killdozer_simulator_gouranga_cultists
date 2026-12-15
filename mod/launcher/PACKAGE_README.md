# Gouranga Cultists — Sideload Mod for KILLDOZER SIMULATOR (Linux)

This is a **non-destructive sideload** package. It does **not** replace or modify
`killdozer_simulator.pck`. On launch, a small `LD_PRELOAD` shim redirects the game's
PCK open to a merged PCK built in your user cache from your own original PCK plus the
small `overlay.kdp` delta in this package.

Requires a normal installed copy of **KILLDOZER SIMULATOR v1.0.54** (original
`killdozer_simulator.pck`: 117,550,768 bytes, MD5 `78ff335314dc93cb00323ec8cfc25a25`).

## Contents

- `libkdmod_preload.so` — `LD_PRELOAD` shim (intercepts `fopen64`/`open*` for
  `killdozer_simulator.pck`; builds and redirects to the merged cache).
- `overlay.kdp` — encrypted delta overlay: the 8 modified files + 4 new mod files only.
- `run.sh` — launcher (standalone or Steam launch option).
- `source/` — mod source (`gouranga_cultists.gd`) and the preload shim source.

## Run

Standalone:

```bash
./run.sh
```

Launch through Steam so the Steam overlay/playtime still work:

1. Steam → Library → KILLDOZER SIMULATOR → Properties → General → Launch Options.
2. Enter the absolute path to `run.sh` in quotes, followed by `%command%`:

```text
"/full/path/to/gouranga-cultists-mod/run.sh" %command%
```

The first launch creates a merged PCK (~117 MB) at
`~/.cache/killdozer-gouranga-cultists/merged-<crc>-<packid>.pck`; later launches reuse it.
Your installed `killdozer_simulator.pck` is never written to.

Optional environment variables:

- `KILLDOZER_GAME_DIR=/path/to/KILLDOZER SIMULATOR` — override the default Steam path.
- `KILLDOZER_BIN=/path/to/killdozer_simulator.x86_64` — override the executable.
- `KD_MOD_CACHE_DIR=/path` — override the cache directory.
- `KD_MOD_DEBUG=1` — print loader messages to stderr.

## Uninstall

Remove the Steam launch option and delete this folder. To reclaim disk space, delete
`~/.cache/killdozer-gouranga-cultists/`.

## Notes

- Linux x86_64 only. Built for game build v1.0.54; if the game updates and the
  original PCK changes, the loader detects the mismatch and runs the game unmodified
  instead of risking a broken merge.
- Not compatible with Steam Workshop: the game's Workshop only supports sandbox
  towns and buildings (`map.json`/`building.json`), not code mods or loaders.
- The mod adds Gouranga cultist processions, the "Monks enlightened" casualty count,
  and the 250 XP GOURANGA bonus.
