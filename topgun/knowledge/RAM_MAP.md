# Top Gun RAM notes (measured on `Top Gun (USA) (MMC5 + Guidance).nes`)

These are observations from replaying TrenchAce's movie on the patched ROM in
FCEUX 2.6.6 and BizHawk/NesHawk 2.11.1. They are deliberately separated into
*verified from the patch source*, *verified by observation* and *not verified*.

## Verified from the guidance patch source (`work/build.py`, report)

| address | name | encoding |
| --- | --- | --- |
| `$3D`, `$3E`, `$3F` | altitude low / high / flag | BCD; successful carrier landing needs `$3E` = 1 or 2 and `$3F` = 0 (100–299 ft) — confirmed against the game's own routine at `$B6E6` |
| `$40`, `$41` | speed low / high | BCD; success needs `$41` = 2 with `$40 >= $38`, or `$41` = 3 with `$40 < $38` (238–337 mph) |
| `$FD` | horizontal offset | signed; success needs `0 <= $FD < 8` |
| `$04CD` | tanker lateral | success: `0 <= value < 4` |
| `$031E` | tanker distance | success: `$B4` |
| `$0338` | tanker vertical | success: `$80` |
| `$03A1`–`$03AA` | guidance scratch | written by the two hooks; **outside an approach these bytes belong to the stock game and contain unrelated values** (e.g. `$03A2` = `$08`, `$03A8`–`$03AA` = `$03` at frame 11109). Do not treat them as guidance state without an approach window. |
| `$0700`–`$07FF` | HUD command buffer | both stock and new rows use marker `01 2A <4A/5A/6A>`; tell the new rows apart by decoded text, never by marker alone. Font: `$10`–`$29` = A–Z, `$01` = O, `$02` = I, `$00`/`$0F` = space, `$FE` = line, `$FF` = end. |

The game's own landing evaluation was disassembled at bank 6 `$B6E6`:

```
B6E6 lda $3F ; bne fail
B6EA lda $3E ; beq fail ; cmp #3 ; bcs fail
B6F2 lda $41 ; cmp #4 ; bcs fail ; cmp #2 ; bcc fail
B6FE lda $40 ; cmp #$38 ; bcs fail  (when $41=3)
B706 lda $40 ; cmp #$38 ; bcc fail  (when $41=2)
B70C lda $FD ; bmi ... ; cmp #8 ; bcs ...
B726 stx $9E                 ; grade
```

`$9C` is a countdown/timer (observed stepping 128 → 0 during an intermission),
`$9D` is a stock mission counter, `$9E` is the landing grade. The earlier
claim that `$9C == $7F` and `$9D == $15` identifies the evaluation frame is
**not supported by the disassembly or the observed replay**; do not gate on it.

## Verified by observation

* Frame 1–4 after power-on: RAM is `$FF` in uninitialised cells; title screen
  from about frame 5. The movie starts with 8 idle frames then `Start`.
* Frames ~169–569: `$9D` alternates `00`/`FF` every 8 frames during the title
  scroll; it is not a stable mission number there.
* At frame ~12000 the cockpit is visible with speed 1666 and the stock
  `MISSILE PREPARE` HUD; the movie is following its route on the patched ROM.
* At frames 12869–13466 `$9C` counts down from 5 through 128/127/…/0 and
  `$9E` holds `$08`; this is an intermission, not a landing success signal.
* The re-targeted movie plays in FCEUX 2.6.6 with no checksum complaint and in
  BizHawk/NesHawk with the MMC5 board reported as `ExROM`.

## Not yet verified at the time of writing

* Whether the new carrier overlay is actually visible during the in-game
  approaches (the HUD sampler is still running).
* Whether the new cues are correct on every approach and whether the tanker
  cue cycle behaves as described.
* The exact RAM signature of the ending screen.
