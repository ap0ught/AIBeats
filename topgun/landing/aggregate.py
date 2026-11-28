#!/usr/bin/env python3
"""Aggregate landing-search workers into one honest report."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from topgun.emulator import LOGS_DIR


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v2")
    args = ap.parse_args()
    recs = []
    for p in sorted(LOGS_DIR.glob(f"landing_{args.tag}_w*.jsonl")):
        for line in p.read_text().splitlines():
            r = json.loads(line)
            r["worker"] = int(p.stem.split("_w")[1].split(".")[0])
            recs.append(r)
    if not recs:
        raise SystemExit("no attempts logged")
    for r in recs:
        r["success_recomputed"] = (r["distance"] == 0)
    ok = [r for r in recs if r["success_recomputed"]]
    best = min(recs, key=lambda r: (r["distance"], r["attempt"]))
    cues = {}
    for r in recs:
        for k, v in r.get("cues_seen", {}).items():
            cues[k] = cues.get(k, 0) + v
    out = {
        "tag": args.tag, "attempts": len(recs),
        "successes": len(ok),
        "success_rate": len(ok) / len(recs),
        "best_distance": best["distance"],
        "first_success_attempt": min((r["attempt"] for r in ok), default=None),
        "best_params": best["params"],
        "cues_consumed_total": cues,
        "attempts_detail": [{k: r[k] for k in ("worker", "attempt", "success_recomputed",
                                                "distance", "frames", "final_ram_sha256")}
                            for r in recs],
    }
    p = LOGS_DIR / f"landing_{args.tag}_search_report.json"
    p.write_text(json.dumps(out, indent=2))
    print(json.dumps({k: v for k, v in out.items() if k != "attempts_detail"}, indent=2))
    print("wrote", p)


if __name__ == "__main__":
    main()
