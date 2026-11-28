"""Open-loop replay of a generated input log from power-on.

This is the proof: the same input list must reproduce the same end state in a
fresh emulator. A script merely reaching EOF proves nothing; this checks RAM.

    python tools/verify_run.py --inputs logs/final.inputs.txt --tag final_verify \
        --expect <sha256-of-reference-RAM>
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from topgun.emulator import BizHawk, LOGS_DIR
from topgun.inputs import read_inputs


def ram_sha(e: BizHawk) -> str:
    return hashlib.sha256(e.ram_all()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--tag", default="verify")
    ap.add_argument("--expect", default="")
    ap.add_argument("--chunk", type=int, default=1000)
    args = ap.parse_args()

    rows = read_inputs(args.inputs)
    print(f"rows {len(rows)}", flush=True)
    t0 = time.time()
    with BizHawk(log_name=f"{args.tag}_emu.log") as e:
        s = e.run(rows, chunk=args.chunk)
        end_hash = ram_sha(e)
        end_shot = e.screenshot(f"{args.tag}_end")
        print("final state:", s)
        print("final RAM sha256:", end_hash)
        print("screenshot:", end_shot)
    print(f"elapsed {time.time()-t0:.1f}s")

    out = {"inputs": str(args.inputs), "frames": len(rows),
           "final_state": dict(s), "final_ram_sha256": end_hash,
           "screenshot": str(end_shot),
           "elapsed_s": round(time.time() - t0, 1)}
    if args.expect:
        out["expected_ram_sha256"] = args.expect
        out["match"] = (end_hash == args.expect)
    (LOGS_DIR / f"{args.tag}.json").write_text(json.dumps(out, indent=2))
    print("RESULT:", "PASS" if out.get("match", False) else "NO MATCH / no expectation")
    return 0 if out.get("match", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
