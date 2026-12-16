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

The installed game's PCK is **not modified**. `tools/build_gouranga.py` builds a
small encrypted delta overlay, `dist/gouranga-cultists.kdp`, from the user's pristine
`killdozer_simulator.pck` and a patched build tree. Install the overlay into the
generic multi-mod loader,
[killdozer_simulator_modloader](https://github.com/Grokent/killdozer_simulator_modloader).
Its `LD_PRELOAD` shim combines the overlay with the user's own original PCK in the
cache at launch time, verifies the original PCK size and CRC32, and falls back to
an unmodified launch if the game build does not match.

The overlay contains only the 8 modified files (patched scripts and
`assets/sounds/sounds.json`) and 4 new mod files (`src/gouranga_cultists.gd` and the
three synthesized OGG clips); it does not contain the full game PCK or unmodified
game assets.

### Dependency

This mod requires the separate generic
[Killdozer Simulator Modloader](https://github.com/Grokent/killdozer_simulator_modloader)
repository (MIT licensed) to install and launch the `.kdp` overlay. The modloader is
not bundled here; build its `libkdmod_preload.so` and install the overlay into its
`mods/` directory.

### Requirements and limitations

- Linux x86_64.
- The generic [Killdozer modloader](https://github.com/Grokent/killdozer_simulator_modloader)
  for installing and launching the `.kdp` overlay.
- Built for KILLDOZER SIMULATOR v1.0.54 (original `killdozer_simulator.pck`:
  117,550,768 bytes, MD5 `78ff335314dc93cb00323ec8cfc25a25`). If the game updates,
  the loader detects the changed PCK and launches the game unmodified; rebuild the
  overlay against the new PCK to update the mod.
- Python 3 with the `cryptography` package to build the overlay from source.
- Not compatible with Steam Workshop: the game's Workshop integration only shares
  sandbox towns and buildings (`map.json`/`building.json`) and has no code or mod
  loader.

## Install / run

Build the overlay from source, install it into the modloader's `mods/` directory,
and launch the game through the modloader:

```bash
python3 tools/build_gouranga.py
python3 /path/to/killdozer_simulator_modloader/kdmod.py \
  --root /path/to/killdozer_simulator_modloader install dist/gouranga-cultists.kdp
/path/to/killdozer_simulator_modloader/run.sh
```

For Steam, add the modloader's launcher to the launch options so the Steam overlay
and playtime still work. In Steam, open **KILLDOZER SIMULATOR → Properties →
General → Launch Options** and enter the absolute path to the modloader's `run.sh`
followed by `%command%`:

```text
"/path/to/killdozer_simulator_modloader/run.sh" %command%
```

The modloader composes enabled mods and builds a merged PCK (~118 MB) in
`~/.cache/killdozer-mods/` on first launch; later launches reuse the cache. Other
`.kdp` mods placed in the modloader's `mods/` directory can be loaded at the same
time. See the
[modloader README](https://github.com/Grokent/killdozer_simulator_modloader)
for mod selection, ordering, and environment variables.

## Building from source

Requires Python 3 with `cryptography` and a local copy of KILLDOZER SIMULATOR
v1.0.54. The build assumes the Steam install path by default; set
`KILLDOZER_GAME_DIR` or pass `--orig` if the game lives elsewhere. If
`backup/killdozer_simulator.pck.orig` exists, it is used as the pristine PCK.

```bash
python3 tools/build_gouranga.py
```

The builder extracts the pristine game to `extracted_game/` if needed, applies the
Gouranga Cultists patches to create `build_game/`, and writes
`dist/gouranga-cultists.kdp`. Intermediate directories are gitignored. Optional
flags:

```bash
python3 tools/build_gouranga.py --out dist/gouranga-cultists.kdp
python3 tools/build_gouranga.py --orig /path/to/killdozer_simulator.pck
python3 tools/build_gouranga.py --skip-extract --skip-apply
```

The three OGG sounds are committed under `mod/assets/sounds/`. To regenerate them
from source (requires `numpy` and `ffmpeg`), run:

```bash
python3 mod/tools/make_sounds.py
```

The individual build steps are also available for development:

```bash
python3 tools/extract_pck.py            # creates extracted_game/ from the installed PCK
python3 tools/apply_mod.py              # creates patched build_game/
python3 tools/build_overlay.py /path/to/out.kdp /path/to/orig.pck \
  build_game                            # builds and verifies an overlay from a build tree
```

## Tests

Unit tests exercise looks/rendering, procession spawning and movement, death
tracking, Gouranga award rules, HUD hooks, casualty counting, and recovery paths
using headless Godot 4.7.2 with fake people/network fixtures:

```bash
rm -rf /tmp/kd_test_game
cp -a build_game /tmp/kd_test_game
cp -a tests /tmp/kd_test_game/tests
godot --headless --path /tmp/kd_test_game --audio-driver Dummy \
  res://tests/test_gouranga_cultists.tscn
```

## Layout

- `mod/src/gouranga_cultists.gd` — procession manager, movement, Gouranga
  detection/reward.
- `mod/assets/sounds/cultist_chant.ogg`, `kartal.ogg`, `gouranga.ogg` — synthesized
  chant, hand-cymbal clashes, and fanfare stinger.
- `mod/tools/make_sounds.py` — synthesizes the three OGG Vorbis sounds into
  `mod/assets/sounds/`.
- `tools/build_gouranga.py` — one-command extract/patch/build entrypoint that
  validates the expected overlay delta.
- `tools/apply_mod.py` — rebuilds `build_game/` from pristine `extracted_game/`
  and applies source patches (people, person_body, audio, run_stats, hud,
  achievements, game_over, sounds manifest).
- `tools/build_overlay.py` — builds the encrypted `.kdp` overlay and verifies every
  merged entry.
- `tools/extract_pck.py` — pristine PCK extractor.
- `tools/pck_crypto.py` — AES-256-CFB/FAE PCK helpers.
- `docs/images/gouranga-cultists-banner.webp`,
  `docs/images/gouranga-cultists-cover.png`, `thunderstore/icon.png` — banner,
  cover, and icon artwork.
- `tests/` — headless GDScript unit tests using fake people/network fixtures.
- `CHANGELOG.md`, `THIRD_PARTY_NOTICES.md`, `LICENSE` — release history,
  third-party notices, and MIT license.

## License and credits

The mod's own code is MIT licensed (see `LICENSE`). The synthesized sound effects
are original assets released under CC0 1.0. KILLDOZER SIMULATOR and all related
content belong to their respective owners. This is an unofficial, fan-made,
AI-generated mod with no affiliation with or endorsement from the game's
developers.

Runtime mod loading is provided separately by the MIT-licensed
[Killdozer Simulator Modloader](https://github.com/Grokent/killdozer_simulator_modloader).

Repository: <https://github.com/Grokent/killdozer_simulator_gouranga_cultists>
