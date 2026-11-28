#!/usr/bin/env python3
"""Search for a reliable carrier-landing policy from a fixed savestate.

Every attempt loads the SAME savestate, so all attempts are comparable. The
controller reads RAM and the guidance HUD each frame and decides the buttons;
no input stream from the TAS is replayed during an attempt (the TAS is only
used to create the start state and the reference success signature).

    python landing/search.py --tag v2 --attempts 100 --worker 0 --seed 1

Writes logs/landing_<tag>_w<worker>.jsonl (one record per attempt) and
logs/landing_<tag>_w<worker>_best.json (best parameters found by this worker).
"""
import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from topgun.emulator import BizHawk, LOGS_DIR, ROM, ROM_SHA256
from topgun import knowledge as K
from landing.policy import Params, LandingController, mutate

REF = json.loads((LOGS_DIR / "landing_state_v2.json").read_text()) if (LOGS_DIR / "landing_state_v2.json").exists() else None


def load_ref(tag: str) -> dict:
    return json.loads((LOGS_DIR / f"landing_state_{tag}.json").read_text())


def hamming(a: bytes, b: bytes) -> int:
    # $F1 is the game's decoded controller byte; it depends on which buttons
    # happen to be held at the evaluation frame and is not a game-outcome state.
    return sum(x != y for i, (x, y) in enumerate(zip(a, b)) if i != 0xF1)


def one_attempt(e: BizHawk, state: str, params: Params, ref: dict,
                max_frames: int, eval_offset: int, tag: str, attempt: int,
                keep_trace: bool = False) -> dict:
    e.load(state)
    ctrl = LandingController(params)
    rows = []
    end_ram = None
    for f in range(max_frames):
        s = e.state()
        hud = K.decode_hud(e.ram(K.HUD_BASE, K.HUD_LEN))
        btn, note = ctrl.decide(s, hud, f)
        e.step(btn, 1)
        if keep_trace or f < 3 or f % 100 == 0 or f >= max_frames - 3:
            rows.append({"f": f, "frame": s.frame, "b": list(btn), "note": note,
                         "hud": [r for r in hud if any(k in r for k in
                                 ("PAD ", "ALT ", "SPD ", "THR", "BRK", "LEFT", "RIGHT", "ON LINE"))],
                         "altst": s.altst, "spdst": s.spdst, "dbdir": s.dbdir,
                         "alt": f"{s.althi:02X}{s.altlo:02X}", "spd": f"{s.spdhi:02X}{s.spdlo:02X}",
                         "align": s.align, "phase": s.phase, "grade": s.grade})
        if f + 1 == eval_offset:
            end_ram = e.ram_all()
    if end_ram is None:
        end_ram = e.ram_all()
    final_hash = hashlib.sha256(end_ram).hexdigest()
    ref_ram = bytes.fromhex(ref["success_ram_hex"])
    dist = hamming(end_ram, ref_ram)
    success = dist == 0        # $F1 (controller byte) excluded from the comparison
    return {
        "attempt": attempt, "params": params.as_dict(),
        "success": success, "distance": dist, "frames": max_frames,
        "final_ram_sha256": final_hash, "cues_seen": ctrl.cues_seen,
        "near_hex": end_ram.hex() if dist <= 8 else None,
        "trace": rows,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v2")
    ap.add_argument("--attempts", type=int, default=100)
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--max-frames", type=int, default=597,
                    help="frames from state to evaluation (SUCCESS_FRAME - PRE_FRAME)")
    ap.add_argument("--keep-trace", action="store_true")
    args = ap.parse_args()

    assert hashlib.sha256(ROM.read_bytes()).hexdigest() == ROM_SHA256
    ref = load_ref(args.tag)
    state = f"carrier_approach_{args.tag}"
    out = LOGS_DIR / f"landing_{args.tag}_w{args.worker}.jsonl"
    best_path = LOGS_DIR / f"landing_{args.tag}_w{args.worker}_best.json"
    eval_offset = ref["success_frame"] - ref["pre_frame"]
    rng = random.Random(args.seed)

    # Hand-designed seeds: pure prompt-following, brake-only (the TAS's main
    # action), and a longer-idle variant. Search mutates the best of these.
    pool = [
        Params.from_dict(dict(brake_on_spd_hi=1, pitch_len=6, pitch_cooldown=20,
                              align_len=3, align_cooldown=30)),
        Params.from_dict(dict(brake_on_spd_hi=1, pitch_down_when_alt_lo=0,
                              pitch_up_when_alt_hi=0, use_align_cue=0,
                              brake_floor=135)),
        Params.from_dict(dict(brake_on_spd_hi=1, pitch_len=10, pitch_cooldown=40,
                              align_len=5, align_cooldown=40, idle_start=60)),
    ]
    best = None
    t0 = time.time()
    with BizHawk(log_name=f"landing_{args.tag}_w{args.worker}.log") as e:
        for i in range(args.attempts):
            p = pool[i] if i < len(pool) else mutate(best[1] if best else pool[0], rng)
            r = one_attempt(e, state, p, ref, args.max_frames, eval_offset,
                            args.tag, i, args.keep_trace)
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(r) + "\n")
            if best is None or (r["success"], -r["distance"]) > (best[0]["success"], -best[0]["distance"]):
                best = (r, p)
                best_path.write_text(json.dumps({"attempt": i, "params": p.as_dict(),
                                                 "success": r["success"], "distance": r["distance"]}, indent=2))
            print(f"w{args.worker} attempt {i:3d} success={r['success']} dist={r['distance']:4d} "
                  f"best={best[0]['success']}/{best[0]['distance']} elapsed={time.time()-t0:.0f}s", flush=True)
    print("BEST", best_path.read_text())


if __name__ == "__main__":
    main()
