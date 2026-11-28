#!/usr/bin/env python3
"""Create the carrier-approach savestate and the reference success signature.

Plays TrenchAce's movie forward to the frame immediately before the guidance
overlay first appears, saves a BizHawk savestate there, then plays the reference
landing inputs from the same state to capture what a SUCCESSFUL landing looks
like in RAM.

    python landing/make_state.py --tag v2
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from topgun.emulator import BizHawk, LOGS_DIR, ROM, ROM_SHA256
from topgun.inputs import fm2_fields
from topgun import knowledge as K

MOVIE = Path(__file__).resolve().parent.parent / "reference" / "TrenchAce-2177M-original.fm2"
PRE_FRAME = 12873          # 1-based TAS frame count before the first guidance row (12874)
SUCCESS_FRAME = 13470      # 1-based frame on the "MISSION ACCOMPLISHED" screen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v2")
    ap.add_argument("--pre", type=int, default=PRE_FRAME)
    ap.add_argument("--success", type=int, default=SUCCESS_FRAME)
    args = ap.parse_args()

    rows = fm2_fields(MOVIE)
    assert hashlib.sha256(ROM.read_bytes()).hexdigest() == ROM_SHA256
    with BizHawk(log_name=f"make_state_{args.tag}.log") as e:
        s = e.run(rows[:args.pre], chunk=1000)
        pre_hash = hashlib.sha256(e.ram_all()).hexdigest()
        state_path = e.save(f"carrier_approach_{args.tag}")
        state_hash = hashlib.sha256(state_path.read_bytes()).hexdigest()
        print("pre-state frame", s.frame, "ram sha256", pre_hash)
        print("savestate", state_path, "sha256", state_hash)

        # Reload to prove the state restores exactly, then play the reference
        # landing. The 1-based input list index `pre` is the next row to play.
        s2 = e.load(f"carrier_approach_{args.tag}")
        assert s2.frame == s.frame, (s2.frame, s.frame)
        assert hashlib.sha256(e.ram_all()).hexdigest() == pre_hash
        e.run(rows[args.pre:args.success], chunk=500)
        suc = e.state()
        suc_ram = e.ram_all()
        suc_hash = hashlib.sha256(suc_ram).hexdigest()
        shot = e.screenshot(f"landing_success_reference_{args.tag}")
        print("success-state", suc, "ram sha256", suc_hash, "shot", shot)

    out = {
        "rom": str(ROM), "rom_sha256": ROM_SHA256,
        "pre_frame": args.pre, "pre_ram_sha256": pre_hash,
        "savestate": str(state_path), "savestate_sha256": state_hash,
        "success_frame": args.success, "success_ram_sha256": suc_hash,
        "success_ram_hex": suc_ram.hex(),
        "success_state": dict(suc), "success_screenshot": str(shot),
    }
    p = LOGS_DIR / f"landing_state_{args.tag}.json"
    p.write_text(json.dumps(out, indent=2))
    print("wrote", p)


if __name__ == "__main__":
    main()
