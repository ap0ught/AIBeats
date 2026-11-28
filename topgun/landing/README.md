# Carrier landing search — 300 attempts from one savestate

This directory contains the landing experiment requested for this project:
a real emulator savestate immediately before the first carrier approach, and a
Python closed-loop controller that starts from that identical state on every
attempt, reads RAM and the on-screen prompts, and learns by mutating successful
or near-successful parameter sets.

## Why the IPS was changed first

While validating the original guidance build (`top-gun-mmc5-guidance.ips`,
SHA-256 `a4667b5c…e98c1`) in FCEUX at FCEUX frame 12874–13393, its overlay text
was decoded from the HUD command buffer at `$0700`. The row that should read
`ALT OK SPD HI` (or `ALT HI SPD HI`) actually read `ALT SPD HI`: the SPD status
was written at row column 4, overwriting the last two characters of the 6-character
ALT status. A second defect was that the scratch bytes `$03A0`–`$03AA`, described
as unused in the original report, actually held live stock values (e.g. `$3A2`
= `$08`, `$3A8`–`$3AA` = `$03` at frame 12900), so the hooks overwrote game state.

**v2** (`top-gun-mmc5-guidance-v2.ips`, SHA-256
`0658d77d34345de93f98c047ec032bf07aa936579a47b8eeae8ea53553c47087`) fixes both:
SPD text starts at column 7, and scratch/text move to `$0540`–`$054A` and
`$05B0`–`$05BC`, which are zero at frames 100 and 12900 and have no absolute
references in the PRG. In-game HUD decode at frame 12900 on v2 reads
`PAD UP`, `ALT HI SPD HI`, `BRK ON LINE` — correct and non-overlapping.
The corrected ROM SHA-256 is `92dddaa6…b83b8`. All originals are untouched.

An observed caveat: even with v2, the patched cartridge's presentation at a
given frame differs from the MMC5-only baseline (patched frame 12900 shows the
external carrier view; baseline shows the cockpit HUD). The added code changes
CPU timing and/or the HUD buffer. Both still land successfully with the same
input. This is reported, not claimed as identical gameplay.

## Files

| file | purpose |
| --- | --- |
| `make_state.py` | replay reference to frame 12873, save `states/carrier_approach_v2.State`, capture reference success RAM at frame 13470 |
| `policy.py` | `LandingController`: reads `$0541`/`$0542`/`$0543` (ALT/SPD/ALIGN state), `$3E/$3F`, `$40/$41`, `$FD`, and decoded `$0700` cue text; emits buttons |
| `search.py` | load the state, run attempts, log per-attempt outcome and cues, mutate the best policy |
| `replay_best.py` | re-run the best-found policy N times to measure reliability |

## Prompts actually consumed

| cue displayed | source | controller action |
| --- | --- | --- |
| `PAD DOWN` / ALT LO | `ALTST=0` (`$0541`) | pulse `Down` (nose up) |
| `PAD UP` / ALT HI | `ALTST=2` | pulse `Up` (nose down) |
| `BRK` / SPD HI | `SPDST=2` (`$0542`) | hold `B` (brake) |
| `THR` / SPD LO | `SPDST=0` | press `A` (throttle) — disabled by default in the search |
| `LEFT` / `RIGHT` / `ON LINE` | `DB_DIR` (`$0543`) / `$FD` | pulse `Left` / `Right` |
| raw altitude/speed/align | `$3E,$3F,$40,$41,$FD` | logged every sampled frame; authority for scoring |

The controller logs the decoded HUD strings it saw and the scratch values, so
"prompt followed correctly" is a measured field, not an assertion.

## Success criterion

An attempt is a success only when the RAM at the evaluation frame matches the
reference successful landing's RAM SHA-256 captured by `make_state.py`. A
Hamming distance to that RAM is kept for ranking near-misses. Reaching a frame
limit is never counted as a landing.
