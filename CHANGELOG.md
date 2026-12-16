# Changelog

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
