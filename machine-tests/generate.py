#!/usr/bin/env python3
"""Generate the ProtoTRAK SLX machine-test programs, their listings and the checklist.

Run from anywhere:

    python3 machine-tests/generate.py

Writes (never edit these by hand; edit this script and re-run):

    machine-tests/cam/*.CAM      programs to copy to the USB stick
    machine-tests/LISTINGS.md    every program, line by line, for reading beside the control
    machine-tests/CHECKLIST.md   the printable run sheet

Standard library only. Python 3.9 or later.

Conventions used by every program:
- X is a diameter, Z0 is the finished part face, the part lies in -Z, +Z is away from the chuck.
- Inch files use 4 decimals, metric files 3 (manual 24494, section 12.12.2, note 1).
- Lines end in CR LF (manual note 3) except where a test says otherwise.
- Header comments use only the characters the Autodesk ProtoTRAK post allows:
  A-Z 0-9 space . , = _ -   (downloads/autodesk/prototrak_turning.cps, permittedCommentChars).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

HERE = Path(__file__).resolve().parent
CAM_DIR = HERE / "cam"
SAFE_COMMENT = re.compile(r"[ A-Z0-9.,=_-]*")
MAX_HEADER_COMMENT = 64
USB_FOLDER = "PTTESTS"


# ----------------------------------------------------------------------------- units


@dataclass(frozen=True)
class Units:
    code: str  # IN or MM, used in file names
    gword: str  # G20 or G21
    dec: int  # decimals for coordinates
    label: str  # INCH or MM
    feed: float  # ordinary cutting feed per minute
    feed_slow: float  # drilling and boring feed per minute


IN = Units("IN", "G20", 4, "INCH", 5.0, 3.0)
MM = Units("MM", "G21", 3, "MM", 125.0, 75.0)
BOTH = (IN, MM)


def n(v: float, u: Units, dec: int | None = None) -> str:
    """Plain coordinate word value, always with a decimal point."""
    d = u.dec if dec is None else dec
    text = f"{v:.{d}f}"
    return "0." + "0" * d if text.startswith("-0.") and float(text) == 0 else text


def legacy(v: float, u: Units, suffix: str = "A") -> str:
    """Legacy SWI value: explicit sign, fixed decimals, A (absolute) or I (incremental) suffix."""
    sign = "+" if v >= 0 else "-"
    return f"{sign}{abs(v):.{u.dec}f}{suffix}"


def feed(v: float) -> str:
    return f"{v:.1f}" if v >= 1 else f"{v:.4f}".rstrip("0")


# ----------------------------------------------------------------------------- program builder


class Prog:
    """Collects program lines and tracks the current position (X as diameter)."""

    def __init__(self, u: Units):
        self.u = u
        self.lines: list[str] = []
        self.x: float | None = None
        self.z: float | None = None

    def raw(self, *lines: str) -> "Prog":
        self.lines.extend(lines)
        return self

    def g0(self, x: float, z: float, tail: str = "") -> "Prog":
        self.lines.append(f"G00 X{n(x, self.u)} Z{n(z, self.u)}{tail}")
        self.x, self.z = x, z
        return self

    def g1(self, x: float, z: float, f: float | None = None, pre: str = "", tail: str = "") -> "Prog":
        words = [f"G01{pre}", f"X{n(x, self.u)}", f"Z{n(z, self.u)}"]
        if f is not None:
            words.append(f"F{feed(f)}")
        self.lines.append(" ".join(words) + tail)
        self.x, self.z = x, z
        return self

    def arc(self, code: str, x: float, z: float, cx: float, cz: float, *, i_scale: float = 1.0,
            k_offset: float = 0.0, check: bool = True) -> "Prog":
        """Arc to (x, z) about centre (cx diameter, cz). I and K are incremental from the start.

        i_scale=1 writes I as a radius increment, 2 as a diameter increment. k_offset moves the
        written centre on purpose (arc-consistency tests); check verifies the true centre.
        """
        sr, er, cr = self.x / 2, x / 2, cx / 2
        if check:
            r1 = math.hypot(sr - cr, self.z - cz)
            r2 = math.hypot(er - cr, z - cz)
            assert abs(r1 - r2) < 1e-9, f"inconsistent arc {r1} vs {r2}"
        i = (cr - sr) * i_scale
        k = (cz - self.z) + k_offset
        self.lines.append(f"{code} X{n(x, self.u)} Z{n(z, self.u)} I{n(i, self.u)} K{n(k, self.u)}")
        self.x, self.z = x, z
        return self


def header(stem: str, title: str, lines: list[str], test_id: str, run: str = "VIEW ONLY - DO NOT RUN") -> list[str]:
    out = [f"{stem} - {title}", *lines, run, f"FULL STEPS IN CHECKLIST.MD UNDER {test_id}"]
    for c in out:
        assert SAFE_COMMENT.fullmatch(c), f"unsafe header comment: {c!r}"
        assert len(c) <= MAX_HEADER_COMMENT, f"header comment too long ({len(c)}): {c!r}"
    return [f"({c})" for c in out]


def preamble(u: Units, tool: int, rpm: int, *, minimal: bool = False) -> list[str]:
    if minimal:
        return [u.gword, f"T{tool:02d} M06", f"S{rpm}"]
    return ["G98 G40", u.gword, f"T{tool:02d} M06", f"G97 S{rpm} M03"]


def ending(minimal: bool = False) -> list[str]:
    return ["M30", "%"] if minimal else ["M09", "M30", "%"]


# ----------------------------------------------------------------------------- geometry


@dataclass(frozen=True)
class P1Dims:
    """Profile P1: face, convex R, OD1, concave R into a shoulder, OD2, 45 deg chamfer."""

    clear: float  # Z clearance in front of the face
    d_face: float  # diameter where the face meets the convex arc
    d_od1: float
    r: float  # both arc radii
    z_od1_end: float
    d_od2: float
    z_od2_end: float
    d_ch: float  # chamfer end diameter
    z_ch: float


P1 = {
    "IN": P1Dims(0.1, 0.5, 1.0, 0.25, -0.75, 1.5, -1.25, 1.7, -1.35),
    "MM": P1Dims(2.0, 12.0, 24.0, 6.0, -18.0, 36.0, -30.0, 40.0, -32.0),
}


def p1(p: Prog, *, convex: str = "G03", concave: str = "G02", comp: str = "", trailing: dict | None = None) -> Prog:
    """Append profile P1 to p. comp is '', ' G41' or ' G42' (applied on the approach line)."""
    d = P1[p.u.code]
    t = trailing or {}
    p.g0(0.0, d.clear, t.get(1, ""))
    p.g1(0.0, 0.0, p.u.feed, pre=comp, tail=t.get(2, ""))
    p.g1(d.d_face, 0.0, tail=t.get(3, ""))
    p.arc(convex, d.d_od1, -d.r, d.d_face, -d.r)
    p.g1(d.d_od1, d.z_od1_end, tail=t.get(5, ""))
    p.arc(concave, d.d_od2, d.z_od1_end - d.r, d.d_od2, d.z_od1_end)
    p.g1(d.d_od2, d.z_od2_end, tail=t.get(7, ""))
    p.g1(d.d_ch, d.z_ch, tail=t.get(8, ""))
    p.lines.append(f"G00{' G40' if comp else ''} X{n(d.d_ch, p.u)} Z{n(d.clear, p.u)}")
    p.x, p.z = d.d_ch, d.clear
    return p


def p1_expected(u: Units) -> list[str]:
    d = P1[u.code]
    f = lambda v: n(v, u)  # noqa: E731
    return [
        f"E1 POSN  X{f(0)} Z{f(d.clear)}",
        f"E2 TURN  X{f(0)} Z{f(d.clear)} to X{f(0)} Z{f(0)}",
        f"E3 TURN  X{f(0)} Z{f(0)} to X{f(d.d_face)} Z{f(0)}  (face)",
        f"E4 ARC   to X{f(d.d_od1)} Z{f(-d.r)}  R{f(d.r)}  (convex corner)",
        f"E5 TURN  to X{f(d.d_od1)} Z{f(d.z_od1_end)}  (OD1)",
        f"E6 ARC   to X{f(d.d_od2)} Z{f(d.z_od1_end - d.r)}  R{f(d.r)}  (concave fillet)",
        f"E7 TURN  to X{f(d.d_od2)} Z{f(d.z_od2_end)}  (OD2)",
        f"E8 TURN  to X{f(d.d_ch)} Z{f(d.z_ch)}  (45 deg chamfer)",
        f"E9 POSN  X{f(d.d_ch)} Z{f(d.clear)}",
    ]


# ----------------------------------------------------------------------------- thread data

THREAD = {
    # 60 degree threads. Minor diameters: external UN d - 1.22687P, internal UN D - 1.08253P;
    # ISO metric d3 = d - 1.22687P, D1 = D - 1.08253P (basic profile values).
    "IN": dict(major=1.0, pitch=0.125, zb=0.25, ze=-1.0, np=8, rpm=300, minor_ext=0.8466,
               minor_int=0.8647, taper_end=1.05, name="1.000-8 UNC"),
    "MM": dict(major=24.0, pitch=3.0, zb=6.0, ze=-25.0, np=10, rpm=200, minor_ext=20.319,
               minor_int=20.752, taper_end=25.0, name="M24X3"),
}


def g137(u: Units, *, xb=None, zb=None, xe=None, ze=None, xe_suffix="A", sp="SP01", a="A29.500",
         si=1, st=1, tool=12, semicolon=False, code="G137", xm=None) -> str:
    t = THREAD[u.code]
    xb = t["major"] if xb is None else xb
    zb = t["zb"] if zb is None else zb
    ze = t["ze"] if ze is None else ze
    if xe is None:
        xe = t["major"] if xe_suffix == "A" else 0.0
    words = [code, f"XB{legacy(xb, u)}", f"ZB{legacy(zb, u)}"]
    if xm is not None:
        words.append(f"XM{legacy(xm, u)}")
    words += [f"XE{legacy(xe, u, xe_suffix)}", f"ZE{legacy(ze, u)}", f"PI{t['pitch']:.{u.dec}f}",
              f"NP{t['np']:02d}", sp, a, f"SI{si}", f"ST{st:02d}", f"S{t['rpm']:04d}", f"T{tool:02d}"]
    return " ".join(words) + (";" if semicolon else "")


# ----------------------------------------------------------------------------- tests


@dataclass
class Variant:
    letter: str  # "" for a single-file test
    what: str  # one line for the checklist
    build: Callable[[Units, str], list[str]]  # (units, stem) -> lines
    units: tuple[Units, ...] = BOTH
    crlf: bool = True


@dataclass
class Test:
    tid: str
    title: str
    needs: str
    purpose: str
    variants: list[Variant]
    record: list[str]
    interpret: str
    extra_steps: list[str] = field(default_factory=list)


def std_header(stem, test_id, title, purpose, setup, look):
    return header(stem, title, [purpose, setup, look], test_id)


def build_ct00a(u, stem):
    p = Prog(u)
    d = P1[u.code]
    p.raw(*preamble(u, 10, 500, minimal=True))
    p.g0(0.0, d.clear)
    p.g1(0.0, 0.0, u.feed)
    p.g1(d.d_face, 0.0)
    p.g1(d.d_od1, -d.r)
    p.g0(d.d_ch, d.clear)
    return p.lines + ending(minimal=True)


def build_ct00b(u, stem):
    p = Prog(u)
    d = P1[u.code]
    p.raw(*preamble(u, 10, 500))
    p.g0(0.0, d.clear)
    p.g1(0.0, 0.0, u.feed)
    p.g1(d.d_face, 0.0)
    p.g1(d.d_od1, -d.r)
    p.g0(d.d_ch, d.clear)
    return p.lines + ending()


def build_ct01(u, stem):
    h = std_header(stem, "CT01", "EVENT MAPPING", "PURPOSE - WHICH EVENTS DO G00 G01 G02 G03 BECOME",
                   "SETUP - TOOL T10 TYPE 1, UNITS " + u.label, "RECORD - EVERY EVENT, HEADER SCREEN, LOOK, TOOL PATH")
    p = Prog(u).raw(*preamble(u, 10, 500))
    p1(p)
    numbered, count = [], 0
    for line in h + p.lines + ending():
        if line.startswith(("(", "%")):
            numbered.append(line)
        else:
            count += 1
            numbered.append(f"N{10 * count} {line}")
    return numbered


RULER50 = "R1-4567890R2-4567890R3-4567890R4-4567890R5-4567890"
RULER120 = "".join(f"R{i}-4567890" if i < 10 else f"S{i - 10}-4567890" for i in range(1, 13))


def build_ct02a(u, stem):
    h = header(stem, "COMMENTS IN THE UI", [
        "PURPOSE - WHERE DO COMMENTS SHOW AND HOW MANY CHARACTERS",
        "SETUP - TOOLS T10 AND T11 TYPE 1, ANY UNITS",
        "RECORD - COMMENT TEXT SHOWN ON EACH EVENT AND HEADER"], "CT02")
    d = P1[u.code]
    p = Prog(u).raw(*preamble(u, 10, 500))
    p.raw(f"({RULER50})")
    p.g0(d.d_ch, d.clear)
    p.raw("(C2 FIRST OF TWO LINES BEFORE E2)", "(C3 SECOND OF TWO LINES BEFORE E2)")
    p.g1(d.d_od2, 0.0, u.feed)
    p.g1(d.d_od2, -d.r * 2, tail=" (C4 TRAILING ON E3 LINE)")
    p.g1(d.d_ch, d.z_ch)
    p.raw("(C5 BEFORE M00)", "M00 (C6 ON THE M00 LINE)", "(C7 BEFORE TOOL CHANGE)", "T11 M06",
          "G97 S500 M03", "(C8 AFTER TOOL CHANGE BEFORE E6)")
    p.g0(d.d_ch, d.clear)
    p.g1(d.d_od1, 0.0, u.feed)
    p.g0(d.d_ch, d.clear, " (C9 TRAILING ON LAST MOVE)")
    p.raw("(C10 AFTER LAST MOVE BEFORE M09)")
    return h + p.lines + ending()


def build_ct02b(u, stem):
    h = header(stem, "COMMENT CHARACTER SET", [
        "PURPOSE - WHICH CHARACTERS SURVIVE IN COMMENTS",
        "SETUP - TOOL T10 TYPE 1, ANY UNITS",
        "RECORD - EXACT TEXT SHOWN FOR EACH COMMENT"], "CT02")
    d = P1[u.code]
    p = Prog(u).raw(*preamble(u, 10, 500))
    p.raw("(lower case abc xyz)")
    p.g0(d.d_ch, d.clear)
    p.raw("(PUNCT1 : / # * + ! ? @ &)")
    p.g1(d.d_od2, 0.0, u.feed)
    p.raw("(PUNCT2 \" ' < > [ ] { } ~ ^ $)")
    p.g1(d.d_od2, -d.r * 2)
    p.raw("(DIGITS 0123456789 AND DOT . COMMA , EQUALS = UNDERSCORE _ DASH -)")
    p.g0(d.d_ch, d.clear)
    return h + p.lines + ending()


def build_ct02c(u, stem):
    h = header(stem, "SEMICOLON COMMENT", [
        "PURPOSE - IS A SEMICOLON COMMENT ACCEPTED OR SHOWN",
        "SETUP - TOOL T10 TYPE 1, ANY UNITS",
        "RECORD - OPENS OR NOT, ANY TEXT SHOWN"], "CT02")
    d = P1[u.code]
    p = Prog(u).raw(*preamble(u, 10, 500))
    p.raw("; SEMI1 SEMICOLON COMMENT ON ITS OWN LINE")
    p.g0(d.d_ch, d.clear)
    p.g1(d.d_od2, 0.0, u.feed, tail=" ; SEMI2 AFTER A MOVE")
    p.g0(d.d_ch, d.clear)
    return h + p.lines + ending()


def build_ct02d(u, stem):
    h = header(stem, "LONG AND NESTED COMMENTS", [
        "PURPOSE - LONG COMMENT LIMIT AND NESTED PARENTHESES",
        "SETUP - TOOL T10 TYPE 1, ANY UNITS",
        "RECORD - OPENS OR NOT, LAST CHARACTERS SHOWN"], "CT02")
    d = P1[u.code]
    p = Prog(u).raw(*preamble(u, 10, 500))
    p.raw(f"({RULER120})")
    p.g0(d.d_ch, d.clear)
    p.raw("(NEST1 OUTER (INNER) OUTER AGAIN)")
    p.g1(d.d_od2, 0.0, u.feed)
    p.raw("()")
    p.g0(d.d_ch, d.clear)
    return h + p.lines + ending()


def build_ct03(convex, concave, label):
    def build(u, stem):
        h = std_header(stem, "CT03", f"ARC DIRECTION {label}",
                       f"PURPOSE - CONVEX ARC {convex}, CONCAVE ARC {concave}",
                       "SETUP - TOOL T10 TYPE 1, UNITS " + u.label,
                       "RECORD - ARC EVENT DIRECTION AND RADIUS, LOOK PHOTO")
        p = Prog(u).raw(*preamble(u, 10, 500))
        p1(p, convex=convex, concave=concave)
        return h + p.lines + ending()
    return build


CT04_K_OFFSETS = {"IN": [0.0001, 0.001, 0.01], "MM": [0.003, 0.025, 0.254]}


def build_ct04(i_scale: float, k_index: int | None, label: str):
    def build(u, stem):
        d = P1[u.code]
        k_off = 0.0 if k_index is None else CT04_K_OFFSETS[u.code][k_index]
        h = std_header(stem, "CT04", f"ARC I AND CENTRE {label}",
                       "PURPOSE - I SCALING AND ARC CENTRE TOLERANCE",
                       "SETUP - TOOL T10 TYPE 1, UNITS " + u.label,
                       "RECORD - OPENS OR ERROR TEXT, ARC RADIUS FIELD, LOOK")
        p = Prog(u).raw(*preamble(u, 10, 500))
        p.g0(d.d_ch, d.clear)
        p.g0(d.d_od1, d.clear)
        p.g1(d.d_od1, d.z_od1_end, u.feed)
        p.arc("G02", d.d_od2, d.z_od1_end - d.r, d.d_od2, d.z_od1_end, i_scale=i_scale, k_offset=k_off)
        p.g1(d.d_od2, d.z_od2_end)
        p.g1(d.d_ch, d.z_ch)
        p.g0(d.d_ch, d.clear)
        return h + p.lines + ending()
    return build


def build_ct05(comp: str, tool: int, label: str):
    def build(u, stem):
        h = std_header(stem, "CT05", f"COMPENSATION {label}",
                       f"PURPOSE - TOOL OFFSET FIELD FOR {label}",
                       f"SETUP - TOOL T{tool} TYPE 1, UNITS " + u.label,
                       "RECORD - TOOL OFFSET OF EACH EVENT, TOOL PATH ZOOMED")
        p = Prog(u).raw(*preamble(u, tool, 500))
        p1(p, comp=comp)
        return h + p.lines + ending()
    return build


def build_thread(label: str, purpose: str, tool: int, **kw):
    def build(u, stem):
        t = THREAD[u.code]
        h = std_header(stem, kw.get("_tid", "CT06"), label, purpose,
                       f"SETUP - TOOL T{tool} THREAD TYPE, UNITS " + u.label,
                       "RECORD - EVERY THREAD EVENT FIELD, TOOL PATH")
        args = {k: v for k, v in kw.items() if not k.startswith("_")}
        for key in ("xm", "xe"):
            if callable(args.get(key)):
                args[key] = args[key](t)
        lines = h + preamble(u, tool, t["rpm"]) + [g137(u, tool=tool, **args)]
        return lines + ending()
    return build


def build_ct08(u, stem):
    t = THREAD[u.code]
    h = std_header(stem, "CT08", "G92 THREAD", "PURPOSE - WHAT EVENT G92 PASSES BECOME",
                   "SETUP - TOOL T12 TYPE 7, UNITS " + u.label,
                   "RECORD - THREAD EVENT FIELDS, PASS COUNT, TOOL PATH")
    passes = ([0.98, 0.96, 0.94, 0.92, 0.90, 0.88, 0.86, t["minor_ext"]] if u is IN
              else [23.5, 23.0, 22.5, 22.0, 21.5, 21.0, 20.6, t["minor_ext"]])
    start_x = t["major"] + (0.1 if u is IN else 2.0)
    p = Prog(u).raw(*preamble(u, 12, t["rpm"]))
    p.g0(start_x, t["zb"])
    p.raw(f"G92 X{n(passes[0], u)} Z{n(t['ze'], u)} R{n(0, u)} F{t['pitch']:.{u.dec}f}")
    p.raw(*[f"X{n(x, u)}" for x in passes[1:]])
    p.g0(start_x, t["zb"])
    return h + p.lines + ending()


DRILL = {"IN": dict(z=-1.0, q=0.25, r=0.1, bore=0.75, rv=0.004),
         "MM": dict(z=-25.0, q=6.0, r=2.5, bore=19.0, rv=0.10)}


def build_ct09(kind: str):
    def build(u, stem):
        dd = DRILL[u.code]
        tool = 15 if kind == "G85" else 14
        h = std_header(stem, "CT09", f"{kind} CYCLE", f"PURPOSE - WHAT EVENT {kind} BECOMES",
                       f"SETUP - TOOL T{tool} {'BORE TYPE 3' if tool == 15 else 'DRILL TYPE 5'}, UNITS {u.label}",
                       "RECORD - EVENT TYPE AND EVERY FIELD, TOOL PATH")
        p = Prog(u).raw(*preamble(u, tool, 600))
        if kind == "G83":
            p.g0(0.0, dd["r"])
            p.raw(f"G83 Z{n(dd['z'], u)} Q{n(dd['q'], u)} R{n(dd['r'], u)} F{feed(u.feed_slow)}", "G80")
        elif kind == "G83X":
            p.g0(0.0, dd["r"])
            p.raw(f"G83 X{n(0, u)} Z{n(dd['z'], u)} R{n(dd['r'], u)} Q{n(dd['q'], u)} F{feed(u.feed_slow)}",
                  "G80")
        elif kind == "G130":
            p.raw(f"G130 ZB{legacy(dd['r'], u)} ZE{legacy(dd['z'], u, 'I')} F{feed(u.feed)} NP04 T14;")
        elif kind == "G130AF":
            p.raw(f"G130 ZB{legacy(dd['r'], u)} ZE{legacy(dd['z'], u, 'I')} NP04 T14 S0600 "
                  f"RV{dd['rv']:.{u.dec}f};")
        elif kind == "G85":
            p.g0(dd["bore"], dd["r"])
            p.raw(f"G85 X{n(dd['bore'], u)} Z{n(dd['z'], u)} R{n(dd['r'], u)} F{feed(u.feed_slow)}", "G80")
        p.g0(0.0 if kind != "G85" else dd["bore"], dd["r"] * 5)
        return h + p.lines + ending()
    return build


def build_ct10(kind: str):
    def build(u, stem):
        d = P1[u.code]
        titles = {"A": "S AND F ON THEIR OWN LINES", "B": "TWO TOOLS AND M00", "C": "LF LINE ENDINGS",
                  "D": "NO PERCENT AT END", "E": "MODAL WORDS", "F": "G96 CSS AND G99 IPR"}
        h = std_header(stem, "CT10", titles[kind], "PURPOSE - " + titles[kind] + " ACCEPTED",
                       "SETUP - TOOLS T10 AND T11 TYPE 1, UNITS " + u.label,
                       "RECORD - OPENS OR ERROR TEXT, SPEED FEED TOOL FIELDS")
        p = Prog(u)
        if kind == "A":
            p.raw("G98 G40", u.gword, "T10 M06", "S500", f"F{feed(u.feed)}")
            p.g0(d.d_ch, d.clear)
            p.raw(f"G01 X{n(d.d_od2, u)} Z{n(0, u)}")
            p.g1(d.d_od2, -d.r * 2)
            p.g0(d.d_ch, d.clear)
        elif kind == "B":
            p.raw(*preamble(u, 10, 500))
            p.g0(d.d_ch, d.clear)
            p.g1(d.d_od2, 0.0, u.feed)
            p.g0(d.d_ch, d.clear)
            p.raw("M00 (CHANGE TO T11)", "T11M06", "G97 S700 M03")
            p.g0(d.d_ch, d.clear)
            p.g1(d.d_od1, 0.0, u.feed)
            p.g0(d.d_ch, d.clear)
        elif kind in ("C", "D"):
            p.raw(*preamble(u, 10, 500))
            p.g0(d.d_ch, d.clear)
            p.g1(d.d_od2, 0.0, u.feed)
            p.g1(d.d_od2, -d.r * 2)
            p.g0(d.d_ch, d.clear)
        elif kind == "E":
            p.raw(*preamble(u, 10, 500))
            p.g0(d.d_ch, d.clear)
            p.raw(f"G01 X{n(d.d_od2, u)} Z{n(0, u)} F{feed(u.feed)}", f"X{n(d.d_od1, u)}",
                  f"Z{n(-d.r * 2, u)}", f"X{n(d.d_od2, u)} Z{n(-d.r * 3, u)}")
            p.raw(f"G00 X{n(d.d_ch, u)}", f"Z{n(d.clear, u)}")
        elif kind == "F":
            css, ipr = (300, 0.005) if u is IN else (90, 0.12)
            p.raw("G98 G40", u.gword, "T10 M06", f"G96 S{css} M03", "G99")
            p.g0(d.d_ch, d.clear)
            p.g1(d.d_od2, 0.0, ipr)
            p.g1(d.d_od2, -d.r * 2)
            p.raw("G97 S500", "G98")
            p.g1(d.d_ch, d.z_ch, u.feed)
            p.g0(d.d_ch, d.clear)
        lines = h + p.lines + ending()
        return lines[:-1] if kind == "D" else lines
    return build


def build_ct11(kind: str):
    def build(u, stem):
        d = P1[u.code]
        h = std_header(stem, "CT11", "PRECISION " + ("EXTRA DECIMAL" if kind == "A" else "NO DECIMAL POINT"),
                       "PURPOSE - HOW EXTRA OR MISSING DECIMALS ARE READ",
                       "SETUP - TOOL T10 TYPE 1, UNITS " + u.label,
                       "RECORD - X AND Z VALUES SHOWN IN EVENTS 2 AND 3")
        p = Prog(u).raw(*preamble(u, 10, 500))
        p.g0(d.d_ch, d.clear)
        if kind == "A":
            extra = u.dec + 1
            p.raw(f"G01 X{d.d_od2 + 5 * 10 ** -extra:.{extra}f} Z{0:.{extra}f} F{feed(u.feed)}",
                  f"G01 X{d.d_od2 + 5 * 10 ** -extra:.{extra}f} Z{-d.r * 2 - 4 * 10 ** -extra:.{extra}f}")
        else:
            whole = 2 if u is IN else 36
            p.raw(f"G01 X{whole} Z0 F{feed(u.feed)}", f"G01 X{whole} Z-{1 if u is IN else 25}")
        p.g0(d.d_ch, d.clear)
        return h + p.lines + ending()
    return build


def build_ct12c(u, stem):
    h = std_header(stem, "CT12", "NO UNITS WORD", "PURPOSE - UNITS USED WHEN G20 G21 ARE ABSENT",
                   "SETUP - TOOL T10 TYPE 1, OPEN ONCE IN EACH UNITS MODE",
                   "RECORD - X AND Z OF EVENTS 1 TO 3 IN EACH MODE")
    d = P1["IN"]
    p = Prog(IN).raw("G98 G40", "T10 M06", "G97 S500 M03")
    p.g0(d.d_ch, d.clear)
    p.g1(d.d_od2, 0.0, IN.feed)
    p.g1(d.d_od2, -d.r * 2)
    p.g0(d.d_ch, d.clear)
    return h + p.lines + ending()


def build_ct06h(u, stem):
    """G137 with ZB and ZE swapped: cutting toward +Z, away from the chuck."""
    t = THREAD[u.code]
    h = std_header(stem, "CT06", "G137 TOWARD PLUS Z", "PURPOSE - CUTTING AWAY FROM THE CHUCK",
                   "SETUP - TOOL T12 THREAD TYPE, UNITS " + u.label,
                   "RECORD - EVERY THREAD EVENT FIELD, TOOL PATH")
    return h + preamble(u, 12, t["rpm"]) + [g137(u, tool=12, zb=t["ze"], ze=t["zb"])] + ending()


TESTS: list[Test] = [
    Test("CT00", "Baseline: does the minimum open?", "nothing",
         "Find out whether the converter accepts a bare program (A), and the Autodesk-style preamble "
         "used by every later file (B). Neither file has comments.",
         [Variant("A", "units, tool, S, four moves, M30, % - nothing else", build_ct00a),
          Variant("B", "Autodesk-style: G98 G40, units, T M06, G97 S M03, moves, M09 M30 %", build_ct00b)],
         ["Opens? (A) ____ (B) ____  Error text: ______________________",
          "Number of events and their types: (A) ____________ (B) ____________"],
         "If B fails and A opens, stop: every later file uses the B preamble. Photograph the error and "
         "message me; the files can be regenerated without the failing word."),
    Test("CT01", "Event mapping, N numbers, header comments", "nothing (Event Comments need AF)",
         "Which event does each G00/G01/G02/G03 become; are consecutive moves connective; are N numbers "
         "and header comments accepted; can event numbers be predicted from the file?",
         [Variant("", "profile P1 with N numbers and header comments", build_ct01)],
         ["Program header screen: program name ______  event comments YES/NO",
          "Event list matches the predicted list below? Y/N. Differences: ______________________",
          "TURN/ARC events show tool offset value: ____  CHAMFER/CONRAD: ____",
          "Where did the header comments go (header, event 1 comment, nowhere)? ______________"],
         "Predicted events (if one block = one event; the opening G98 ... G97 lines make no event):\n\n"
         + "\n".join(f"    {line}" for line in p1_expected(IN)) +
         "\n\n(metric: same events, numbers from the MM listing). After this test, do the Advanced "
         "Features functional check, step S5 of section S.",
         ["After saving CT01IN as .PT4, do step S5 of section S (functional option check) while this "
          "program is still loaded."]),
    Test("CT02", "Comments: where they show and how many characters", "Advanced Features for Event Comments; "
         "run without AF anyway and record where comments appear",
         "Make comments useful at the control: which comments become event comments, which event they "
         "attach to, how many characters are visible on each screen, and which characters survive.",
         [Variant("A", "placement: before, two-before, trailing, around M00 and tool change, 50-char ruler",
                  build_ct02a, units=(IN,)),
          Variant("B", "character set: lower case and punctuation", build_ct02b, units=(IN,)),
          Variant("C", "semicolon comments", build_ct02c, units=(IN,)),
          Variant("D", "120-character ruler, nested and empty parentheses", build_ct02d, units=(IN,))],
         ["Header screen: event comments YES/NO, program name ______",
          "For each event: comment text shown (copy exactly) ____________________________",
          "Ruler: last visible ruler characters on (a) event screen ____ (b) spreadsheet ____ "
          "(c) LIST STEP ____ (d) run screen, optional ____",
          "B: which punctuation survived ______  lower case kept? Y/N",
          "C opens? Y/N  D opens? Y/N  D ruler last visible ____"],
         "Comments are unit-independent, so these files exist in inch only. Reading the ruler: R1-, R2- ... "
         "R9- mark characters 1, 11, 21 ... 81; S0- marks 91, S1- 101, S2- 111. If the last visible "
         "characters are 'R3-45', 25 characters are visible (R3 starts at 21; 21+4). Event comments are "
         "documented as up to 20 characters (manual 7.3.2).",
         ["Optional run, not required: to see comments on the RUN screen data input line, do the AIR RUN "
          "procedure in section R with CT02AIN. Skip it if you prefer; everything else is view-only."]),
    Test("CT03", "Arc direction", "nothing",
         "Find how G02/G03 map to the ARC event DIRECTION field (1 = CW, 2 = CCW, 'looking down from the "
         "top') and which code draws the intended arc.",
         [Variant("A", "ISO expectation: convex corner G03, concave fillet G02", build_ct03("G03", "G02", "ISO")),
          Variant("B", "swapped: convex G02, concave G03", build_ct03("G02", "G03", "SWAPPED"))],
         ["(A) ARC event 4 DIRECTION ____ RADIUS ____   ARC event 6 DIRECTION ____ RADIUS ____",
          "(B) ARC event 4 DIRECTION ____ RADIUS ____   ARC event 6 DIRECTION ____ RADIUS ____",
          "Which file's LOOK shows a small quarter-round at the face corner and a small fillet at the "
          "shoulder? A / B / neither"],
         "The correct file draws two small 90-degree arcs. The wrong one draws 270-degree arcs bulging "
         "far outside the part, or is rejected. Same endpoints and centres in both files; only the code "
         "differs. Run CT04 next: if I is read as a diameter, the concave arc in both files is off-centre, "
         "so judge direction by the convex arc (event 4), whose I is 0."),
    Test("CT04", "Arc I scaling and centre tolerance", "nothing",
         "Find whether I is a radius or a diameter increment, and how far a centre may be off before "
         "the control rejects or changes the arc.",
         [Variant("A", "I as radius increment (consistent if I is radius)", build_ct04(1.0, None, "I RADIUS")),
          Variant("B", "I as diameter increment (consistent if I is diameter)", build_ct04(2.0, None, "I DIAMETER")),
          Variant("C", "I radius, centre off 0.0001 in / 0.003 mm", build_ct04(1.0, 0, "OFF SMALL")),
          Variant("D", "I radius, centre off 0.001 in / 0.025 mm", build_ct04(1.0, 1, "OFF MEDIUM")),
          Variant("E", "I radius, centre off 0.01 in / 0.254 mm", build_ct04(1.0, 2, "OFF LARGE"))],
         ["A opens? __ RADIUS shown ____  B opens? __ RADIUS shown ____",
          "C/D/E: opens? __/__/__  RADIUS shown ____/____/____  end point changed? ____"],
         "True arc: radius 0.2500 in / 6.000 mm. The file whose ARC event shows that radius without error "
         "tells you the I scaling. C to E show the centre tolerance: note the first one that errors or "
         "shows a radius or end point different from the file."),
    Test("CT05", "Compensation G40 / G41 / G42", "nothing",
         "Find how G40/G41/G42 map to the TURN/ARC TOOL OFFSET field (0 centre, 1 right, 2 left), and "
         "whether the tool nose radius is applied under G40.",
         [Variant("A", "G40 throughout, T10 (R 0.0313 in)", build_ct05("", 10, "G40")),
          Variant("B", "G41 on the approach, T10", build_ct05(" G41", 10, "G41")),
          Variant("C", "G42 on the approach, T10", build_ct05(" G42", 10, "G42")),
          Variant("D", "G40 throughout, T11 (R 0)", build_ct05("", 11, "G40 R0"))],
         ["TOOL OFFSET field of TURN/ARC events: A ____ B ____ C ____ D ____",
          "TOOL PATH, zoom on the convex corner and the chamfer: is the drawn path offset from the blue "
          "programmed geometry? A ____ B ____ C ____ D ____ (photo each)"],
         "Expected for OD turning toward the chuck: G42 is the ISO choice. The ProtoTRAK 'looking along "
         "the direction of tool motion' rule (manual 5.5) may call that tool LEFT (2). D vs A shows the "
         "effect of R under G40: if their tool paths differ, the control applies R even under G40."),
    Test("CT06", "G137 standard thread", "nothing (G137 may need Advanced Features; record if refused)",
         "Settle the G137 word formats (SI encoding, SP spacing, XE absolute or incremental) and see "
         "starts, taper and direction; find the minor diameter the control assumes.",
         [Variant("A", "manual-literal: SP 01 with a space, A29.5, ending ;",
                  build_thread("G137 MANUAL LITERAL", "PURPOSE - G137 AS PRINTED IN THE MANUAL", 12,
                               sp="SP 01", a="A29.5", semicolon=True)),
          Variant("B", "Autodesk style: SP01, A29.500, no ;",
                  build_thread("G137 AUTODESK STYLE", "PURPOSE - G137 WORDS AS AUTODESK WRITES G138", 12)),
          Variant("C", "SI0 with ID tool T13", build_thread("G137 SI0", "PURPOSE - IS SI0 INSIDE", 13, si=0)),
          Variant("D", "SI2", build_thread("G137 SI2", "PURPOSE - WHAT SI2 MEANS", 12, si=2)),
          Variant("E", "XE incremental (XE+0I)",
                  build_thread("G137 XE INCREMENTAL", "PURPOSE - XE WITH I SUFFIX", 12, xe_suffix="I")),
          Variant("F", "two starts ST02", build_thread("G137 TWO STARTS", "PURPOSE - ST02 ACCEPTED", 12, st=2)),
          Variant("G", "taper: XE larger than XB",
                  build_thread("G137 TAPER", "PURPOSE - TAPERED THREAD", 12, xe=lambda t: t["taper_end"])),
          Variant("H", "toward +Z: ZB and ZE swapped", build_ct06h)],
         ["For each file: opens? __  event type (standard/custom thread) ____",
          "Fields shown: X BEGIN __ Z BEGIN __ X END __ Z END __ PITCH __ PASSES __ SPRING __ ANGLE __ "
          "SIDE __ STARTS __ RPM __ TOOL __",
          "Any minor diameter or depth shown anywhere (event, TOOL PATH STEP coordinates)? ____"],
         "Side: the event prompt says 1 = ID, 2 = OD; the G-code table says SI0 = inside, SI1 = outside. "
         "Compare the SIDE field shown for B (SI1), C (SI0) and D (SI2). Thread data: inch 1.000-8 UNC "
         "(external minor 0.8466, internal minor 0.8647), metric M24x3 (20.319 / 20.752)."),
    Test("CT07", "G138 custom thread", "Advanced Features (custom thread)",
         "Confirm the G138 layout the Autodesk post uses, outside and inside.",
         [Variant("A", "outside: XM = external minor, SI1, T12",
                  build_thread("G138 OUTSIDE", "PURPOSE - G138 AS AUTODESK WRITES IT", 12, code="G138",
                               xm=lambda t: t["minor_ext"], _tid="CT07")),
          Variant("B", "inside: XM = internal minor, SI0, T13",
                  build_thread("G138 INSIDE", "PURPOSE - G138 INSIDE THREAD", 13, code="G138", si=0,
                               xm=lambda t: t["minor_int"], _tid="CT07"))],
         ["For each: opens? __ event type ____ X MAJOR BEGIN __ X MINOR BEGIN __ X MAJOR END __ "
          "Z BEGIN __ Z END __ PITCH __ PASSES __ SPRING __ ANGLE __ SIDE __ STARTS __"],
         "If G138 is refused, record the exact message; it may mean the Advanced Features Option is off."),
    Test("CT08", "G92 simple thread", "nothing",
         "See what G92 with one X per pass becomes: one THREAD event, its pass count, and the defaults the "
         "manual promises (29.5 degrees, 1 spring pass, 1 start).",
         [Variant("", "eight passes, last X = minor diameter", build_ct08)],
         ["Event type ____ PASSES __ SPRING __ ANGLE __ STARTS __ X END / minor ____ PITCH ____"],
         "The manual says the number of passes equals the number of X values and the last X is the minor."),
    Test("CT09", "Drill and bore cycles", "D needs Advanced Features",
         "Which cycles become DRILL and BORE events, and with which peck settings.",
         [Variant("A", "G83 as in the manual (no X)", build_ct09("G83")),
          Variant("B", "G83 with X0 as Autodesk writes it", build_ct09("G83X")),
          Variant("C", "G130 legacy, without Advanced Features form", build_ct09("G130")),
          Variant("D", "G130 legacy, Advanced Features form (S, RV)", build_ct09("G130AF")),
          Variant("E", "G85 boring", build_ct09("G85"))],
         ["For each: opens? __ event type ____ Z RAPID __ Z END/FINAL __ # PECKS __ peck mode "
          "(variable/fixed/chip break) __ FEED __ RPM __"],
         "G130 ZE uses the I (incremental) suffix exactly as the manual example, so Z end = Z begin "
         "minus 1.0 in / 25 mm. Check which Z END the event shows."),
    Test("CT10", "Housekeeping", "F needs Advanced Features",
         "Small format questions that decide the emitter's details.",
         [Variant("A", "S and F on their own lines, G01 without F", build_ct10("A")),
          Variant("B", "two tools, M00 with comment, T11M06 without a space", build_ct10("B")),
          Variant("C", "LF-only line endings", build_ct10("C"), crlf=False),
          Variant("D", "no % at the end", build_ct10("D")),
          Variant("E", "modal: G01 once, then bare X / Z words", build_ct10("E")),
          Variant("F", "G96 surface speed and G99 feed per rev", build_ct10("F"))],
         ["A opens? __ speed __ feed __ in events", "B opens? __ second tool events show T11? __ M00 became? ____",
          "C opens? __   D opens? __ (error text) ____", "E opens? __ events match the listing? __",
          "F opens? __ events show surface speed (SFM/SMM) and feed per rev? __"],
         ""),
    Test("CT11", "Precision", "nothing",
         "How the converter treats one decimal too many, and values without a decimal point (the manual "
         "says the decimal point is mandatory).",
         [Variant("A", "one extra decimal (5 in / 4 mm)", build_ct11("A")),
          Variant("B", "no decimal point (X2 Z0 / X36 Z0)", build_ct11("B"))],
         ["A opens? __ X, Z shown in events 2 and 3: ________ (rounded, truncated?)",
          "B opens? __ X, Z shown: ________ (read as 2.0, or as 0.0002?)"],
         "A writes X1.50005 / Z-0.50004 (inch). Rounded gives 1.5001 / -0.5000; truncated gives "
         "1.5000 / -0.5000."),
    Test("CT12", "Units interplay", "nothing",
         "What happens when a file's G20/G21 disagrees with the control's units mode, and when the file "
         "has no units word.",
         [Variant("C", "no G20/G21, inch numbers", build_ct12c, units=(IN,))],
         ["CT01IN opened in MM mode: E3 X shown ____ (12.700 = converted, 0.500 = misread)",
          "CT01MM opened in INCH mode: E3 X shown ____ (0.4724 = converted, 12.000 = misread)",
          "CT12CIN in INCH mode: E2 X ____   in MM mode: E2 X ____"],
         "No new files for the first two checks; reuse CT01IN and CT01MM.",
         ["Set MM mode (S0). Open CT01IN.CAM. Record. Save as CT12AIN.PT4.",
          "Set INCH mode. Open CT01MM.CAM. Record. Save as CT12BMM.PT4.",
          "Open CT12CIN.CAM in INCH mode, record, save as CT12CIN.PT4; switch to MM mode, open it again, "
          "record, save as CT12CMM.PT4."]),
]


# ----------------------------------------------------------------------------- outputs


def stem_of(t: Test, v: Variant, u: Units) -> str:
    return f"{t.tid}{v.letter}{u.code}"


def write_programs() -> list[tuple[Test, Variant, Units, str, list[str]]]:
    CAM_DIR.mkdir(exist_ok=True)
    for old in CAM_DIR.glob("*.CAM"):
        old.unlink()
    made = []
    for t in TESTS:
        for v in t.variants:
            for u in v.units:
                stem = stem_of(t, v, u)
                assert len(stem) <= 8 and stem.isalnum(), stem
                lines = v.build(u, stem)
                eol = "\r\n" if v.crlf else "\n"
                (CAM_DIR / f"{stem}.CAM").write_bytes((eol.join(lines) + eol).encode("ascii"))
                made.append((t, v, u, stem, lines))
    return made


def write_listings(made) -> None:
    out = ["# Program listings", "",
           "Generated by `generate.py`; do not edit. One section per file on the USB stick. Lines are "
           "shown exactly as written (CR LF endings are not shown).", ""]
    for t, v, u, stem, lines in made:
        out += [f"## {stem}.CAM", "", f"{t.tid} {t.title}. {v.what}. Units: {u.label}.", "", "```", *lines, "```", ""]
    (HERE / "LISTINGS.md").write_text("\n".join(out))


STATIC_TOP = f"""# Machine test checklist (print this)

Generated by `generate.py`; do not edit by hand. Program text is in `LISTINGS.md`.

**Everything is view-only.** No test needs the spindle, the door closed, a part in the chuck, or
any CNC or TRAKing motion. The only motion anywhere in this sheet is the optional air run in
section R; it is marked OPTIONAL RUN and is never required.

## 0. Before leaving home

- [ ] Copy the folder `machine-tests/cam/` to the root of the USB stick and rename it
      `{USB_FOLDER}`. Create an empty folder `{USB_FOLDER}\\OUT` on the stick for saved files.
- [ ] Print this checklist and `LISTINGS.md`.
- [ ] Phone charged. Photo habit: **before each file, photograph the Program In/Out screen with
      the file name highlighted.** That photo separates the tests in the camera roll.

## S. Survey the control (about 15 minutes)

S0. Units mode: MODE, DRO. Press the IN/MM hard key until the status line shows the units you
    want. Note: this is how every units switch in this sheet is done. Units now: ______

S1. Software version: photograph the boot screen or the SYS screen (press SYS). Version ______

S2. Installed options (Service Code 318): MODE, SERV CODES soft key. If there is a soft key
    for entering a code number, key 318 and SET. Otherwise look through the lettered
    categories for "Software Options". Black text = installed, grey = not installed.
    Photograph. Advanced Features ____ DXF ____ others ______________

S3. Options switched on (Service Code 334): press SYS, then OPTIONS ON/OFF (or Service Code
    334). Photograph. Every installed option must be ON for these tests. If any is OFF, turn
    it on and note it: ______

S4. File formats: MODE, PROG IN/OUT, OPEN. TAB to the Open As box and photograph its full list.
    RETURN, SAVE, TAB to Save As and photograph its list. Grey entries are converters not
    activated.

S5. Functional option check (definitive; do it after CT01IN is open, see CT01):
    - MODE, PROGRAM, page to event 2. If the speed prompt reads RPM/SURFACE SPEED and the feed
      prompt reads FEED PER MIN/FEED PER REV, Advanced Features is active. If they read RPM and
      FEED PER MIN only, it is not. ______
    - On the program header screen (GO TO BEGIN), an EVENT COMMENTS prompt exists only with
      Advanced Features. ______
    - MODE, SET UP: a VERIFY PART soft key that is not greyed out means Advanced Features. ______
    - PROG IN/OUT, OPEN, Open As list: ACAD DXF in black means the DXF converter is active. ______

S6. Blending / Conrad: we found no blending setting in the manuals. Conrad (the tangent
    radius between two connective TURN or ARC events) is what you remembered. While in the
    SYS, SERV CODES and SET UP screens above, photograph anything that mentions blending,
    smoothing, look-ahead, tolerance or arc settings. Found: ______

S7. Photograph SET UP, TOOL TABLE (all pages that show tools) and SET UP, REF POSN before
    changing anything, so they can be restored.

## T. Tool setup for the tests (about 15 minutes)

The tests use tool numbers **T10 to T15** so your own tools stay untouched. If any of T10 to
T15 already holds a tool, photograph it now so it can be restored at the end.

The values below make all six test tools share identical offsets, which is all a view-only
test needs. **Do not move the carriage or cross slide while setting up T10 to T15.** Set the
tools in INCH mode (S0); the control converts them for metric.

For each tool in the table: MODE, SET UP, TOOL SET UP, key the tool number, SET, SET NEW,
key the type number, SET. Then answer the prompts:

- X (move to known X value): key 4, ABS SET. (For bore and ID thread tools the manual's sample
  touches the far side and enters a negative diameter. For view-only it doesn't matter; use
  4, ABS SET for every tool.)
- Z (move to known Z value): key 4, ABS SET.
- RADIUS: the value in the table, SET. (If the screen has no radius prompt, skip it.)
- X MODIFIER: 0, SET. Z MODIFIER: 0, SET.
- Drill only: the drill diameter when prompted.
- Any other prompt not listed: enter 0 and note the prompt name here: ______
- RETURN when done.

| Tool | Type | Name in the type list | Radius / size |
| ---- | ---- | --------------------- | ------------- |
| T10  | 1    | RIGHT HAND TURN/FACE  | R .0313       |
| T11  | 1    | RIGHT HAND TURN/FACE  | R 0           |
| T12  | 7    | THREAD OD             | R 0           |
| T13  | 8    | THREAD ID             | R 0           |
| T14  | 5    | DRILL                 | dia .5000     |
| T15  | 3    | BORE                  | R .0156       |

(Metric equivalents shown after conversion: R .0313 in = 0.795 mm, .0156 in = 0.396 mm,
.5000 in = 12.700 mm.)

- [ ] Photograph the TOOL TABLE showing T10 to T15.

SAVE TOOLS: not needed. Without it, T10 to T15 disappear at power-off. Saving them only adds
these six entries and does not change your other tools. One caution: if you changed your
*own* tools today and have not saved them, press SAVE TOOLS **before** starting this section.

REF POSN (home and limits): MODE, SET UP, REF POSN.
- X HOME: key 4, ABS SET. Z HOME: key 2, ABS SET. (If yours are already set to safe values,
  leave them.)
- Limits: use LIMIT ON/OFF so all limits are OFF (limits left on at 0 stop TOOL PATH and RUN).
- Restore your photographed values at the end (section Z).

No absolute zero needs setting for view-only tests.

## P. Standard procedure for every .CAM file

P1. MODE, PROG IN/OUT, OPEN. Go to the USB drive, folder {USB_FOLDER}. Highlight the file.
    **Photograph the screen** (separator photo).
P2. Press LOOK (preview). Photograph. Press LOOK or RETURN to go back.
P3. Open As must say CAM, or the entry that names CAM or Fanuc. Note its exact name once:
    ______. OPEN FILE. If asked to overwrite the program in memory, YES.
P4. If anything other than success appears, photograph it, write the text down, and go to the
    next file.
P5. MODE, PROGRAM, GO TO BEGIN. Photograph the header screen. PAGE FWD through every event and
    photograph each. With Advanced Features, the spreadsheet (MODE, EDIT, SPREADSHEET; choose
    the columns with HELP) shows many events per photo. Use it if it is quicker, but photograph
    at least one full event screen per event type.
P6. LOOK, FIT DRAW. Photograph. LIST STEP through all events. Photograph the list.
P7. MODE, SET UP, TOOL PATH (START if asked). Photograph. Use ADJUST VIEW, ZOOM where the test
    asks.
P8. MODE, PROG IN/OUT, SAVE. Go to {USB_FOLDER}\\OUT. Save As PT4, file name = the .CAM name
    without extension (for example CT03AIN). SAVE FILE.
P9. Tick the box and fill in the record lines.

Run order:
1. Section S (with the control in INCH), then section T.
2. Every test below in INCH mode (files ending IN).
3. S0 to MM, then every test again with the files ending MM.
4. CT12.
5. Section PT.
6. Section Z.

"""

STATIC_BOTTOM = f"""
## R. OPTIONAL RUN: air run of CT02AIN to see comments on the RUN screen

Not required. Do this only if you want to see how comments look while running.

1. Remove any part from the chuck. Close the door.
2. Load T10's physical tool or nothing at all. Motion is in air either way.
3. MODE, DRO, tool # 10. Jog the carriage so the tool tip is at least 3 in / 75 mm to the right
   of the chuck jaws. Press Z, then ABS SET. Z0 is now there; the program goes no further than
   Z-1.35 in / -32 mm. Jog X to about 2 in / 50 mm from the centreline and key X 4, ABS SET.
   This is approximate, which is fine for air.
4. Load CT02AIN.CAM. Set FEED override to 10 to 20 percent. Spindle may stay off.
5. MODE, RUN, START, GO. Photograph the data input line at each event. STOP at any time.

## PT. Capturing native .PT4 files (about 45 minutes)

Goal: learn the .PT4 format from programs whose every value is known. For each program:
MODE, EDIT, ERASE PROG, YES; then MODE, PROGRAM; enter the program name; set EVENT COMMENTS
to YES if offered. Program the events exactly as below (values are INCH; control in INCH mode).
Afterwards save as PT4 to {USB_FOLDER}\\OUT. Then also **Save As every other format in the
Save As list** with the same name, and photograph any error.

If a prompt appears that is not listed, enter 0 (or press SET) and note the prompt name. If
the control rejects a value, note it and use the closest accepted value.

**PT1: positions, turns with Conrad and chamfer, arc.** Program name PT1.
- E1 POSN: X 2.1111 ABS SET, Z 0.2222 ABS SET, RPM 511 INC SET, CONTINUE 1 SET, TOOL 10.
  Comment (if prompted) PT1E1.
- E2 TURN: X BEGIN 0.3333 ABS, Z BEGIN 0 ABS, X END 1.2345 ABS, Z END 0 ABS,
  CHAMFER/CONRAD .0625 **INC SET** (Conrad), TOOL OFFSET 1, RPM 522, FEED 5.5 INC SET, TOOL 10.
- E3 TURN: X BEGIN 1.2345 ABS, Z BEGIN 0 ABS, X END 1.2345 ABS, Z END -0.6789 ABS,
  CHAMFER/CONRAD .0400 **ABS SET** (chamfer), TOOL OFFSET 1, RPM 533, FEED 5.6, TOOL 10.
- E4 ARC: X BEGIN 1.2345 ABS, Z BEGIN -0.6789 ABS, X END 1.7345 ABS, Z END -0.9289 ABS,
  RADIUS .25, CHAMFER/CONRAD 0, DIRECTION 1, TOOL OFFSET 1, RPM 544, FEED 5.7, TOOL 10.
  Press LOOK. The arc should be a concave fillet (hollow, curving into the shoulder). If it
  bulges outward instead, change DIRECTION to 2. **Record which DIRECTION gave the concave
  fillet: ____** (this answers the arc-direction question independently of CT03).
- E5 POSN: X 2.2222 ABS, Z 0.3333 ABS, RPM 555, CONTINUE 1, TOOL 10.
- Save as PT1 (PT4 + every other Save As format). Then S0 to MM, open PT1.PT4 again, and save
  it as PT1MM (PT4 only), so we can see whether .PT4 stores units. Back to INCH.

**PT2: threads.** Program name PT2.
- E1 THREAD (standard): X BEGIN 1.0 ABS, Z BEGIN 0.25 ABS, X END 0 INC, Z END -1.0 ABS,
  PITCH .125, PASSES 8, SPRING PASSES 1, PLUNGE ANGLE 29.5, SIDE 2 (OD), STARTS 1, RPM 300,
  TOOL 12.
- E2 THREAD (standard, ID): same values but X BEGIN 1.0 ABS, SIDE 1 (ID), PASSES 7, RPM 301,
  TOOL 13.
- E3 THREAD custom (Advanced Features: press HELP before entering X to choose Custom):
  X MAJOR BEGIN 1.0 ABS, Z BEGIN 0.25 ABS, X MINOR BEGIN .8466 ABS, X MAJOR END 0 INC,
  Z END -1.0 ABS, PITCH .125, PASSES 9, SPRING 2, PLUNGE ANGLE 30, SIDE 2, STARTS 2, RPM 302,
  TOOL 12.
- Save as PT2 (PT4 + every other format).

**PT3: the manual's sample program.** Program name PT3. Enter manual section 13 steps 4 to 8
exactly as printed (Turn, Cycle with Cycle Turns and Cycle Positions, Drill, Bore, Thread),
using the RPM and IPM values (INC SET variants). Save as PT3 (PT4 + every other format).

**PT4: groove, tap, repeat.** Program name PT4. Set up one more tool first (section T
procedure): T16, type 10 OD GROOVE TOOL, width .125 if asked. If you have Advanced Features,
also T17, type 12 TAPPING TOOL.
- E1 GROOVE (OD/ID): X BEGIN 1.5 ABS, Z1 -1.1 ABS, Z2 -1.15 ABS, X END 1.25 ABS, Z3 -1.35 ABS,
  Z4 -1.4 ABS, CHAMFER/CONRAD TOP .01 ABS SET, CHAMFER/CONRAD BOTTOM .02 INC SET, RPM 400,
  FEED 2.0, FIN CUT .005, FIN RPM 410, FIN FEED 1.5, TOOL 16.
- E2 REPEAT: FIRST EVENT 1, LAST EVENT 1, X OFFSET 0 INC, Z OFFSET -0.5 INC, REPEATS 2,
  TOOL 16.
- E3 TAP (Advanced Features only): Z RAPID 0.2 ABS, Z END -0.75 ABS, PITCH .05, RPM 200,
  TOOL 17.
- Save as PT4 (PT4 + every other format).

## Z. Finish

- [ ] Restore REF POSN (home, limits) from the photo in S7.
- [ ] Decide on SAVE TOOLS (section T).
- [ ] Erase the test program from memory if you like (MODE, EDIT, ERASE PROG).
- [ ] Copy `{USB_FOLDER}\\OUT` and all photos into `machine-tests/results/` at home.
"""


def write_checklist(made) -> None:
    out = [STATIC_TOP]
    for t in TESTS:
        files = []
        for v in t.variants:
            names = ", ".join(f"{stem_of(t, v, u)}.CAM" for u in v.units)
            label = f"{v.letter}: " if v.letter else ""
            files.append(f"- {label}{v.what}. Files: {names}")
        out += [f"## {t.tid}. {t.title}", "", f"Needs: {t.needs}.", "", t.purpose, "", *files, ""]
        out += ["Steps: procedure P for each file, in the order listed." +
                (" Then:" if t.extra_steps else ""), ""]
        out += [f"- {s}" for s in t.extra_steps]
        out += ["", "Record:", ""] + [f"- [ ] {r}" for r in t.record] + [""]
        if t.interpret:
            out += ["How to read the result:", "", t.interpret, ""]
    out.append(STATIC_BOTTOM)
    (HERE / "CHECKLIST.md").write_text("\n".join(out))


def main() -> None:
    made = write_programs()
    write_listings(made)
    write_checklist(made)
    print(f"wrote {len(made)} programs to {CAM_DIR}")


if __name__ == "__main__":
    main()
