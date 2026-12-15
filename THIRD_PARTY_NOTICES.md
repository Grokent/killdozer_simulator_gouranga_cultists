# Third-party notices

This repository contains the Gouranga Cultists mod's own source code, build scripts,
tests, and its synthesized sound effects. No game files or third-party binaries are
committed here. Local extracted game files, backups, build output (`build/`,
`build_game/`, `extracted_game/`, `dist/`) and local agent notes are gitignored.

The sideload package built from this repository contains the mod's own loader
(`libkdmod_preload.so`), launcher, overlay (modified script snippets and mod-created
files only), and synthesized audio. It does not bundle the game, its engine, or any
unmodified game assets.

Build and test tooling used locally (not redistributed):

## Godot Engine — MIT

- Project: https://github.com/godotengine/godot
- License: MIT
- Used to run the game/test project locally; not included in this repository or
  in the mod package.

## Python cryptography — Apache-2.0 OR BSD-3-Clause

- Project: https://github.com/pyca/cryptography
- Used at build time for the PCK overlay/encryption helpers.

## NumPy — BSD-3-Clause

- Project: https://numpy.org/
- Used at build time to synthesize the mod's sound effects.

## FFmpeg / libvorbis — LGPL/GPL (per your FFmpeg build)

- Project: https://ffmpeg.org/
- Used at build time to encode synthesized sounds as OGG Vorbis.

## GCC / binutils — GPL

- Used at build time to compile the `LD_PRELOAD` shim.

KILLDOZER SIMULATOR and all related trademarks, code and assets belong to their
respective owners. This is an unofficial fan mod and is not affiliated with or
endorsed by the game's developers.
