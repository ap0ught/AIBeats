# AGENTS.md — AI Beats repository notes

## What was done (2026-12-20): import Zelda: Second Quest

Audited every repository in <https://github.com/bearsgaming-ui> (8 repos) and added the
only one that was missing from this repository:

- Source: <https://github.com/bearsgaming-ui/Zelda-Second-quest>
- Archive: `releases/release_zelda2q_github.zip` — the untouched
  `release_zelda2q_github.zip` from that repo (Git blob
  `8ff1b0bc647660ca9d9e677a6e9511198c2d877d`).
- Unpacked: `zelda2q/` — all 55 upstream files, with the archive's
  `release_zelda2q/` prefix stripped (matching the other game folders).
- Added `zelda2q/roms/README.md` documenting the ROM name and hashes, and
  `zelda2q/.gitignore` keeping `*.nes`, `*.zip`, `__pycache__/` and `*.pyc` out.
- Updated the root `README.md`: the Zelda: Second Quest game section, the
  repository layout entry, the archive provenance line, and the ROM list.

The release is the run and its verification, not the search harness: the
11121-byte `verify_bk2.py`, `verify_movie.lua`, `make_bk2.py`, the movie
`zelda2q_ai_31m07s.bk2`, the 421217-byte input file, and the independent
verification reports/stills. The ROM and the search code were deliberately not
included upstream.

### Line endings

The repo has `core.autocrlf=input`. Sixteen of the zip's text files use CRLF;
Git stores them as LF in the commit (as it did for earlier imports such as
`smb3/`). The other files in `zelda2q/` are byte-identical to the archive. This
is expected; do not "fix" it by renormalising unrelated files.

## bearsgaming-ui → AIBeats map

| bearsgaming-ui repo | upstream archive | archive in `releases/` | unpacked folder |
|---|---|---|---|
| `AI-Beats-Contra` | `release_contra.zip` | `release_contra.zip` | `contra/` |
| `AI-Plays-Tetris` | `release_tetris.zip` | `release_tetris.zip` | `tetris/` |
| `AIBeatsBattletoads` | `release_battletoads.zip` | `release_battletoads_original.zip` | archive only (original 12:31.75 run; superseded by `AIBeatsBattletoads2`) |
| `AIBeatsBattletoads2` | `release_battletoads.zip` | `release_battletoads.zip` | `battletoads/` (11:54.02 corrected run) |
| `AIBeatsZelda` | `release.zip` | `release_zelda.zip` | `zelda/` |
| `AIPlaysNinjaGaiden` | `release_ninja_gaiden.zip` | `release_ninja_gaiden.zip` | `ninja_gaiden/` |
| `Super-Mario-Brothers-3` | `release_smb3_github.zip` | `release_smb3_github.zip` | `smb3/` |
| `Zelda-Second-quest` | `release_zelda2q_github.zip` | `release_zelda2q_github.zip` | `zelda2q/` |

All eight upstream archives were checked against the copies in `releases/` by
Git blob hash; they match. `topgun/` and `magician/` are local additions, not
bearsgaming-ui release repos.

## How to repeat the audit

1. List the org's repos and each repo's root files:
   ```sh
   gh api /users/bearsgaming-ui/repos --paginate -q '.[].name'
   gh api /repos/bearsgaming-ui/<repo>/contents --jq '.[].name'
   ```
   Each release repo has a single `.zip` at its root.
2. Download/compare that zip with `releases/<local-name>.zip` using
   `gh api /repos/bearsgaming-ui/<repo>/contents/<file> --jq .sha` and
   `git hash-object releases/<local-name>.zip`.
3. To unpack a new release, strip its top-level directory (`release_.../` or
   `<game>-ai/`) and extract with Python's `zipfile` so any Windows backslash
   names are normalised. Do not unpack ROMs or commit any `*.nes` file.
4. Add the folder's `.gitignore` and a `roms/README.md` with the expected ROM
   filename and hashes from the release README.
5. Update the root `README.md` (Games, Repository layout, Notes/ROMs) and commit
   the untouched archive alongside the unpacked files.
