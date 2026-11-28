"""Python side of the BizHawk bridge for Top Gun (NES, MMC5 + guidance ROM).

Adapted from Bears Gaming Den's AI-Beats-Contra harness (contra/emulator.py) for
Linux / BizHawk 2.11.1 under Mono. Same design: a private BizHawk config per
instance, bridge.lua passed with --lua, the TCP port in --userdata, one state
line (named RAM bytes) per emulated frame.

    python tools/smoke.py

Environment:
    TOPGUN_CORE       NES core to load (default: NesHawk, the accurate core)
    TOPGUN_CONNECT_TIMEOUT   seconds to wait for EmuHawk (default 180)
    TOPGUN_BIZHAWK    alternate BizHawk 2.11.1 linux-x64 directory

No ROM data is written. A run is inputs only; poke() is for analysis, never for
the final player.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import time
import uuid
from pathlib import Path
from typing import Iterable, Sequence

from .inputs import BUTTONS, to_hex, write_inputs

PROJECT = Path(__file__).resolve().parent.parent
BIZHAWK_DIR = Path(os.environ.get(
    "TOPGUN_BIZHAWK",
    str(Path.home() / "code/games/magician-nes-bizhawk/BizHawk-2.11.1-linux-x64")))
LAUNCHER = BIZHAWK_DIR / "EmuHawkMono.sh"
EMUHAWK = BIZHAWK_DIR / "EmuHawk.exe"
# Bring your own ROM; see roms/README.md for the expected names and hashes.
# v2 supersedes the original guidance IPS: it fixes the overlapping ALT/SPD
# status text and moves scratch RAM out of stock state. See REPORT.md.
ROM = Path(os.environ.get(
    "TOPGUN_ROM", str(PROJECT / "roms" / "Top Gun (USA) (MMC5 + Guidance v2).nes")))
ROM_SHA256 = "92dddaa6dfaabc1c0179d43a4a0a8eac73da317037b82eb3b10c9a6cb17d83b8"
ORIGINAL_ROM = Path(os.environ.get(
    "TOPGUN_V1_ROM", str(PROJECT / "roms" / "Top Gun (USA) (MMC5 + Guidance).nes")))
ORIGINAL_ROM_SHA256 = "3e2257084d63f28ca6cab3a59a5dba54ea3b97067debced262cfb7cf14c0dfb9"
BRIDGE_LUA = PROJECT / "bridge.lua"
STATES_DIR = PROJECT / "states"
SHOTS_DIR = PROJECT / "shots"
LOGS_DIR = PROJECT / "logs"
KNOWLEDGE_DIR = PROJECT / "knowledge"
DEFAULT_CORE = "NesHawk"


class State(dict):
    """One frame's reported RAM fields, with attribute access (unknown -> 0)."""

    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError:
            return 0

    @classmethod
    def parse(cls, line: str) -> "State":
        s = cls()
        for tok in line.split():
            k, _, v = tok.partition("=")
            s[k] = int(v)
        return s

    def __str__(self) -> str:
        return " ".join(f"{k}={v}" for k, v in self.items())


def load_fields() -> dict[str, int]:
    p = KNOWLEDGE_DIR / "ram.json"
    j = json.loads(p.read_text(encoding="utf-8"))
    j = j.get("fields", j)
    return {k: int(v, 0) if isinstance(v, str) else int(v) for k, v in j.items()}


class BizHawk:
    """One EmuHawk instance driven frame by frame over TCP."""

    def __init__(self, rom: Path = ROM, fast: bool = True, log_name: str | None = None,
                 fields: dict[str, int] | None = None, core: str | None = None):
        for d in (STATES_DIR, SHOTS_DIR, LOGS_DIR, KNOWLEDGE_DIR):
            d.mkdir(parents=True, exist_ok=True)
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]
        (PROJECT / ".bridge_port").write_text(str(port))
        log_name = log_name or f"emuhawk_{int(time.time())}.log"
        log_path = LOGS_DIR / log_name
        self._logfile = open(log_path, "w")
        self.private_dir = PROJECT / "emu_tmp" / f"{os.getpid()}_{uuid.uuid4().hex[:8]}"
        self.private_dir.mkdir(parents=True, exist_ok=True)
        conf = json.loads((BIZHAWK_DIR / "config.ini").read_text(encoding="utf-8-sig"))
        if "Rewind" in conf:
            conf["Rewind"]["Enabled"] = False
        self.core = core or os.environ.get("TOPGUN_CORE") or DEFAULT_CORE
        conf["PreferredCores"]["NES"] = self.core
        cfg = self.private_dir / "config.ini"
        cfg.write_text(json.dumps(conf, indent=1), encoding="utf-8")
        args = [str(LAUNCHER), f"--config={cfg}", f"--lua={BRIDGE_LUA}",
                f"--userdata=port:{port}", str(rom)]
        self.proc = subprocess.Popen(args, cwd=str(BIZHAWK_DIR),
                                     stdout=self._logfile, stderr=subprocess.STDOUT)
        self.pid = self.proc.pid
        srv.settimeout(float(os.environ.get("TOPGUN_CONNECT_TIMEOUT", 180)))
        try:
            self.conn, _ = srv.accept()
        except socket.timeout:
            self.proc.kill()
            raise RuntimeError("EmuHawk never connected to the bridge; see " + str(log_path))
        finally:
            srv.close()
        self.conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.conn.settimeout(300)
        self._rf = self.conn.makefile("rb")
        self.inputs: list[tuple[str, ...]] = []
        self.events: list[tuple[int, str]] = []
        self.trace_lines: list[str] = []
        assert self.cmd("ping") == "pong"
        self.info = self.coreinfo()
        if self.info["core_seen"].lower() != self.core.lower():
            self.close()
            raise RuntimeError(f"wrong NES core loaded: wanted {self.core}, "
                               f"memory domains say {self.info['core_seen']}")
        self.set_fields(fields if fields is not None else load_fields())
        if fast:
            self.fast()
        return

    # -- low level -------------------------------------------------------
    def cmd(self, line: str) -> str:
        self.conn.sendall((line + "\n").encode())
        resp = self._rf.readline()
        if not resp:
            code = None
            try:
                code = self.proc.wait(timeout=2)
            except Exception:
                pass
            how = "still running" if code is None else f"exit code {code}"
            raise RuntimeError(f"bridge connection lost: EmuHawk {how}; "
                               f"log {getattr(self._logfile, 'name', '?')}")
        resp = resp.decode("latin-1").rstrip("\n")
        if resp.startswith("err "):
            raise RuntimeError(resp)
        return resp

    def coreinfo(self) -> dict:
        d = {}
        for part in self.cmd("coreinfo").split(";"):
            k, _, v = part.partition("=")
            d[k] = v
        d["domains"] = d.get("domains", "").split("|")
        d["core_seen"] = "NesHawk" if "PPU Bus" in d["domains"] else "quickerNES"
        return d

    def set_fields(self, fields: dict[str, int]) -> None:
        self.fields = dict(fields)
        self.cmd("fields " + ",".join(f"{k}:{v}" for k, v in fields.items()))

    def trace(self, on: bool) -> None:
        self._trace = bool(on)
        self.cmd("trace on" if on else "trace off")

    # -- control ---------------------------------------------------------
    def step(self, buttons: Iterable[str] | str = (), frames: int = 1) -> State:
        if isinstance(buttons, str):
            buttons = tuple(b for b in buttons.replace("+", ",").split(",") if b)
        btn = tuple(buttons)
        for b in btn:
            if b not in BUTTONS:
                raise ValueError(f"unknown button {b!r}")
        self.inputs.extend([btn] * frames)
        resp = self.cmd(f"step {frames} {','.join(btn) or '-'}")
        if getattr(self, "_trace", False):
            lines = resp.split(";")
            self.trace_lines.extend(lines)
            return State.parse(lines[-1])
        return State.parse(resp)

    def run(self, rows: Sequence[Iterable[str]], chunk: int = 1000) -> State:
        """Play per-frame inputs; one round trip per `chunk` frames."""
        rows = [tuple(r) for r in rows]
        s = None
        for i in range(0, len(rows), chunk):
            part = rows[i:i + chunk]
            self.inputs.extend(part)
            resp = self.cmd("stepx " + to_hex(part))
            lines = resp.split(";") if getattr(self, "_trace", False) else [resp]
            if getattr(self, "_trace", False):
                self.trace_lines.extend(lines)
            s = State.parse(lines[-1])
        return s if s is not None else self.state()

    def state(self) -> State:
        return State.parse(self.cmd("state"))

    def ram(self, addr: int, length: int = 1) -> bytes:
        return bytes.fromhex(self.cmd(f"ram {addr} {length}"))

    def ram_all(self) -> bytes:
        return self.ram(0, 0x800)

    def byte(self, addr: int) -> int:
        return self.ram(addr, 1)[0]

    def ram_domain(self, domain: str, addr: int, length: int) -> bytes:
        return bytes.fromhex(self.cmd(f"ramd {domain.replace(' ', '_')} {addr} {length}"))

    def save(self, name: str) -> Path:
        p = STATES_DIR / f"{name}.State"
        p.parent.mkdir(parents=True, exist_ok=True)
        self.cmd(f"save {p}")
        return p

    def load(self, name: str) -> State:
        p = STATES_DIR / f"{name}.State"
        if self.cmd(f"load {p}") != "ok":
            raise RuntimeError(f"savestate load failed: {p}")
        return self.state()

    def msave(self) -> str:
        return self.cmd("msave")

    def mload(self, sid: str) -> State:
        self.cmd(f"mload {sid}")
        return self.state()

    def mfree(self, sid: str) -> None:
        self.cmd(f"mfree {sid}")

    def poke(self, addr: int, val: int) -> None:
        """DEBUG ONLY: write one RAM byte. A run never calls this."""
        self.cmd(f"poke {addr} {val & 0xFF}")

    def screenshot(self, name: str) -> Path:
        p = SHOTS_DIR / f"{name}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        self.cmd(f"screenshot {p}")
        return p

    def fast(self) -> None:
        self.cmd("fast")

    def normal(self) -> None:
        self.cmd("normal")

    def frameskip(self, n: int) -> None:
        self.cmd(f"frameskip {n}")

    def reset(self) -> State:
        self.inputs.clear()
        return State.parse(self.cmd("reset"))

    def wait(self, frames: int) -> State:
        return self.step((), frames)

    def note(self, text: str) -> None:
        self.events.append((len(self.inputs) + 1, text))

    def save_inputs(self, name: str, comment: str = "") -> Path:
        p = write_inputs(LOGS_DIR / f"{name}.inputs.txt", self.inputs,
                         comment or f"core={self.core}")
        with open(LOGS_DIR / f"{name}.events.txt", "w", encoding="utf-8") as f:
            for frame, text in self.events:
                f.write(f"{frame}\t{text}\n")
        return p

    def save_trace(self, name: str) -> Path:
        p = LOGS_DIR / f"{name}.trace.txt"
        with open(p, "w", encoding="utf-8") as f:
            for i, (btn, line) in enumerate(zip(self.inputs, self.trace_lines)):
                f.write(f"{i + 1}\t{'+'.join(btn)}\t{line}\n")
        return p

    def close(self) -> None:
        try:
            self.cmd("quit")
        except Exception:
            pass
        try:
            self.conn.close()
        except Exception:
            pass
        try:
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()                 # our own child, by handle
            try:
                self.proc.wait(timeout=5)
            except Exception:
                pass
        try:
            self._logfile.close()
        except Exception:
            pass
        shutil.rmtree(self.private_dir, ignore_errors=True)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
