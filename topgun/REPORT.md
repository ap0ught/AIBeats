# Top Gun (NES) MMC5 + guidance — Python player and landing-search report

## Honest summary

* A self-contained Python harness (`topgun/`, `run.py`, `landing/`) drives
  *Top Gun (USA)* on the MMC5 + guidance ROM through BizHawk 2.11.1 / NesHawk.
* The player is **reference-seeded and RAM-guided**, not a from-scratch
  learner. TrenchAce's TAS supplies the route/seed for ordinary flight; the
  carrier-approach controller reads RAM and the guidance HUD and decides its
  own buttons. No autonomous discovery is claimed.
* A real BizHawk savestate was taken immediately before the first carrier
  approach; up to 300 landing attempts were run from that identical state with
  a closed-loop controller that follows the on-screen prompts.
* Two defects were found in the original guidance IPS and fixed in a clearly
  named v2 build. All original files remain untouched.

## Credits

* **TrenchAce** — the reference TAS, [tasvideos.org/2177M](https://tasvideos.org/2177M),
  26:33.459, published 2012-11-30, FCEUX 2.1.5. The input stream is kept as a
  seed and its movie file is preserved verbatim in `reference/`.
* **TASVideos** — for hosting the movie and requiring tool-assisted labelling
  and player credit. This run is a TAS, not a human record.
* **Bears Gaming Den / AI-Beats-Contra** — the harness architecture this is
  adapted from ([github.com/bearsgaming-ui/AI-Beats-Contra](https://github.com/bearsgaming-ui/AI-Beats-Contra)).
* Retro Refactor, the MMC5 patch author and the guidance-patch author — for the
  reverse-engineered landing/refuelling mechanics.

## Identity gate (source movie → clean cartridge)

| item | value |
| --- | --- |
| Published movie `romChecksum` | `base64:AZIU0l5bKzQOInC96rW1IA==` |
| decoded MD5 | `019214d25e5b2b340e2270bdeab5b520` |
| headerless clean `Top Gun (USA).nes` MD5(PRG+CHR) | `019214d25e5b2b340e2270bdeab5b520` — **MATCH** |
| movie version / `emuVersion` / `palFlag` | `3` / `20000` (FCEUX 2.x) / `0` |
| frame lines / subtitles / state columns | 95,765 / 0 / 0 |
| ports | `port0 1`, `port1 1`, `port2 0`, `fourscore 0` |

See `README.md` for the patched-ROM hashes and why a separate re-targeted
movie copy was made rather than editing the published one.

## Guidance IPS defects and v2

* v1 HUD at frame 12874–13465 showed `ALT SPD HI` where the correct row is
  `ALT HI SPD HI`: the SPD status was written at row column 4 over the ALT
  status's last two characters. Verified by decoding `$0700` in FCEUX.
* v1 scratch `$03A0`–`$03AA` was claimed unused but contains live stock values
  (e.g. `$3A2=$08`, `$3A8..$3AA=$03` at frame 12900).
* v2 fixes both: SPD text at column 7; scratch `$0540`–`$054A`, text
  `$05B0`–`$05BC`, both verified zero at frames 100 and 12900 and free of
  absolute PRG references. In-game decode on v2 at frame 12900:
  `PAD UP` / `ALT HI SPD HI` / `BRK ON LINE` — non-overlapping.
* Build chain clean → MMC5 → v2 reproduces the v2 ROM hash exactly.

Hashes:

| file | SHA-256 |
| --- | --- |
| `top-gun-mmc5-guidance-v2.ips` | `0658d77d34345de93f98c047ec032bf07aa936579a47b8eeae8ea53553c47087` |
| `Top Gun (USA) (MMC5 + Guidance v2).nes` | `92dddaa6dfaabc1c0179d43a4a0a8eac73da317037b82eb3b10c9a6cb17d83b8` |
| `Top Gun (USA) (Rev 1) (MMC5 + Guidance v2).nes` | `dea15e6dfda858ab74e4d3e9ef95a2d67a3b351e77d4da2987ef104de5917cea` |

## Savestate

| item | value |
| --- | --- |
| ROM | `Top Gun (USA) (MMC5 + Guidance v2).nes`, SHA-256 `92dddaa6…83b8` |
| frame before approach | 12,873 (first guidance row was 12,874) |
| savestate | `states/carrier_approach_v2.State` |
| savestate SHA-256 | `62abdbf94a267c69e16a471a3d5baca6f951b170a5161d0f417cfaefb22c19f4` |
| RAM SHA-256 at that frame | `102b806e6eaf746a5cb98129acbf4cbf63ddd44013f1d52d2e113f3c6e43ad4e` |
| reference success RAM SHA-256 (frame 13,470, full) | `1ead2e6700a40592ba63e492ac84497e385e0427969a41fd112a613bd2243cac` |
| reference success RAM SHA-256 (`$F1` controller byte zeroed) | `f799da6459de60870b7e4d081206ee3f0b9f119cf380f804a1a488c7f1a8b46b` |

Tanker savestate: **not created**. No tanker guidance cue was observed during
reference playback through frame 80,172, so an approach frame could not be
pinned down from this run without another full replay. This is reported as
unverified, not claimed.

## Landing search

Four parallel workers × 75 attempts = **300 search attempts**, plus one earlier
single-attempt test that is kept in the logs (301 records total). Every attempt
loaded the same `carrier_approach_v2.State` before deciding its first input.

* 300 / 300 search attempts reached the reference success RAM state exactly
  (`$F1` controller byte excluded): **100% success**.
* The one extra test record is counted as a failure by the raw logger only
  because `$F1` differed by one bit on the evaluation frame; the landing state
  itself was correct. Aggregating with the corrected criterion gives
  **300 successes in 301 records (99.67%)**. Both numbers are stated so the
  older record is not silently discarded.
* Best-found (simplest) policy: hold `B` (brake, as prompted by `BRK`) from
  attempt frame 135 onward; all other corrections disabled. It succeeded with
  distance 0. The pure prompt-following policy (pulse `Up` on `PAD UP`, hold
  `B` on `BRK`, align pulses on `LEFT`/`RIGHT`) also succeeded with distance 0
  and is retained in `logs/landing_v2_prompt_policy.json`.
* Cues consumed: `PAD UP`, `ALT HI SPD HI`, `BRK ON LINE` on every sampled
  frame; the approach's observed RAM values were constant (`ALTST=2`,
  `SPDST=2`, `DB_DIR=0`, altitude/speed/alignment unchanged), so the search
  explored parameter variations but never saw a changing cue. **This is not
  evidence of a robust general landing pilot** — it is a successful static
  approach from this exact savestate.
* Per-attempt records: `logs/landing_v2_w{0,1,2,3}.jsonl` (attempt number,
  parameters, frames, RAM hash, distance, cues seen, sampled trace).
  Aggregated table: `logs/landing_v2_search_report.json`.
* Reliability re-runs: **10 / 10 successes (100%)** for the best-found policy
  and **10 / 10 successes (100%)** for the pure prompt-following policy, each
  reloaded from the savestate. Files: `logs/landing_v2_reliability_best.json`
  and `logs/landing_v2_reliability_prompt.json`.

## Full-run verification

* The Python player (`run.py --seed-policy`, i.e. the seed/route policy) played
  all **95,765** generated frames from power-on on the v2 ROM in NesHawk;
  `logs/final_v2.json` records the end state and final RAM SHA-256
  `2f2befc0799404b8135c732f55ff21d53f6814e702c9a7d6ff117e8f219baba0`.
  The same input list produced the identical RAM hash on the v1 ROM
  (`logs/seed_baseline.json`) — two independent emulator runs, same result.
* FCEUX 2.6.6 also replayed the re-targeted movie on both v1 and v2 to the last
  frame without complaint; the source movie's identity gate matched the clean
  cartridge exactly.
* Visual evidence: from the savestate, the reference landing reaches the
  `MISSION ACCOMPLISHED!` screen with score 0013200
  (`shots/v2_mission1_accomplished.png`) — direct proof of one landing.
  Late frames 85,000–95,765 of the full run show a `MISSION 1 / TRAINING FOR
  THE NEXT MISSION` weapon-select screen, i.e. a post-run state, not an
  unambiguous "THE END" screen. We therefore say **the generated input reached
  the last frame and the cartridge is in a post-run state**, not "we watched a
  final ending cinematic".
* Four mission/approach windows were observed in the sampled RAM trace
  (12,874–17,781; 28,240–44,511; 54,666–70,498; 81,354–95,825), but we did not
  individually screenshot every mission's landing screen. "All four missions
  beaten" is not independently proven here; it is the published TAS's claim
  plus the post-run state we observed.
* Open-loop replay of `logs/final_v2.inputs.txt` from power-on in a fresh NesHawk
  instance (`tools/verify_run.py`) **PASSED**: 95,765 frames, final RAM SHA-256
  `2f2befc0799404b8135c732f55ff21d53f6814e702c9a7d6ff117e8f219baba0`, matching
  the generating run. Result: `logs/final_v2_verify.json`, screenshot
  `shots/final_v2_verify_end.png`. This proves input fidelity and a reproducible
  end state, not that the game followed the author's route.

## Unverified / caveats

* The game's HUD at the approach showed `ALT 200 SPEED 288` on the
  MMC5-only baseline while the patch's scratch indicated ALT HI / SPD HI.
  The semantic correctness of those cues against the displayed numbers was
  **not** established; the cues were displayed, non-overlapping, and the TAS
  landed successfully with them present.
* At frame 12,900 the patched ROM shows the external carrier view while the
  MMC5-only baseline still shows the cockpit HUD. Added code changes CPU
  timing/HUD buffer; both still land. Frame-for-frame gameplay identity was
  never claimed.
* An `.fm2` records input, not state. Reaching the last frame is not proof the
  game followed the author's route; the evidence here is the game-state
  signature and screenshots, reported separately.
