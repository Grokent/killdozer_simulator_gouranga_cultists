![Gouranga Cultists banner](docs/images/gouranga-cultists-banner.webp)

# Gouranga Cultists (v1.3.0)

A Godot-native sideload mod for **KILLDOZER SIMULATOR**.

## What it does

- Adds occasional processions of cultists marching single-file along town sidewalks
  (up to two active at once).
- Flattening an entire procession with a vehicle awards **GOURANGA!**: a HUD banner
  and alert, a world popup, and the **GOURANGA** achievement.
- The +250 XP bonus is opt-in and **disabled by default** in the config file.
- Any non-vehicle death in the procession spoils its bonus.
- Every cultist death increments **Monks enlightened**, shown in the Casualties
  breakdown on the incident report.
- If a procession breaks up or disperses, no bonus is awarded.

## Configuration

On first launch the mod creates a config file:

- Linux: `~/.local/share/KILLDOZER SIMULATOR/gouranga_cultists.cfg`
- Windows: `%APPDATA%\KILLDOZER SIMULATOR\gouranga_cultists.cfg`

```ini
[options]
grant_xp = false
```

With `grant_xp = false` (the default), flattening a procession still shows the
GOURANGA banner, alert and world popup and unlocks the achievement, but awards no
XP. Set `grant_xp = true` and restart the game to enable the +250 XP bonus.

## Requirements

- Windows 11 x64 (Linux x86_64 also supported).
- [Killdozer Simulator Modloader](https://github.com/Grokent/killdozer_simulator_modloader)
  — required runtime dependency.
- KILLDOZER SIMULATOR v1.0.54 (`killdozer_simulator.pck`: 117,550,768 bytes,
  MD5 `78ff335314dc93cb00323ec8cfc25a25`).
- Python 3 with `cryptography` to build from source.
- Steam Workshop is not supported.

## Install

### Windows 11

```bat
py tools\build_gouranga.py
py C:\path\to\killdozer_simulator_modloader\kdmod.py --root C:\path\to\killdozer_simulator_modloader install dist\gouranga-cultists.kdp
C:\path\to\killdozer_simulator_modloader\run.bat
```

Steam launch option:

```text
"C:\path\to\killdozer_simulator_modloader\run.bat" %command%
```

### Linux

```bash
python3 tools/build_gouranga.py
python3 /path/to/killdozer_simulator_modloader/kdmod.py \
  --root /path/to/killdozer_simulator_modloader install dist/gouranga-cultists.kdp
/path/to/killdozer_simulator_modloader/run.sh
```

Steam launch option:

```text
"/path/to/killdozer_simulator_modloader/run.sh" %command%
```

The original game PCK is never modified. The builder uses the Steam install path or
`backup/killdozer_simulator.pck.orig` by default and writes
`dist/gouranga-cultists.kdp`. Pass `--orig /path/to/killdozer_simulator.pck` (or set
`KILLDOZER_GAME_DIR`) for another install. See the
[modloader README](https://github.com/Grokent/killdozer_simulator_modloader)
for mod ordering, Windows requirements and options.

## Testing

Requires Godot 4.7.2 and a built `build_game/`:

```bash
rm -rf /tmp/kd_test_game
cp -a build_game /tmp/kd_test_game
cp -a tests /tmp/kd_test_game/tests
godot --headless --path /tmp/kd_test_game --audio-driver Dummy \
  res://tests/test_gouranga_cultists.tscn
```

## Disclaimer

This project is **100% vibe coded** and **100% the product of AI use**. It is an
unofficial fan mod. No ownership is claimed over KILLDOZER SIMULATOR, its code,
assets or names. No game files are redistributed here; use it with your own copy
of the game.

## License and credits

Mod code is MIT licensed (see [LICENSE](LICENSE)). The synthesized sound effects are
original CC0 1.0 works. KILLDOZER SIMULATOR belongs to its respective owners.

Runtime mod loading is provided by the MIT-licensed
[Killdozer Simulator Modloader](https://github.com/Grokent/killdozer_simulator_modloader).

Repository: <https://github.com/Grokent/killdozer_simulator_gouranga_cultists>
