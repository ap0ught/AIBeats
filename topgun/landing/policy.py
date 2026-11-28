"""Closed-loop landing controller: react to RAM and follow the on-screen prompts.

The controller is deliberately simple and inspectable. Its parameters are what
the search mutates. It reads:

  ALTST  $0541  0 = ALT LO / 1 = OK / 2 = ALT HI   (cue: PAD DOWN / blank / PAD UP)
  SPDST  $0542  0 = SPD LO / 1 = OK / 2 = SPD HI   (cue: THR / blank / BRK)
  DB_DIR $0543  0 = ON LINE / 1 = LEFT / 2 = RIGHT (cue text)
  ALT    $3E/$3F, SPD $40/$41, ALIGN $FD          (raw flight state, authority)

and the decoded HUD rows from $0700, which it logs and cross-checks against the
scratch values. It never writes RAM.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
import random

from topgun import knowledge as K

DEFAULT = dict(
    brake_on_spd_hi=1,       # hold B while SPD HI ("BRK")
    throttle_on_spd_lo=0,    # press A while SPD LO ("THR")
    pitch_len=6,             # frames in one pitch correction pulse
    pitch_cooldown=6,        # minimum frames between pitch pulses
    align_len=3,             # frames in one alignment pulse
    align_cooldown=8,
    pitch_down_when_alt_lo=1,
    pitch_up_when_alt_hi=1,
    use_align_cue=1,
    idle_start=0,            # no input for this many frames at attempt start
    brake_floor=0,           # never brake before this attempt frame
    brake_ceiling=100000,
)


@dataclass
class Params:
    brake_on_spd_hi: int = 1
    throttle_on_spd_lo: int = 0
    pitch_len: int = 6
    pitch_cooldown: int = 6
    align_len: int = 3
    align_cooldown: int = 8
    pitch_down_when_alt_lo: int = 1
    pitch_up_when_alt_hi: int = 1
    use_align_cue: int = 1
    idle_start: int = 0
    brake_floor: int = 0
    brake_ceiling: int = 100000

    @classmethod
    def from_dict(cls, d: dict) -> "Params":
        return cls(**{k: d.get(k, v) for k, v in DEFAULT.items()})

    def as_dict(self) -> dict:
        return asdict(self)


class LandingController:
    def __init__(self, params: Params):
        self.p = params
        self.last_pitch = -1000
        self.last_align = -1000
        self.cues_seen: dict[str, int] = {}

    def decide(self, s, hud_rows, attempt_frame: int):
        """Return (buttons, note). hud_rows are the decoded $0700 text rows."""
        cues = [r for r in hud_rows if any(k in r for k in
                ("PAD ", "ALT ", "SPD ", "THR", "BRK", "LEFT", "RIGHT", "ON LINE"))]
        for c in cues:
            self.cues_seen[c.strip()] = self.cues_seen.get(c.strip(), 0) + 1
        altst, spdst, dbdir = s.altst, s.spdst, s.dbdir
        btn = set()
        note = []

        if attempt_frame < self.p.idle_start:
            return (), "idle_start"

        # Speed: the cue says BRK or THR; the scratch state is the authority.
        if spdst == 2 and attempt_frame >= self.p.brake_floor and attempt_frame <= self.p.brake_ceiling and self.p.brake_on_spd_hi:
            btn.add("B")
            note.append("BRK")
        elif spdst == 0 and self.p.throttle_on_spd_lo:
            btn.add("A")
            note.append("THR")

        # Pitch: a pulse only, and never two directions at once.
        want_pitch = None
        if altst == 0 and self.p.pitch_down_when_alt_lo:
            want_pitch = "Down"
        elif altst == 2 and self.p.pitch_up_when_alt_hi:
            want_pitch = "Up"
        if want_pitch and attempt_frame - self.last_pitch >= self.p.pitch_cooldown:
            btn.add(want_pitch)
            note.append("PAD_" + want_pitch.upper())
            if attempt_frame - self.last_pitch >= self.p.pitch_cooldown + self.p.pitch_len:
                self.last_pitch = attempt_frame

        # Alignment: LEFT/RIGHT/ON LINE from the debounced direction.
        if self.p.use_align_cue and dbdir and attempt_frame - self.last_align >= self.p.align_cooldown:
            want = "Left" if dbdir == 1 else "Right"
            btn.add(want)
            note.append(want.upper())
            if attempt_frame - self.last_align >= self.p.align_cooldown + self.p.align_len:
                self.last_align = attempt_frame

        # No opposite directions on one frame (the console cannot express them).
        if "Up" in btn and "Down" in btn:
            btn.discard("Up")
            btn.discard("Down")
        if "Left" in btn and "Right" in btn:
            btn.discard("Left")
            btn.discard("Right")
        return tuple(sorted(btn, key=lambda b: ("Up", "Down", "Left", "Right", "Select", "Start", "B", "A").index(b))), ",".join(note)


def mutate(p: Params, rng: random.Random) -> Params:
    d = p.as_dict()
    key = rng.choice(["pitch_len", "pitch_cooldown", "align_len", "align_cooldown",
                      "idle_start", "brake_floor", "brake_on_spd_hi",
                      "throttle_on_spd_lo", "pitch_down_when_alt_lo",
                      "pitch_up_when_alt_hi", "use_align_cue"])
    if key in ("brake_on_spd_hi", "throttle_on_spd_lo", "pitch_down_when_alt_lo",
               "pitch_up_when_alt_hi", "use_align_cue"):
        d[key] = 1 - d[key]
    elif key == "idle_start":
        d[key] = max(0, min(300, d[key] + rng.choice([-30, -10, 10, 30])))
    elif key == "brake_floor":
        d[key] = max(0, min(300, d[key] + rng.choice([-30, -10, 10, 30])))
    else:
        d[key] = max(1, min(60, d[key] + rng.choice([-4, -2, -1, 1, 2, 4])))
    return Params.from_dict(d)
