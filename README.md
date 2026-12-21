# AI Beats

A collection of AI-played (tool-assisted) NES runs by Bears Gaming Den. Each game lives in its own folder with the
harness, journal, knowledge notes, and the final input movie. Game ROMs are not included; bring your own.

## Games

### Zelda — `zelda/`
- Run: 37:02 from power-on to Zelda, no glitches, no memory editing, no human input.
- Video: [I Gave an AI Zelda and One Rule: Don't Cheat.](https://www.youtube.com/watch?v=mBalZml520o&t=116s)
- Entry point: `fullgame.py`, `route4.py`; player code in `zelda/`.

### Battletoads — `battletoads/`
- Run: 11:54.02 (corrected; earlier published run was 12:31.75).
- Video: [I Was Wrong. So the AI Went Back and Beat the Battletoads World Record by 35 Seconds.](https://www.youtube.com/watch?v=EvFIxPDFqTc)
- Original run video: [AI Taught Itself Battletoads in 12 Days and Beat the Record](https://www.youtube.com/watch?v=5-U0If9Gixg)
- Entry point: `README.md` in the folder; run inputs in `run/`.

### Contra — `contra/`
- Run: 9:24.321 (33,915 NES frames), 23.86 s under the human record.
- Video: [An AI Beat Contra's World Record by 24 Seconds](https://www.youtube.com/watch?v=OaePvbX8jqw)
- Entry point: `README.md` in the folder; harness in `harness/`.

### Top Gun — `topgun/`
- Run: 26:33.459 (95,765 NES frames) of reference-seeded, RAM-guided play on the MMC5 + cockpit-guidance ROM; a Python player chooses every controller frame.
- Entry point: `README.md` in the folder; Python harness in `topgun/`, savestate-based landing search in `landing/`, generated input log in `run/`.
- Not an autonomous discovery run and not a record claim; the folder README states the limitations explicitly.

### Ninja Gaiden — `ninja_gaiden/`
- Run: 11:25, 6.5 s under the 11:32 human record.
- Video: [Can AI Beat the World Record of Ninja Gaiden (NES)?](https://www.youtube.com/watch?v=VTVDW15C1C8)
- Full uncompressed release imported from [`AIPlaysNinjaGaiden`](https://github.com/bearsgaming-ui/AIPlaysNinjaGaiden), including the harness, knowledge notes, run artifacts, verification data, and final input movie.
- Entry point: `ninja_gaiden/README.md`.

### Tetris — `tetris/`
- Run: 100 lines, A-Type, level 19, 2:14.91 (8,108 frames, 256 pieces) from power-on. Second run, tetrises only: 2:16.24.
- 28.63 s under the human world record (2:43.54, Cheez, 2022), holding itself to 30 presses a second on any button.
- Video: [AI Beats the Tetris 100 Line World Record Time by 28 Seconds](https://www.youtube.com/watch?v=CyshZ7BVok0&t=28s)
- Entry point: `README.md` in the folder; the two `.bk2` movies and their input logs at the top of it, harness in `harness/`.

### Super Mario Bros. 3 — `smb3/`
- Run: 10:39.514, Any% (No Wrong Warp), 38,434 frames from the title-screen Start press — 61 frames (1.019 s) under the human record (10:40.533, MostDefinitelyAlbert).
- Video: [Can AI Beat the World Record in Super Mario Bros. 3?](https://www.youtube.com/watch?v=4X1SqY2Lt9Q)
- Entry point: `README.md` in the folder; the movie, its input file and the verification are there — the search harness was not released.

### Zelda: Second Quest — `zelda2q/`
- Run: 31:07.84 (112,255 NES frames), Any% No Up+A from power-on to Link beside Zelda — 70.38 s under the human record (32:18 by Schicksal, 2022-05-10).
- Imported from [`Zelda-Second-quest`](https://github.com/bearsgaming-ui/Zelda-Second-quest), including the input file, the movie, its verifier, and the independent verification reports.
- Entry point: `README.md` in the folder; the movie, its input file and the verification are there — the search harness was not released.

## Repository layout

- `zelda/` — Zelda harness, journal, and run.
- `zelda2q/` — Zelda Second Quest run, movie, and verification.
- `battletoads/` — Battletoads harness, journal, and run.
- `contra/` — Contra harness, journal, and run.
- `topgun/` — Top Gun Python AI player, corrected guidance IPS, landing search, and TAS input log (ROMs and save states not included).
- `tetris/` — Tetris harness, two 100-lines runs, and their per-frame verification.
- `releases/release_ninja_gaiden.zip` — the original Ninja Gaiden release archive from https://github.com/bearsgaming-ui/AIPlaysNinjaGaiden.
- The archive was unpacked into `ninja_gaiden/` for repository browsing and execution.
- `releases/release_tetris.zip` came from https://github.com/bearsgaming-ui/AI-Plays-Tetris.
- `releases/release_smb3_github.zip` came from https://github.com/bearsgaming-ui/Super-Mario-Brothers-3 (`smb3/` is its unpacked contents).
- `releases/release_battletoads.zip` came from https://github.com/bearsgaming-ui/AIBeatsBattletoads2.
- `releases/release_battletoads_original.zip` came from https://github.com/bearsgaming-ui/AIBeatsBattletoads.
- `releases/release_contra.zip` came from https://github.com/bearsgaming-ui/AI-Beats-Contra.
- `releases/release_zelda.zip` came from https://github.com/bearsgaming-ui/AIBeatsZelda/blob/main/release.zip.
- `releases/release_zelda2q_github.zip` came from https://github.com/bearsgaming-ui/Zelda-Second-quest (`zelda2q/` is its unpacked contents).

## Notes

- Runs are tool-assisted: built with save states and search, played back in an emulator (BizHawk 2.11.1).
- The Ninja Gaiden release directory contains the uncompressed contents of `releases/release_ninja_gaiden.zip`; the source archive came from [`AIPlaysNinjaGaiden`](https://github.com/bearsgaming-ui/AIPlaysNinjaGaiden).
- Nothing here plays without your own copy of the cartridge; ROMs are deliberately excluded.


## ROMs

ROMs are not committed. Each game's `roms/` directory documents the expected filename and hash:
- `zelda/roms/README.md`
- `zelda2q/roms/README.md`
- `battletoads/roms/README.md`
- `contra/roms/README.md`
- `tetris/roms/README.md`
- `smb3/roms/README.md`
- `ninja_gaiden/` — use the ROM requirements documented in `ninja_gaiden/README.md`.

Copy your own dump into the matching game's documented location; `.gitignore` keeps `*.nes` out of git.
