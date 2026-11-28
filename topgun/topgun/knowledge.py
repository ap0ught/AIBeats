"""What the player knows about Top Gun (USA) MMC5 + guidance.

Sources:
  * top-gun-mmc5-guidance-report.md (reverse-engineered landing/tanker values)
  * /tmp/opencode/topgun/work/build.py (the guidance patch source)
  * direct observation of the reference TAS replay on the patched ROM
    (knowledge/RAM_MAP.md records the measurements)

The player never writes RAM. It only reads these bytes and the HUD command
buffer, then chooses controller buttons.
"""
from __future__ import annotations

# --- flight state (CPU RAM) -------------------------------------------------
ALT_LO, ALT_HI, ALT_FLAG = 0x3D, 0x3E, 0x3F
SPD_LO, SPD_HI = 0x40, 0x41
SPEED_TARGET_LO = 0x38
ALIGN = 0xFD
PAD = 0xF1

# --- tanker connection inputs (CPU RAM) -------------------------------------
TANK_LAT = 0x04CD          # lateral offset, want 0..3
TANK_DIST = 0x031E         # distance, want $B4
TANK_VERT = 0x0338         # vertical/pitch, want $80

# --- scratch written by the guidance IPS ------------------------------------
ALTST = 0x0541             # 0 = ALT LO, 1 = OK, 2 = ALT HI
SPDST = 0x0542             # 0 = SPD LO, 1 = OK, 2 = SPD HI
DB_DIR = 0x0543            # 0 = centred, 1 = LEFT, 2 = RIGHT (debounced)
DB_CNT = 0x0544
G_PHASE = 0x0545           # $1A & 7 at last carrier cue
G_PHASE2 = 0x0546
CYCLE = 0x0547
LATBAD = 0x0548
VERBAD = 0x0549
DISTBAD = 0x054A

HUD_BASE, HUD_LEN = 0x0700, 0x100
HUD_MARKERS = (0x4A, 0x5A, 0x6A)   # row 0 / row 1 / row 2


def decode_hud(buf: bytes) -> tuple[str, ...]:
    """Decode *all* HUD text rows from a $0700-$07FF snapshot.

    The stock game and the guidance patch both use 01 2A <0x4A|0x5A|0x6A> as a
    row marker, so the guidance rows cannot be told apart by marker alone --
    the caller searches the decoded text for the new labels (PAD DOWN, ALT LO,
    ON CENTER, ...). Font: A-Z = $10-$29, O = $01, I = $02, space = $00/$0F.
    """
    def dec(x: int) -> str:
        if 0x10 <= x <= 0x29:
            return chr(0x41 + x - 0x10)
        if x == 0x01:
            return "O"
        if x == 0x02:
            return "I"
        if x in (0x00, 0x0F):
            return " "
        return ""
    out = []
    for i in range(len(buf) - 16):
        if buf[i] == 0x01 and buf[i + 1] == 0x2A and buf[i + 2] in HUD_MARKERS:
            out.append("".join(dec(c) for c in buf[i + 3:i + 16]).strip())
    return tuple(out)


def guidance_rows(rows: tuple[str, ...]) -> tuple[str, str, str]:
    """Pick the three new guidance rows out of a decoded HUD snapshot."""
    keys = ("PAD ", "ALT ", "SPD ", "THR", "BRK", "LEFT", "RIGHT", "ON CENTER")
    found = [r for r in rows if any(k in r for k in keys)]
    return tuple((found + ["", "", ""])[:3])  # type: ignore[return-value]


def bcd(lo: int, hi: int) -> int:
    """Two BCD digits as an integer (Top Gun stores altitude/speed in BCD)."""
    return (hi & 0x0F) * 10 + (lo & 0x0F)


def carrier_window(rows: tuple[str, str, str]) -> bool:
    """True while the new carrier guidance overlay is on screen."""
    joined = " ".join(rows)
    return any(k in joined for k in ("ALT", "SPD", "PAD", "THR", "BRK", "LEFT", "RIGHT", "CENTER"))


def tanker_window(state) -> bool:
    """True while the tanker guidance hook is being invoked.

    The hook is called from the tanker message renderer; its scratch bytes
    persist after the approach, so the caller also checks the tanker inputs.
    """
    return bool(state.get("cycle", 0)) and any(
        state.get(k, 0) for k in ("latbad", "verbad", "distbad"))


def guidance_action(rows: tuple[str, str, str]) -> dict:
    """Map the displayed guidance cues to candidate controller actions.

    These are ADVICE, not commands: the player combines them with the current
    input and its own safety checks before pressing anything.
    """
    j = " ".join(rows).upper()
    a = {"pitch": None, "throttle": None, "align": None}
    if "PAD DOWN" in j:
        a["pitch"] = "Down"
    elif "PAD UP" in j:
        a["pitch"] = "Up"
    if "THR" in j:
        a["throttle"] = "A"
    elif "BRK" in j:
        a["throttle"] = "B"
    if "LEFT" in j:
        a["align"] = "Left"
    elif "RIGHT" in j:
        a["align"] = "Right"
    elif "CENTER" in j:
        a["align"] = None
    return a
