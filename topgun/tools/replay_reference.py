"""Replay TrenchAce's published TAS input stream on the MMC5+guidance ROM.

This is a HARNESS VALIDATION tool, not the final player. It proves that the
bridge and the patched cartridge advance identically under the reference input,
and it is where the correct frame alignment is measured.

    python tools/replay_reference.py --frames 10000 --offset 0
    python tools/replay_reference.py --all --offset 0 --trace
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from topgun.emulator import BizHawk, LOGS_DIR
from topgun.inputs import fm2_fields, write_inputs

MOVIE = Path(__file__).resolve().parent.parent / "reference" / "TrenchAce-2177M-original.fm2"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=10000)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--offset", type=int, default=0,
                    help="skip this many rows of the reference before frame 2")
    ap.add_argument("--trace", action="store_true")
    ap.add_argument("--tag", default="ref")
    args = ap.parse_args()

    rows = fm2_fields(MOVIE)
    rows = rows[args.offset:]
    if not args.all:
        rows = rows[:args.frames]
    print(f"reference rows: {len(rows)} (offset {args.offset}), movie total 95765")

    t0 = time.time()
    with BizHawk(log_name=f"{args.tag}_emu.log") as e:
        if args.trace:
            e.trace(True)
        s = e.run(rows, chunk=1000)
        print("final state:", s)
        if args.trace:
            e.save_trace(args.tag)
            path = LOGS_DIR / f"{args.tag}.trace.txt"
            print("trace:", path, "lines", sum(1 for _ in open(path)))
        e.screenshot(f"{args.tag}_end")
    print(f"elapsed {time.time() - t0:.1f}s")

    # report state transitions from the trace (mitigated by sampling: only print
    # changes of phase/mission/grade/lives-ish cells)
    if args.trace:
        path = LOGS_DIR / f"{args.tag}.trace.txt"
        last = None
        changes = []
        with open(path, encoding="utf-8") as f:
            for line in f:
                parts = line.rstrip("\n").split("\t")
                if len(parts) < 3:
                    continue
                d = dict(tok.split("=", 1) for tok in parts[2].split() if "=" in tok)
                key = tuple(d.get(k) for k in ("phase", "mission", "grade", "altflag"))
                if key != last:
                    changes.append((parts[0], parts[1], key))
                    last = key
        print("state changes (frame, buttons, phase/mission/grade/altflag):")
        for c in changes[:200]:
            print("  ", c)
        Path(LOGS_DIR / f"{args.tag}_changes.json").write_text(
            json.dumps(changes, indent=1))


if __name__ == "__main__":
    main()
