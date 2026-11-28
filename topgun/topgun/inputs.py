"""Input format and conversions for the Top Gun player.

One frame = a tuple of button names, e.g. ("Up", "A"). On disk: a header line
"# frames=N ..." then one line per frame, buttons joined by "+" (empty line =
nothing held). Frame k (1-based) is the input held while the emulator advances
from framecount k-1 to k when played from power-on.

Mask byte (NES standard, same as the Contra harness):
    A=0x80 B=0x40 Select=0x20 Start=0x10 Up=0x08 Down=0x04 Left=0x02 Right=0x01
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, Sequence

BUTTONS = ("Up", "Down", "Left", "Right", "Select", "Start", "B", "A")
BIT = {"A": 0x80, "B": 0x40, "Select": 0x20, "Start": 0x10,
       "Up": 0x08, "Down": 0x04, "Left": 0x02, "Right": 0x01}
ORDER = ("Up", "Down", "Left", "Right", "Select", "Start", "B", "A")


def to_mask(btn: Iterable[str]) -> int:
    m = 0
    for b in btn:
        m |= BIT[b]
    return m


def from_mask(m: int) -> tuple[str, ...]:
    return tuple(b for b in ORDER if m & BIT[b])


def parse_line(line: str) -> tuple[str, ...]:
    out = tuple(x for x in line.strip().replace(",", "+").split("+") if x)
    for b in out:
        if b not in BIT:
            raise ValueError(f"unknown button {b!r}")
    return out


def read_inputs(path: str | Path) -> list[tuple[str, ...]]:
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        rows.append(parse_line(line))
    return rows


def write_inputs(path: str | Path, rows: Sequence[Iterable[str]], comment: str = "") -> Path:
    path = Path(path)
    body = f"# frames={len(rows)} {comment}".rstrip() + "\n" + \
           "\n".join("+".join(r) for r in rows) + "\n"
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(body, encoding="utf-8")
    if path.exists():
        bak = path.with_name(path.name + ".backup")
        try:
            os.replace(path, bak)
        except OSError:
            pass
    os.replace(tmp, path)
    return path


def to_hex(rows: Sequence[Iterable[str]]) -> str:
    return "".join(f"{to_mask(r):02x}" for r in rows)


def fm2_fields(path: str | Path) -> list[tuple[str, ...]]:
    """Read the TrenchAce .fm2 as plain per-frame input rows (controller 1).

    .fm2 frame lines look like |0|........|........||: parts[2] is port 0,
    parts[3] port 1, each 8 chars in R L D U T S B A order.
    """
    order = "RLDUTSBA"
    name = {"R": "Right", "L": "Left", "D": "Down", "U": "Up",
            "T": "Start", "S": "Select", "B": "B", "A": "A"}
    rows = []
    for line in Path(path).read_text(encoding="latin-1").splitlines():
        if not line.startswith("|"):
            continue
        parts = line.split("|")
        f = parts[2] if len(parts) > 2 else "........"
        rows.append(tuple(name[c] for i, c in enumerate(f[:8]) if c != "." and i < len(order)))
    return rows
