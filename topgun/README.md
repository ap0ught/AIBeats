# Top Gun (NES) — a Python AI player on the MMC5 + cockpit-guidance ROM

This folder holds a self-contained Python harness and tool-assisted player for
*Top Gun* (NES, USA) running on the MMC5-converted ROM with the cockpit-guidance
IPS applied. It is modelled on Bears Gaming Den's
[AI-Beats-Contra](https://github.com/bearsgaming-ui/AI-Beats-Contra) harness:
an emulator bridge, a per-frame decision loop, a generated input log and an
open-loop verification replay.

**What it is:** a *reference-seeded, RAM-guided tool-assisted player*. Every
controller frame is chosen by Python (`topgun/player.py`). Ordinary flight uses
TrenchAce's published TAS as a **route and input seed**; the carrier and tanker
approaches are additionally driven by the guidance overlay and the RAM values
beneath it. The player does **not** learn a route from scratch. That limitation
is stated here rather than hidden.

**What it is not:** a human-playable bot, a speedrun record, or an autonomous
route-discovery system. Runs are tool-assisted and emulator-only.

**Deliberately left out:** the game ROM, the author's third-party MMC5 IPS, the
original downloaded reference movie, emulator save states, emulator config
directories, per-frame decision dumps and videos. Bring your own ROM and follow
the application order below.

## Credits — required reading

* **TrenchAce**, for the published *Top Gun* TAS
  [tasvideos.org/2177M](https://tasvideos.org/2177M), 26:33.459, published
  2012-11-30, recorded on FCEUX 2.1.5. Its input stream is the seed for this
  player. It is a **tool-assisted speedrun** and the authorship is TrenchAce's,
  not ours.
* **TASVideos**, for hosting the movie. The retargeted movie here keeps the
  source movie's authorship metadata and is labelled as a TAS.
* **Bears Gaming Den / AI-Beats-Contra**, for the harness design that this
  bridge, input format and verification loop are adapted from.
* Retro Refactor, whose reverse engineering of the landing/refuelling mechanics
  (video: <https://www.youtube.com/watch?v=gz8YZZ0NES8>) and Dracula X's MMC5
  mapper conversion are the basis of the guidance patch.

## ROM and hashes

Nothing proprietary is committed. Put your own dumps in `roms/` using these
names (see `roms/README.md` for full hashes and CRC32s):

1. `Top Gun (USA).nes` — headerless CRC32 `4E22368D`, iNES file 131,088 bytes.
2. Apply the author's `Top Gun (USA) MMC5 Patch.ips` (SHA-256
   `33d18a2c61d4b7b594153b014465c88badf74843f356c7d39620d6267ceb3166`),
   available from the original ROM-hacking release.
3. Apply the patch in this folder, `top-gun-mmc5-guidance-v2.ips` (SHA-256
   `0658d77d34345de93f98c047ec032bf07aa936579a47b8eeae8ea53553c47087`).

| item | value |
| --- | --- |
| expected final ROM name | `Top Gun (USA) (MMC5 + Guidance v2).nes` |
| final ROM SHA-256 | `92dddaa6dfaabc1c0179d43a4a0a8eac73da317037b82eb3b10c9a6cb17d83b8` |
| MD5 over PRG+CHR, header stripped | `efbd59793c8fe31048e4263d1a00ef07` |
| mapper | 5 (MMC5), 256 KiB PRG, 8 KiB CHR |

The earlier v1 guidance IPS is superseded: it wrote SPD text over the tail of
the ALT text and used scratch RAM that turned out to be live stock state. v2
fixes both. The v1 hashes and the defects are documented in `REPORT.md`.

## Identity gate (never skipped)

The published movie's header says `romChecksum base64:AZIU0l5bKzQOInC96rW1IA==`,
i.e. MD5 `019214d25e5b2b340e2270bdeab5b520`. That was checked against the
headerless clean US ROM and **matches**. It does *not* match the patched ROM, so
`reference/TrenchAce-2177M-retargeted-v2.fm2` changes only that header line to
identify the patched cartridge (base64
`771ZeTyP4xBI5CY9GgDvBw==` / MD5 `efbd59793c8fe31048e4263d1a00ef07`). The input
stream, subtitles and authorship metadata are unchanged; the published movie
was never modified.

## Dependencies and launch

* Linux, Python 3.9+, BizHawk 2.11.1 for Linux (Mono). Set `TOPGUN_BIZHAWK` to
  the directory containing `EmuHawkMono.sh` and `EmuHawk.exe` if it is not in
  the default location. `DISPLAY` must be set; leave the EmuHawk window alone
  while it runs — the window is the run.
* Set `TOPGUN_ROM` if your patched ROM is not at the path above.
* FCEUX 2.6.6 is used only for independent reference sampling and movie
  playback, not for the final player. This FCEUX Lua has no `gui.screenshot()`.

From this directory:

    python run.py --tag final
    python tools/verify_run.py --inputs run/final_v2.inputs.txt --tag final_verify

Landing search from a savestate (see `landing/README.md`):

    python landing/make_state.py      # needs the reference movie + ROM
    python landing/search.py --workers 4 --attempts 75
    python landing/aggregate.py
    python landing/replay_best.py

## The files

| file | what |
| --- | --- |
| `top-gun-mmc5-guidance-v2.ips` | corrected guidance IPS; apply after the author's MMC5 IPS |
| `topgun/` | emulator bridge, input encoding, knowledge map, Python player |
| `bridge.lua`, `run.py` | TCP bridge script and run entry point |
| `landing/` | savestate-based landing search, policy, aggregation, reliability replay |
| `knowledge/` | RAM map and derived notes used by the policy |
| `tools/` | reference playback, smoke test and open-loop verification |
| `run/final_v2.inputs.txt` | the generated TAS: 95,765 frames of controller input |
| `run/*.json` | run end state, verification result and landing-search results |
| `reference/TrenchAce-2177M-retargeted-v2.fm2` | TrenchAce's inputs with the patched-ROM identity header, for emulator playback |
| `verification/` | landing-screen and end-state screenshots |
| `REPORT.md` | build report, hashes, verification and caveats |
| `roms/README.md` | expected ROM names and hashes |

`run/final_v2.inputs.txt` is the run that was generated and verified: the Python
player produced 95,765 frames from power-on, and an open-loop replay in a fresh
NesHawk reproduced the final RAM SHA-256
`2f2befc0799404b8135c732f55ff21d53f6814e702c9a7d6ff117e8f219baba0`.

## Landing search

`states/` is intentionally empty: emulator save states are not committed. Use
`landing/make_state.py` to recreate the carrier-approach state (frame 12,873 in
the reference playback) from your own ROM and reference movie. The recorded
search used a state with SHA-256
`62abdbf94a267c69e16a471a3d5baca6f951b170a5161d0f417cfaefb22c19f4`.

The search ran 300 attempts (4 workers × 75, plus one older test record).
300/301 reached the reference success state; the best policy replayed 10/10
successes from the identical savestate. Cues consumed were `PAD UP`,
`ALT HI SPD HI` and `BRK ON LINE`. Important caveat: those cues stayed constant
through that approach, so this demonstrates a reliable *static* approach, not
a general dynamic pilot.

## Honest limitations

* The player is **reference-seeded**, not an autonomous discoverer.
* Reaching the last frame is not proof the game followed the author's route;
  evidence is the game-state signature and screenshots, reported separately.
* Late frames show a post-run weapon-select screen, not an unambiguous ending
  cinematic. We do not claim to have watched a final ending.
* No tanker savestate or tanker guidance cue was observed, so tanker guidance
  remains unverified.
* The patched ROM's HUD/timing differs from the MMC5-only baseline at some
  frames; both still land. Frame-for-frame gameplay identity is not claimed.

See `REPORT.md` for the full verification status.
