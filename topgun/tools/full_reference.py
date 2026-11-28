"""Play the whole TrenchAce reference input list on the patched ROM in BizHawk.

Harness validation only: establishes whether the reference route survives the
MMC5 + guidance ROM and where the ending is. Logs one state per 1000 frames.

    python tools/full_reference.py --tag ref_full --offset 0
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from topgun.emulator import BizHawk, LOGS_DIR
from topgun.inputs import fm2_fields

MOVIE = Path(__file__).resolve().parent.parent / "reference" / "TrenchAce-2177M-original.fm2"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="ref_full")
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--chunk", type=int, default=1000)
    args = ap.parse_args()

    rows = fm2_fields(MOVIE)[args.offset:]
    print(f"rows {len(rows)}", flush=True)
    states = []
    t0 = time.time()
    with BizHawk(log_name=f"{args.tag}_emu.log") as e:
        for i in range(0, len(rows), args.chunk):
            part = rows[i:i + args.chunk]
            s = e.run(part, chunk=len(part))
            states.append({"frame": s.frame, "phase": s.phase, "mission": s.mission,
                           "grade": s.grade, "altflag": s.altflag, "lag": s.lag})
            print(f"{s.frame}\tphase={s.phase} mission={s.mission} grade={s.grade} "
                  f"altflag={s.altflag} lag={s.lag}", flush=True)
        e.screenshot(f"{args.tag}_end")
    print(f"elapsed {time.time()-t0:.1f}s", flush=True)
    (LOGS_DIR / f"{args.tag}_states.json").write_text(json.dumps(states, indent=1))


if __name__ == "__main__":
    main()
