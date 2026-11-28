"""Smoke-test the bridge: launch BizHawk/NesHawk on the patched ROM, step 240
frames, dump the core info and a few RAM bytes, take a screenshot, quit.

    python tools/smoke.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from topgun.emulator import BizHawk

with BizHawk(log_name="smoke.log") as e:
    print("coreinfo:", {k: v for k, v in e.info.items() if k != "domains"})
    print("domains:", e.info["domains"])
    s = e.wait(240)
    print("state after 240 frames:", s)
    print("ram 0x3D-0x41:", e.ram(0x3D, 5).hex())
    print("screenshot:", e.screenshot("smoke_240"))
