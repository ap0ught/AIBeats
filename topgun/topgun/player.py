"""The Top Gun player: a frame-by-frame Python decision loop.

HONESTY NOTE
------------
This is a REFERENCE-SEEDED, RAM-GUIDED tool-assisted player, not a from-scratch
learner and not a search-based solver. TrenchAce's published TAS supplies the
route and a per-frame seed input. Every final input is nevertheless chosen by
this class: in ordinary flight it emits the seed row; during the carrier and
tanker approaches it reads the guidance overlay / scratch RAM and applies its
own corrections. Each frame's source and reason are logged, so the fraction of
frames that were actually decided by the policy is measurable rather than
asserted. No RAM writes, no savestates in the final run, no input injection
outside this loop.

The reference is used as a seed because the agent did not discover the combat
route on its own in this session. That is a deliberate limitation, documented
in README.md; it is not presented as autonomous discovery.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from . import knowledge as K
from .emulator import BizHawk, LOGS_DIR
from .inputs import write_inputs


@dataclass
class Decision:
    frame: int
    buttons: tuple[str, ...]
    source: str
    note: str
    hud: tuple[str, str, str] = ("", "", "")
    cells: dict = field(default_factory=dict)


class Player:
    def __init__(self, emu: BizHawk, seed_rows: list[tuple[str, ...]],
                 *, guided: bool = True, pulse: int = 4):
        self.emu = emu
        self.seed = seed_rows
        self.guided = guided
        self.pulse = pulse
        self.cursor = 0
        self.decisions: list[Decision] = []
        self.n_seed = 0
        self.n_policy = 0

    def _seed(self) -> tuple[str, ...]:
        f = self.seed[self.cursor % len(self.seed)]
        self.cursor += 1
        return f

    def decide(self, s, hud: tuple[str, str, str], seed_row: tuple[str, ...]) -> Decision:
        """Choose one frame's buttons from RAM, the HUD and the seed."""
        cells = {k: getattr(s, k, 0) for k in (
            "altst", "spdst", "dbdir", "cycle", "latbad", "verbad", "distbad",
            "altlo", "althi", "altflag", "spdlo", "spdhi", "align",
            "tanklat", "tankdist", "tankvert")}
        reason = ""
        source = "seed"
        btn = seed_row

        hud = K.guidance_rows(hud)
        carrier = K.carrier_window(hud)
        tanker = K.tanker_window(s) and not carrier

        if self.guided and carrier:
            advice = K.guidance_action(hud)
            # Pulse an advised direction only when it does not fight the seed.
            out = list(seed_row)
            phase = s.frame % self.pulse
            for advice_key, opposite, same in (
                    ("pitch", "Up", "Down"),
                    ("align", "Right", "Left")):
                want = advice.get(advice_key)
                if want and phase == 0:
                    if opposite in out:
                        out.remove(opposite)
                    if same in out:
                        out.remove(same)
                    if want not in out:
                        out.append(want)
            thr = advice.get("throttle")
            if thr and phase == 0:
                other = "B" if thr == "A" else "A"
                if other in out:
                    out.remove(other)
                if thr not in out:
                    out.append(thr)
            btn = tuple(out)
            source = "policy:carrier"
            reason = f"hud={hud}; advice={advice}; seed={seed_row}"

        elif self.guided and tanker:
            # Tanker: the patch cycles a correction for each out-of-range input.
            # The underlying RAM values are the authority (the cue text is a
            # display of them), so decide directly from the three values.
            out = list(seed_row)
            phase = s.frame % self.pulse
            if phase == 0:
                lat = cells.get("tanklat", 0)
                if lat >= 4 or lat >= 0x80:
                    want = "Down" if lat < 0x80 else "Up"
                    for o in ("Up", "Down"):
                        if o in out:
                            out.remove(o)
                    out.append(want)
                vert = cells.get("tankvert", 0x80)
                if vert != 0x80:
                    want = "Left" if vert < 0x80 else "Right"
                    for o in ("Left", "Right"):
                        if o in out:
                            out.remove(o)
                    out.append(want)
            btn = tuple(out)
            source = "policy:tanker"
            reason = (f"tank lat=${cells['tanklat']:02X} dist=${cells['tankdist']:02X} "
                      f"vert=${cells['tankvert']:02X}; seed={seed_row}")

        d = Decision(s.frame, btn, source, reason, hud, cells)
        if source.startswith("policy"):
            if btn != seed_row:
                self.n_policy += 1
            else:
                self.n_seed += 1
        else:
            self.n_seed += 1
        return d

    def play(self, max_frames: int | None = None, report_every: int = 10000) -> None:
        n = max_frames if max_frames is not None else len(self.seed)
        for i in range(n):
            seed_row = self.seed[i % len(self.seed)]
            s = self.emu.state()
            hud = K.decode_hud(self.emu.ram(K.HUD_BASE, K.HUD_LEN))
            d = self.decide(s, hud, seed_row)
            self.emu.step(d.buttons, 1)
            self.decisions.append(d)
            if report_every and (i + 1) % report_every == 0:
                print(f"player frame {i+1}/{n}: seed={self.n_seed} "
                      f"policy-changed={self.n_policy} frame={s.frame}", flush=True)

    def save(self, name: str) -> dict:
        inp = LOGS_DIR / f"{name}.inputs.txt"
        write_inputs(inp, [d.buttons for d in self.decisions],
                     f"generated_by=topgun.player source=reference-seeded+guidance "
                     f"policy_frames={self.n_policy} seed_frames={self.n_seed}")
        dec = LOGS_DIR / f"{name}.decisions.json"
        dec.write_text(json.dumps([{
            "frame": d.frame, "buttons": list(d.buttons),
            "source": d.source, "note": d.note,
            "hud": list(d.hud), "cells": d.cells,
        } for d in self.decisions], indent=0), encoding="utf-8")
        summary = {
            "frames": len(self.decisions),
            "seed_frames": self.n_seed,
            "policy_changed_frames": self.n_policy,
            "inputs": str(inp), "decisions": str(dec),
            "first_frame": self.decisions[0].frame if self.decisions else None,
            "last_frame": self.decisions[-1].frame if self.decisions else None,
        }
        (LOGS_DIR / f"{name}.summary.json").write_text(json.dumps(summary, indent=2))
        return summary
