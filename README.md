![Gouranga Cultists banner](docs/images/gouranga-cultists-banner.webp)

# Gouranga Cultists

A Godot-native sideload mod for **KILLDOZER SIMULATOR** that adds GTA-style Gouranga
cultist processions marching single-file along the town's sidewalks, and a
**GOURANGA!** bonus for flattening an entire procession with a vehicle.

## ⚠️ Disclaimer

This project is **100% vibe coded** and **100% the product of AI use**. It is an
unofficial fan mod. No ownership is claimed over KILLDOZER SIMULATOR, its code,
assets or names; all rights remain with their respective owners. If you own the
game, you are welcome to use this mod for private play. No game code or game asset
files are redistributed here.

## What it adds

- **Processions**: 6–9 Gouranga cultists spawn on the real sidewalk graph 380–980 px
  from the dozer (first after ~8 s, then every 50–180 s; at most 2 active). They walk
  nose-to-tail in a single-file line at ~11 px/s, round corners together, extend
  their route when they near the end, and despawn if they wander >1380 px away or
  after 130 s.
- **Look and sound**: shaved heads with shikha tufts, tilak, saffron/cream robes and
  saris, sandals, and hand cymbals on raised clashing hands with a swaying march
  animation. Processions play a synthesized chant and metallic cymbal clinks when
  near.
- **GOURANGA**: kill every member of a procession using a vehicle kill (`dozer`,
  `car`, `runover`, `endo`) for **+250 XP**, a golden `GOURANGA!` banner, screen
  alert, world popup, fanfare stinger, and the `GOURANGA` achievement. Any
  non-runover death in that procession spoils its bonus. Dead bodies stay in the
  world.
- **Monks enlightened**: every Gouranga cultist death (of any cause) increments the
  `monks_enlightened` count, shown as **Monks enlightened** in the Casualties
  breakdown on the incident report screen alongside Cyclists killed and Pit bulls
  killed.
- If the line is broken (e.g. a living member is culled), the procession cleanly
  dissolves and no bonus is awarded.

## How it works

The installed game's PCK is **not modified**. The distribution contains a small
encrypted `overlay.kdp` plus an `LD_PRELOAD` shim (`libkdmod_preload.so`) and
launcher (`run.sh`). On launch, the shim intercepts the game's `fopen64`/`open*`
calls for `killdozer_simulator.pck` and redirects them to a merged PCK built once
in the user cache from the user's own original PCK plus the overlay. The loader
verifies the original PCK size and CRC32 and falls back to an unmodified launch if
the game build does not match.

The overlay contains only the 8 modified files (scripts and the sound manifest) and
4 new mod files (three synthesized OGG sounds and the procession manager script);
it does not contain the full game PCK or unmodified game assets.

### Requirements and limitations

- Linux x86_64.
- Built for KILLDOZER SIMULATOR v1.0.54 (original `killdozer_simulator.pck`:
  117,550,768 bytes, MD5 `78ff335314dc93cb00323ec8cfc25a25`). If the game updates,
  the loader detects the changed PCK and launches the game unmodified; rebuild the
  overlay against the new PCK to update the mod.
- Not compatible with Steam Workshop: the game's Workshop integration only shares
  sandbox towns and buildings (`map.json`/`building.json`) and has no code or mod
  loader.

## Install / run

Build the sideload package from source (see below), then either run it directly:

```bash
dist/gouranga-cultists-mod/run.sh
```

or launch it through Steam so the Steam overlay and playtime still work. In Steam,
open **KILLDOZER SIMULATOR → Properties → General → Launch Options** and enter the
absolute path to `run.sh` followed by `%command%`:

```text
"/path/to/gouranga-cultists-mod/run.sh" %command%
```

The first launch creates a merged PCK (~118 MB) at
`~/.cache/killdozer-gouranga-cultists/merged-*.pck`; later launches reuse it.
Optional environment variables: `KILLDOZER_GAME_DIR`, `KILLDOZER_BIN`,
`KD_MOD_CACHE_DIR`, `KD_MOD_DEBUG=1`.

To uninstall, remove the Steam launch option and delete the package folder (and
optionally `~/.cache/killdozer-gouranga-cultists/`).

## Building from source

Requires Python 3 with `cryptography` and `numpy`, `ffmpeg`, `gcc`, and a local
copy of KILLDOZER SIMULATOR v1.0.54. The build assumes the Steam install path by
default; set `KILLDOZER_GAME_DIR` if the game lives elsewhere.

```bash
python3 tools/extract_pck.py      # creates extracted_game/ from the installed PCK
python3 mod/tools/make_sounds.py  # synthesizes mod/assets/sounds/*.ogg
python3 tools/apply_mod.py        # creates patched build_game/
python3 tools/build_package.py    # creates dist/gouranga-cultists-mod/ and tarball
```

The package builder writes `dist/gouranga-cultists-mod/` and
`dist/gouranga-cultists-mod-linux-x86_64.tar.gz`.

The earlier full-PCK workflow is also available for local development:

```bash
python3 tools/pack_pck.py  # writes dist/killdozer_simulator.pck
./install.sh               # replaces the installed PCK after backing up the original
./uninstall.sh             # restores the original PCK from backup/
```

## Tests

Unit tests exercise looks/rendering, procession spawning and movement, death
tracking, Gouranga award rules, HUD hooks, casualty counting, and recovery paths
using headless Godot 4.7.2 with fake people/network fixtures:

```bash
cp -a build_game /tmp/kd_test_game
cp -a tests /tmp/kd_test_game/tests
godot --headless --path /tmp/kd_test_game --audio-driver Dummy \
  res://tests/test_gouranga_cultists.tscn
```

## Layout

- `mod/src/gouranga_cultists.gd` — procession manager, movement, Gouranga
  detection/reward.
- `mod/loader/kdmod_preload.c` — Linux `LD_PRELOAD` sideload shim.
- `mod/launcher/run.sh`, `PACKAGE_README.md` — launcher and package readme.
- `thunderstore/icon.png`, `docs/images/gouranga-cultists-banner.webp`,
  `docs/images/gouranga-cultists-cover.png` — Thunderstore icon and banner/cover
  artwork.
- `mod/tools/make_sounds.py` — synthesizes the three OGG Vorbis sounds into
  `mod/assets/sounds/` (`cultist_chant.ogg`, `kartal.ogg`, `gouranga.ogg`).
- `tools/apply_mod.py` — rebuilds `build_game/` from pristine `extracted_game/`
  and applies source patches (people, person_body, audio, run_stats, hud,
  achievements, game_over, sounds manifest).
- `tools/build_overlay.py` — builds `overlay.kdp` from the original PCK and
  `build_game/`, and verifies every merged entry.
- `tools/build_package.py` — builds `overlay.kdp`, compiles the preload shim,
  assembles `dist/gouranga-cultists-mod/` and the tarball.
- `tools/pack_pck.py` — legacy full-PCK packer, verifies every entry after writing.
- `tools/extract_pck.py` — pristine PCK extractor.
- `tests/` — headless GDScript unit tests using fake people/network fixtures.
- `install.sh` / `uninstall.sh` — legacy full-PCK backup/install/restore scripts.

## License and credits

The mod's own code is MIT licensed (see `LICENSE`). The synthesized sound effects
are original assets released under CC0 1.0. KILLDOZER SIMULATOR and all related
content belong to their respective owners. This is an unofficial, fan-made,
AI-generated mod with no affiliation with or endorsement from the game's
developers.

Repository: <https://github.com/Grokent/killdozer_simulator_gouranga_cultists>
