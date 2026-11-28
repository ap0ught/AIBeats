#!/usr/bin/env python3
"""Re-run the best-found landing policy N times from the same savestate.

This is the reliability check: a single lucky success is not enough.

    python landing/replay_best.py --tag v2 --reps 10
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from topgun.emulator import BizHawk, LOGS_DIR, ROM, ROM_SHA256
from landing.policy import Params
from landing.search import load_ref, one_attempt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v2")
    ap.add_argument("--reps", type=int, default=10)
    ap.add_argument("--out", default="", help="output JSON name")
    ap.add_argument("--best", default="", help="explicit params JSON file (optional)")
    args = ap.parse_args()
    import hashlib
    assert hashlib.sha256(ROM.read_bytes()).hexdigest() == ROM_SHA256
    ref = load_ref(args.tag)
    if args.best:
        best = json.loads(Path(args.best).read_text())
    else:
        cands = sorted(LOGS_DIR.glob(f"landing_{args.tag}_w*_best.json"))
        if not cands:
            raise SystemExit("no best policy found; run search.py first")
        best = max((json.loads(p.read_text()) for p in cands), key=lambda x: (x["success"], -x["distance"]))
    print("best policy:", json.dumps(best), flush=True)
    params = Params.from_dict(best["params"])
    ev = ref["success_frame"] - ref["pre_frame"]
    results = []
    with BizHawk(log_name=f"replay_best_{args.tag}.log") as e:
        for i in range(args.reps):
            r = one_attempt(e, f"carrier_approach_{args.tag}", params, ref, ev + 3, ev,
                            args.tag, i, keep_trace=False)
            results.append({"rep": i, "success": r["success"], "distance": r["distance"]})
            print(f"rep {i}: success={r['success']} distance={r['distance']}", flush=True)
    out = {"best": best, "reps": results,
           "success_rate": sum(x["success"] for x in results) / len(results)}
    p = LOGS_DIR / (args.out or f"landing_{args.tag}_reliability.json")
    p.write_text(json.dumps(out, indent=2))
    print("wrote", p, "success rate", out["success_rate"])


if __name__ == "__main__":
    main()
