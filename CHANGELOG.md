# Changelog

## 1.3.0

- Added an opt-in mod config file (`gouranga_cultists.cfg` in the game user data
  directory). `grant_xp = false` is the default: flattening a procession still
  shows the GOURANGA banner, alert, world popup and achievement but awards no XP
  unless `grant_xp = true` is set.
- Added Windows 11 x64 build/install support, including Windows Steam path defaults
  and the modloader `run.bat` Steam launch option.

## 1.2.0

- Migrated Gouranga Cultists packaging to the generic multi-mod
  [Killdozer Simulator Modloader](https://github.com/Grokent/killdozer_simulator_modloader)
  dependency. The repository now builds only the encrypted delta overlay
  `dist/gouranga-cultists.kdp` via `tools/build_gouranga.py`.
- Added `tools/pck_crypto.py` and reused the clean PCK extraction/overlay helpers;
  removed the old embedded `LD_PRELOAD` loader, standalone launcher/package README,
  legacy full-PCK packer and install/uninstall scripts.
- Kept the Gouranga source and headless tests unchanged; verified the overlay
  composes with the generic modloader and with the Crotch Shot overlay.

## 1.1.0

- Relaxed the Gouranga cultist procession spawn interval to 50–180 s (first spawn
  ~8 s, at most 2 active).
- Added screenshot-based Thunderstore icon/cover artwork and the README banner.

## 1.0.0

- Initial release.
- Added single-file Gouranga cultist processions that spawn on the town sidewalk
  graph and march along shared routes.
- Added the **GOURANGA!** bonus: running over an entire procession with a vehicle
  awards 250 XP, a HUD banner, alert, world popup, fanfare and achievement.
- Added **Monks enlightened** to the Casualties breakdown on the incident report
  screen.
- Packaged the mod as a non-destructive sideload distribution: an `LD_PRELOAD`
  shim merges a small encrypted overlay with the user's original PCK in cache,
  leaving the installed game files untouched.
