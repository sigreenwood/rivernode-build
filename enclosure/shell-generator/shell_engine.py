#!/usr/bin/env python3
"""RiverNode board shell: a printed base and lid held together by M3 bolts through the board's own mounting holes
(2026-11-29). Shared by the v3.5 and v5 shells; each board has its own small config script that calls build().

How it goes together (a "through-bolt sandwich"):
  - The board sits on bosses in the base. Under each mounting hole the base has a hex pocket that holds an M3 nut.
  - The lid is a flat plate. A pillar hangs from it down onto the board over each hole, so the board is clamped between
    the boss and the pillar. The lid's rim stops SEAM mm above the base's rim, so the bolt's force goes through the board.
  - One M3 bolt per hole, from the top: head in a counterbore in the lid, through the pillar, board and boss, into the nut.
    The script picks the bolt from common stock lengths so it reaches through the nut without poking out underneath.
  - Cable entries each have a zip-tie lug under them on the outside of the wall: the cable lies on the lug, the tie goes
    through the tunnel in the lug (along the wall) and round the cable.
  - LED windows: the lid prints face down; over each LED a pocket from inside leaves SKIN mm (two 0.2 mm layers) of plastic
    to glow through. Light filament (white, natural, light grey).
  - Branding is sunk into the lid face, with the board version, so a lid and base can be matched to their board.

Frame: X right, Y up with the board as KiCad shows it (its top edge towards +Y), z up from the underside of the base.
Board coordinates (x right, y DOWN, as KiCad) are converted with bx() / by().
Needs manifold3d, numpy and fontTools. Units mm.
"""
import os, sys, json, math, struct
import numpy as np
import manifold3d
from manifold3d import Manifold as M, CrossSection as CS

SEG = 48
NUT_AF, NUT_T = 5.5, 2.4                      # M3 hex nut: across flats, thickness (ISO 4032)
NUT_POCKET_AF = 5.8                            # the pocket, 0.3 over (a snug push fit; the nut must not turn)
BOLT_D, HEAD_D, HEAD_H = 3.4, 6.4, 3.0         # clearance hole, counterbore (socket cap head 5.5), head height
BOLT_LENGTHS = [8, 10, 12, 16, 18, 20, 25, 30, 35]   # common M3 stock lengths
TIP_MIN = 0.3                                  # bolt tip at least this far above the base's underside
NUT_ROOF = 1.6                                 # plastic between the nut pocket's roof and the board's underside

WALL, FLOOR, LID_T, R_OUT = 2.4, 2.4, 2.4, 3.0
STANDOFF, BT = 4.0, 1.6                        # floor top to board underside (through-hole pins stick out ~2 mm); board
SEAM = 0.3                                     # lid rim to base rim when the pillars sit on the board
GAP_PARTS = 1.0                                # tallest part to the lid's inner face
LIP_T, LIP_H, LIP_CLR = 1.2, 3.0, 0.3          # (inner lip: replaced by the skirt, kept for the reed holder's offset)
SKIRT_H, SKIRT_T, REB_CLR = 3.0, 1.1, 0.15     # lid skirt over a rebate in the base rim: flush outside, one fine seam line
CHAMFER = 0.8                                  # lid face edge
BOSS_D, BOSS_FOOT_D = 7.0, 9.6                 # boss top (on the board), its wider foot round the nut pocket
PILLAR_D, PILLAR_TOP_D = 7.0, 9.6              # lid pillar foot (on the board), its wider top round the counterbore
SKIN = 0.4                                     # plastic left over each LED
DEBOSS = 0.6                                   # depth of the branding and labels
LUG_OUT, LUG_W = 7.0, 10.0                     # zip-tie lug: out from the wall, along it
BRIDGE, TUN_H, LUG_FLOOR = 1.6, 1.6, 1.2       # lug: top bar, tunnel height, floor
TUN_N0, TUN_W = 1.2, 4.5                       # tunnel: from 1.2 mm off the wall, 4.5 mm wide (ties 2-3.6 mm wide lie flat)
FL_OUT, FL_W, FL_T = 16.0, 18.0, 4.5           # side mounting flange
FL_SLOT_W, FL_SLOT = 4.5, (7.0, 12.5)          # its screw slot (M3/M4), from/to this far out from the wall
TIE_GW, TIE_GD = 4.2, 1.4                      # zip-tie groove (instead of bolts): width, depth

FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


# ---- geometry helpers ------------------------------------------------------------------------------------------------------
def box(x0, y0, z0, x1, y1, z1):
    return M.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
def cyl_z(x, y, z0, h, d, seg=SEG): return M.cylinder(h, d / 2, d / 2, seg).translate([x, y, z0])
def hexprism(x, y, z0, h, af):
    return M.cylinder(h, af / math.sqrt(3), af / math.sqrt(3), 6).rotate([0, 0, 30]).translate([x, y, z0])
def rounded(x0, y0, x1, y1, z0, z1, r):
    return M.batch_hull([cyl_z(x, y, z0, z1 - z0, 2 * r) for x in (x0 + r, x1 - r) for y in (y0 + r, y1 - r)])
def union(parts):
    parts = [p for p in parts if p is not None and not p.is_empty()]
    return M.batch_boolean(parts, manifold3d.OpType.Add) if parts else M()
def hull(parts): return M.batch_hull(parts)
def vol(m): return m.volume()


# ---- text and logo -----------------------------------------------------------------------------------------------------------
_font = None
def text_cs(s, cap, font=FONT):
    """Outline of s as a CrossSection, cap height `cap` mm, left end of the baseline at the origin."""
    global _font
    from fontTools.ttLib import TTFont
    from fontTools.pens.basePen import BasePen
    if _font is None: _font = TTFont(font)
    f = _font
    gs, cmap, hmtx = f.getGlyphSet(), f.getBestCmap(), f["hmtx"]
    sc = cap / f["OS/2"].sCapHeight

    class Flat(BasePen):
        def __init__(self, g, dx):
            super().__init__(g); self.c, self.cur, self.dx = [], None, dx
        def _pt(self, p): return [(p[0] + self.dx) * sc, p[1] * sc]
        def _moveTo(self, p): self.cur = [self._pt(p)]; self.last = p
        def _lineTo(self, p): self.cur.append(self._pt(p)); self.last = p
        def _qCurveToOne(self, p1, p2):
            p0 = self.last
            for i in range(1, 7):
                t = i / 6
                self.cur.append(self._pt(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                                          (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])))
            self.last = p2
        def _curveToOne(self, p1, p2, p3):
            p0 = self.last
            for i in range(1, 9):
                t = i / 8; u = 1 - t
                self.cur.append(self._pt((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                                          u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1])))
            self.last = p3
        def _closePath(self):
            if self.cur and len(self.cur) > 2: self.c.append(self.cur)
            self.cur = None
        _endPath = _closePath

    contours, x = [], 0
    for ch in s:
        g = cmap.get(ord(ch))
        if g is None: continue
        pen = Flat(gs, x); gs[g].draw(pen); contours += pen.c
        x += hmtx[g][0]
    return CS(contours, manifold3d.FillRule.NonZero) if contours else CS()

def place_cs(cs, x, y, anchor="c", rot=0, mirror=False):
    """Move a CrossSection so its bounding box's anchor (c = centre, l = left-middle, r = right-middle) lands on (x, y)."""
    if rot: cs = cs.rotate(rot)
    if mirror: cs = cs.mirror([1, 0])
    b = cs.bounds()                    # (xmin, ymin, xmax, ymax)
    ax = {"c": (b[0] + b[2]) / 2, "l": b[0], "r": b[2]}[anchor]
    return cs.translate([x - ax, y - (b[1] + b[3]) / 2])

def logo_cs(path, width):
    """The RiverNode river mark from its pixel rectangles (logo_mark.json, made from the dashboard's mark)."""
    L = json.load(open(path)); s = width / L["w"]
    sq = [CS.square([w * s, h * s]).translate([x * s, (L["h"] - y - h) * s]) for x, y, w, h in L["rects"]]
    return CS.batch_boolean(sq, manifold3d.OpType.Add)

def cut_from_top(cs, ztop, depth):     # a deboss into an upward face at ztop
    return M.extrude(cs, depth + 1).translate([0, 0, ztop - depth])
def cut_from_bottom(cs, depth):        # a deboss into the underside (z = 0)
    return M.extrude(cs, depth + 1).translate([0, 0, -1])


# ---- the shell ------------------------------------------------------------------------------------------------------------------
def build(cfg):
    here = cfg["out_dir"]
    B = json.load(open(cfg["board_json"]))
    BW, BH = B["edge"][2] + B["edge"][0], B["edge"][3] + B["edge"][1]     # edges are drawn at -0.05 / +0.05
    BW, BH = round(BW, 2), round(BH, 2)
    CL = cfg.get("clearance", {"left": 1.0, "right": 1.0, "top": 1.0, "bottom": 1.0})
    IW, ID = CL["left"] + BW + CL["right"], CL["bottom"] + BH + CL["top"]
    OW, OD = IW + 2 * WALL, ID + 2 * WALL
    bx = lambda x: WALL + CL["left"] + x
    by = lambda y: WALL + CL["bottom"] + (BH - y)
    Z_B = FLOOR + STANDOFF; Z_T = Z_B + BT

    # parts as boxes with heights (board coords + height above the board's top face)
    parts = {}
    for ref, f in B["fp"].items():
        if f.get("back"): continue
        h = cfg["height"](ref, f)
        if h is None or h <= 0: continue
        parts[ref] = (list(cfg.get("body_box", {}).get(ref, f["box"])), h)
    for name, (bb, h) in cfg.get("extra_blocks", {}).items(): parts[name] = (list(bb), h)
    TALLEST_REF = max(parts, key=lambda r: parts[r][1]); TALLEST = parts[TALLEST_REF][1]
    Z_IN = Z_T + TALLEST + GAP_PARTS                 # lid's inner face = base rim height
    HB = Z_IN
    Z_LB = Z_IN + SEAM                               # lid plate underside (closed)
    H_TOT = Z_LB + LID_T

    def part_solid(ref, grow=0.0):
        (l, t, r, b), h = parts[ref]
        return box(bx(l) - grow, by(b) - grow, Z_T, bx(r) + grow, by(t) + grow, Z_T + h)
    def max_height_under(x0, y0, x1, y1, skip=()):  # board-coord rectangle -> tallest part under it
        hmax = 0.0
        for ref, ((l, t, r, b), h) in parts.items():
            if ref in skip: continue
            if l < x1 and r > x0 and t < y1 and b > y0: hmax = max(hmax, h)
        return hmax

    # ---- bolts -------------------------------------------------------------------------------------------------------------
    holes = [(ref, B["fp"][ref]["at"]) for ref in cfg["bolt_holes"]]
    best = None
    z_h_max = H_TOT - HEAD_H - 0.2                   # head sits below the lid face
    tip_max = Z_B - NUT_ROOF - NUT_T - 0.2           # tip low enough that the nut's pocket still has a roof under the board
    for L in BOLT_LENGTHS:
        z_h = min(z_h_max, L + tip_max)
        tip = z_h - L
        if tip >= TIP_MIN and z_h >= Z_T + 3.0:
            if best is None or z_h > best[1]: best = (L, z_h, tip)
    if best is None: sys.exit("no stock bolt length fits")
    BOLT_L, Z_HEAD, TIP = best
    Z_NUT = TIP + NUT_T + 0.2                        # nut pocket roof: the whole nut is on the thread
    CB_DEPTH = H_TOT - Z_HEAD

    def bolt_cut_base(x, y):
        """Through hole + hex nut pocket from underneath, with the two-layer bridge so the hole's start prints over the pocket."""
        return union([hexprism(x, y, -1, Z_NUT + 1, NUT_POCKET_AF),
                      box(x - BOLT_D / 2, y - NUT_POCKET_AF / math.sqrt(3), Z_NUT - 0.01, x + BOLT_D / 2, y + NUT_POCKET_AF / math.sqrt(3), Z_NUT + 0.2),
                      box(x - BOLT_D / 2, y - BOLT_D / 2, Z_NUT + 0.19, x + BOLT_D / 2, y + BOLT_D / 2, Z_NUT + 0.4),
                      cyl_z(x, y, Z_NUT + 0.39, Z_B + 1 - Z_NUT, BOLT_D)])
    def bolt_cut_lid(x, y):
        """Counterbore from the lid face down to the head seat, the bridge layers under it (the lid prints face down), hole."""
        return union([cyl_z(x, y, Z_HEAD, H_TOT - Z_HEAD + 1, HEAD_D),
                      box(x - HEAD_D / 2, y - BOLT_D / 2, Z_HEAD - 0.2, x + HEAD_D / 2, y + BOLT_D / 2, Z_HEAD + 0.01),
                      box(x - BOLT_D / 2, y - BOLT_D / 2, Z_HEAD - 0.4, x + BOLT_D / 2, y + BOLT_D / 2, Z_HEAD - 0.19),
                      cyl_z(x, y, Z_T - 1, Z_HEAD - 0.39 - (Z_T - 1), BOLT_D)])

    # ---- wall-local helpers: u along the wall (box coords), n outward from the wall's OUTER face ------------------------------
    def wall_u(wall, along):                         # along = board coordinate along that wall
        return by(along) if wall in ("left", "right") else bx(along)
    def lbox(wall, u0, u1, n0, n1, z0, z1):
        if wall == "left":   return box(-n1, u0, z0, -n0, u1, z1)
        if wall == "right":  return box(OW + n0, u0, z0, OW + n1, u1, z1)
        if wall == "top":    return box(u0, OD + n0, z0, u1, OD + n1, z1)
        return box(u0, -n1, z0, u1, -n0, z1)
    def lcyl(wall, u, z, r, n0, n1, seg=SEG):        # cylinder along the wall's normal
        c = M.cylinder(n1 - n0, r, r, seg)
        if wall == "left":   return c.rotate([0, -90, 0]).translate([-n0, u, z])
        if wall == "right":  return c.rotate([0, 90, 0]).translate([OW + n0, u, z])
        if wall == "top":    return c.rotate([-90, 0, 0]).translate([u, OD + n0, z])
        return c.rotate([90, 0, 0]).translate([u, -n0, z])
    def wall_len(wall): return OD if wall in ("left", "right") else OW

    def notch(wall, u, w, zb):
        rr = min(w / 2, 1.5); n0, n1 = -(WALL + 0.6), 1.0
        return hull([lcyl(wall, u - w / 2 + rr, zb + rr, rr, n0, n1), lcyl(wall, u + w / 2 - rr, zb + rr, rr, n0, n1),
                     lbox(wall, u - w / 2, u + w / 2, n0, n1, HB, HB + 1)])
    def hole(wall, u, zc, d):                        # round entry, with a 45-degree roof so it prints without support
        r = d / 2
        return hull([lcyl(wall, u, zc, r, -(WALL + 0.6), 1.0),
                     lbox(wall, u - 0.3, u + 0.3, -(WALL + 0.6), 1.0, zc + r * math.sqrt(2) - 0.3, zc + r * math.sqrt(2))])
    def window(wall, u, w, z0, z1):                  # a rectangular opening (card slots), with a shallow finger relief
        return union([lbox(wall, u - w / 2, u + w / 2, -(WALL + 0.6), 1.0, z0, z1),
                      lbox(wall, u - w / 2 - 2.5, u + w / 2 + 2.5, -0.9, 1.0, max(FLOOR, z0 - 2.0), z1 + 2.0)])
    def lug(wall, u, zt, floor_z=None):
        """Zip-tie lug under an entry, top at zt (just under the cable). A tunnel along the wall for the tie; 45-degree gusset
        under it to the wall so it prints without support. If floor_z is given, the lug stands on a flange there instead."""
        zb_block = zt - (BRIDGE + TUN_H + LUG_FLOOR)
        blk = lbox(wall, u - LUG_W / 2, u + LUG_W / 2, -0.01, LUG_OUT, max(0.0, zb_block), zt)
        if zb_block > 0.0:
            zg = max(0.0, zb_block - LUG_OUT)
            blk = hull([blk, lbox(wall, u - LUG_W / 2, u + LUG_W / 2, -0.01, 0.0, zg, zt)])
        tz0 = zt - BRIDGE - TUN_H
        if floor_z is not None: tz0 = max(tz0, floor_z)
        tun = lbox(wall, u - LUG_W / 2 - 1, u + LUG_W / 2 + 1, TUN_N0, TUN_N0 + TUN_W, tz0, zt - BRIDGE)
        return blk, tun, tz0

    # ---- base ------------------------------------------------------------------------------------------------------------------
    base = rounded(0, 0, OW, OD, 0, HB, R_OUT) - rounded(WALL, WALL, OW - WALL, OD - WALL, FLOOR, HB + 1, max(0.6, R_OUT - WALL))
    adds, cuts, lid_cuts, lid_adds, lip_gaps = [], [], [], [], {w: [] for w in ("left", "right", "top", "bottom")}
    for ref, (x, y) in holes:
        X, Y = bx(x), by(y)
        f1 = min(Z_NUT + 0.6, Z_B - 1.0)            # wide foot round the nut, tapering to the boss well under the board
        adds += [cyl_z(X, Y, FLOOR - 0.01, f1 - FLOOR + 0.01, BOSS_FOOT_D),
                 hull([cyl_z(X, Y, f1 - 0.01, 0.01, BOSS_FOOT_D), cyl_z(X, Y, min(f1 + 1.2, Z_B - 0.3), 0.01, BOSS_D)]),
                 cyl_z(X, Y, FLOOR, Z_B - FLOOR, BOSS_D)]
        cuts.append(bolt_cut_base(X, Y))

    lug_records = []                                  # (wall, u, tunnel bottom) for the flange check
    port_report = []
    for p in cfg["ports"]:
        wall, u = p["wall"], wall_u(p["wall"], p["along"])
        k = p["kind"]
        if k == "notch":
            zb = Z_T + p["zb"]; cuts.append(notch(wall, u, p["w"], zb)); ztop_cable = zb; gap_w = p["w"]
            lid_cuts.append(lbox(wall, u - p["w"] / 2, u + p["w"] / 2, -(WALL + 0.6), 1.0, HB - SKIRT_H - 1, Z_LB))  # through the skirt
        elif k == "hole":
            zc = Z_T + p["zc"]; cuts.append(hole(wall, u, zc, p["d"])); ztop_cable = zc - p["d"] / 2; gap_w = p["d"]
        elif k == "bulkhead":
            zc = Z_T + p["zc"]; cuts.append(lcyl(wall, u, zc, p["d"] / 2, -(WALL + 0.6), 1.0)); ztop_cable = None; gap_w = 13.0
            assert zc + p["d"] / 2 + 1.0 <= HB - SKIRT_H, "bulkhead hole must sit in the full-thickness wall, under the rebate"
        elif k == "window":
            cuts.append(window(wall, u, p["w"], Z_T + p["z0"], Z_T + p["z1"])); ztop_cable = None; gap_w = p["w"] + 5
        else: raise ValueError(k)
        if k in ("notch", "bulkhead") or (Z_T + p.get("zc", 0) + p.get("d", 0) / 2 > Z_LB - LIP_H - 0.5):
            lip_gaps[wall].append((u - gap_w / 2 - 1.5, u + gap_w / 2 + 1.5))
        if p.get("lug") and ztop_cable is not None:
            lug_records.append((wall, u, ztop_cable - 0.2, p))
        port_report.append((p["name"], wall, round(u, 1), k))

    # flanges: one each on the left and right walls; where a lug stands on one, the flange is thinner under the lug so the
    # tie's tunnel stays open (the flange is the tunnel's floor there)
    fl_solids, fl_slots, fl_report = [], [], []
    FL_OUT_, FL_SLOT_ = cfg.get("flange_out", FL_OUT), cfg.get("flange_slot", FL_SLOT)
    for fwall, along in cfg["flanges"]:
        u = wall_u(fwall, along)
        near_t = FL_T
        for (w, lu, zt, p) in lug_records:
            if w == fwall and abs(lu - u) < (FL_W + LUG_W) / 2 + 1.0:
                near_t = min(near_t, zt - BRIDGE - TUN_H)
        near_t = max(near_t, 2.0)
        cs = CS.batch_hull([CS.circle(2.0, SEG).translate([a, b]) for a in (u - FL_W / 2 + 2, u + FL_W / 2 - 2) for b in (2.0, FL_OUT_ - 2.0)] +
                           [CS.square([FL_W, 0.01]).translate([u - FL_W / 2, -0.6])])
        def fl_extrude(cs2, z0, z1):
            m = M.extrude(cs2, z1 - z0).translate([0, 0, z0])     # in (u, n) plane
            if fwall == "left":  return m.transform([[0, -1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0]])     # (u,n,z) -> (-n,u,z)
            if fwall == "right": return m.transform([[0, 1, 0, OW], [1, 0, 0, 0], [0, 0, 1, 0]])     # (u,n,z) -> (OW+n,u,z)
            raise ValueError("flanges only on left/right walls")
        outer = fl_extrude(cs ^ CS.square([1000, 1000]).translate([-500, LUG_OUT + 0.5]), 0, FL_T)
        inner = fl_extrude(cs ^ CS.square([1000, LUG_OUT + 0.5 + 0.6]).translate([-500, -0.6]), 0, near_t)
        fl_solids += [outer, inner]
        slot = CS.batch_hull([CS.circle(FL_SLOT_W / 2, SEG).translate([u, FL_SLOT_[0]]), CS.circle(FL_SLOT_W / 2, SEG).translate([u, FL_SLOT_[1]])])
        fl_slots.append(fl_extrude(slot, -1, FL_T + 1))
        fl_report.append((fwall, round(along, 1), near_t))

    lug_solids, tunnels = [], []
    for (w, u, zt, p) in lug_records:
        floor_z = None
        for (fwall, along) in cfg["flanges"]:
            if fwall == w and abs(wall_u(fwall, along) - u) < (FL_W + LUG_W) / 2 + 1.0:
                floor_z = next(t for (fw, fa, t) in fl_report if fw == fwall and fa == round(along, 1))
        blk, tun, tz0 = lug(w, u, zt, floor_z)
        lug_solids.append(blk); tunnels.append(tun)

    vents = []
    for v in cfg.get("vents", []):
        for i in range(v["n"]):
            z = Z_T + v["z0"] + i * v["pitch"]
            vents.append(lbox(v["wall"], wall_u(v["wall"], v["along0"]) if v["wall"] in ("top", "bottom") else wall_u(v["wall"], v["along1"]),
                              wall_u(v["wall"], v["along1"]) if v["wall"] in ("top", "bottom") else wall_u(v["wall"], v["along0"]),
                              -(WALL + 0.6), 1.0, z, z + v["h"]))
            lip_gaps[v["wall"]]  # vents sit low; the lip is high

    # zip-tie grooves (instead of bolts): from each corner hole to the nearest top/bottom edge, down the outside wall, under
    # the base back to the nut pocket. Only where every hole is near an edge.
    tie_cuts_base, tie_cuts_lid = [], []
    for ref in cfg.get("tie_grooves", []):
        x, y = B["fp"][ref]["at"]; X, Y = bx(x), by(y)
        toward_top = Y > OD / 2
        y0, y1 = (Y, OD + 1) if toward_top else (-1, Y)
        tie_cuts_lid.append(box(X - TIE_GW / 2, y0, H_TOT - TIE_GD, X + TIE_GW / 2, y1, H_TOT + 1))
        tie_cuts_base.append(box(X - TIE_GW / 2, y0, -1, X + TIE_GW / 2, y1, TIE_GD))
        wy0, wy1 = (OD - TIE_GD, OD + 1) if toward_top else (-1, TIE_GD)
        tie_cuts_base.append(box(X - TIE_GW / 2, wy0, -1, X + TIE_GW / 2, wy1, HB + 1))
        tie_cuts_lid.append(box(X - TIE_GW / 2, wy0, HB - SKIRT_H - 1, X + TIE_GW / 2, wy1, H_TOT + 1))

    # base underside: board name, version and bolt, mirrored so it reads with the base turned over
    under = []
    for txt, cap, (ux, uy) in cfg["underside_text"](BOLT_L):
        cs = text_cs(txt, cap).mirror([0, 1])        # turned over about X, the text reads the right way round
        under.append(cut_from_bottom(place_cs(cs, bx(ux), by(uy), "c"), DEBOSS))

    a = SKIRT_T + REB_CLR                            # the rebate: the rim's outer part steps in, the lid's skirt covers it
    rebate = box(-30, -30, HB - SKIRT_H, OW + 30, OD + 30, HB + 1) - rounded(a, a, OW - a, OD - a, HB - SKIRT_H - 1, HB + 2, R_OUT - a)
    base = union([base] + adds + lug_solids + fl_solids) - union(cuts + tunnels + fl_slots + vents + tie_cuts_base + under + [rebate])

    # ---- lid (closed position) ---------------------------------------------------------------------------------------------------
    lid = hull([rounded(0, 0, OW, OD, Z_LB, H_TOT - CHAMFER, R_OUT),
                rounded(CHAMFER, CHAMFER, OW - CHAMFER, OD - CHAMFER, H_TOT - 0.01, H_TOT, R_OUT - CHAMFER)])
    skirt = rounded(0, 0, OW, OD, HB - SKIRT_H + SEAM, Z_LB + 0.01, R_OUT) - \
            rounded(SKIRT_T, SKIRT_T, OW - SKIRT_T, OD - SKIRT_T, HB - SKIRT_H, Z_LB + 1, R_OUT - SKIRT_T)
    lid = union([lid, skirt])
    def runs(lo, hi, cut):
        out, s = [], lo
        for a, b in sorted(cut):
            if a > s: out.append((s, min(a, hi)))
            s = max(s, b)
        if s < hi: out.append((s, hi))
        return [(a, b) for a, b in out if b - a >= 4.0]
    i1 = WALL + 0.6                                  # inside face of the walls, plus a little, for things hung from the lid
    lip = []                                         # the skirt locates the lid (2026-11-29), so no inner lip

    pillars, pillar_tops = [], []
    for ref, (x, y) in holes:
        X, Y = bx(x), by(y)
        zt0 = min(Z_HEAD - 1.6, Z_LB)               # wide part from just under the head seat up to the plate
        pillars.append(cyl_z(X, Y, Z_T, Z_LB - Z_T + 0.01, PILLAR_D))
        pillar_tops.append(hull([cyl_z(X, Y, zt0, Z_LB - zt0 + 0.01, PILLAR_TOP_D), cyl_z(X, Y, zt0 - 1.3, 0.01, PILLAR_D)]))
        lid_cuts.append(bolt_cut_lid(X, Y))

    # LEDs: "tube" = a square light guide from the lid down to just over the LED (keeps neighbours from bleeding into each
    # other), "skin" = only the thin window (modules far below the lid, or positions to be confirmed)
    led_report = []
    for led in cfg.get("leds", []):
        X, Y = bx(led["x"]), by(led["y"])
        if led["kind"] == "tube":
            s = led.get("bore", 2.2); wt = 0.9
            under_h = max_height_under(led["x"] - s / 2 - wt, led["y"] - s / 2 - wt, led["x"] + s / 2 + wt, led["y"] + s / 2 + wt)
            zb = Z_T + max(under_h, 0.8) + 0.3
            lid_adds.append(box(X - s / 2 - wt, Y - s / 2 - wt, zb, X + s / 2 + wt, Y + s / 2 + wt, Z_LB + 0.01))
            lid_cuts.append(box(X - s / 2, Y - s / 2, zb - 1, X + s / 2, Y + s / 2, H_TOT - SKIN))
            led_report.append((led["name"], "tube", round(zb - Z_T, 2)))
            fr = s / 2 + 0.45                        # a thin sunk frame round the window shows where it glows
            lid_cuts.append(box(X - fr - 0.45, Y - fr - 0.45, H_TOT - 0.4, X + fr + 0.45, Y + fr + 0.45, H_TOT + 1) -
                            box(X - fr, Y - fr, H_TOT - 1, X + fr, Y + fr, H_TOT + 2))
        else:
            d = led.get("d", 9.0)
            lid_cuts.append(cyl_z(X, Y, Z_LB - 1, H_TOT - SKIN - Z_LB + 1, d))
            led_report.append((led["name"], f"skin {d:.0f} mm", None))
            lid_cuts.append(cyl_z(X, Y, H_TOT - 0.4, 2, d + 1.6) - cyl_z(X, Y, H_TOT - 1, 3, d + 0.6))   # sunk ring
        if led.get("label"):
            lx, ly = led.get("label_at", (led["x"], led["y"]))
            lid_cuts.append(cut_from_top(place_cs(text_cs(led["label"], led.get("label_cap", 2.6)), bx(lx), by(ly),
                                                  led.get("label_anchor", "c"), led.get("label_rot", 0)), H_TOT, DEBOSS))

    # switch chimney (v5's LED ON/OFF slide): a rectangular tube over the lever so a pen tip or a cocktail stick reaches it
    for sl in cfg.get("switch_slots", []):
        x0, y0, x1, y1 = sl["inner"]; wt = 1.0
        zb = Z_T + sl["bottom"]
        lid_adds.append(box(bx(x0) - wt, by(y1) - wt, zb, bx(x1) + wt, by(y0) + wt, Z_LB + 0.01))
        lid_cuts.append(box(bx(x0), by(y1), zb - 1, bx(x1), by(y0), H_TOT + 1))

    # reed switch holder (snap groove on the lid's underside)
    for rd in cfg.get("reed_holders", []):
        D = rd.get("d", 2.6); x0, x1 = bx(rd["x0"]), bx(rd["x1"])
        Yc = OD - i1 - 0.6 - (D + 2.4) / 2 if rd.get("wall", "top") == "top" else rd["Y"]
        rz = Z_LB - 1.2 - D / 2
        blk = box(x0, Yc - (D + 2.4) / 2, Z_LB - D - 2.4, x1, Yc + (D + 2.4) / 2, Z_LB + 0.01)
        groove = M.cylinder(x1 - x0 + 2, D / 2 + 0.15, D / 2 + 0.15, SEG).rotate([0, 90, 0]).translate([x0 - 1, Yc, rz])
        mouth = box(x0 - 1, Yc - (D - 0.4) / 2, Z_LB - D - 3, x1 + 1, Yc + (D - 0.4) / 2, rz)
        lid_adds.append(blk - groove - mouth)
        rd["_under"] = max_height_under(rd["x0"], 0, rd["x1"], 8)

    # branding and labels on the face
    face = []
    if cfg.get("logo"):
        lg = cfg["logo"]; face.append(place_cs(logo_cs(lg["path"], lg["w"]), bx(lg["x"]), by(lg["y"])))
    ft = cfg.get("face_text", [])
    for t in (ft(BOLT_L) if callable(ft) else ft):
        face.append(place_cs(text_cs(t["s"], t["cap"]), bx(t["x"]), by(t["y"]), t.get("anchor", "c"), t.get("rot", 0)))
    for cs in face: lid_cuts.append(cut_from_top(cs, H_TOT, DEBOSS))
    lid_cuts += tie_cuts_lid

    lid = union([lid] + lip + pillars + pillar_tops + lid_adds) - union(lid_cuts)

    # ---- checks ----------------------------------------------------------------------------------------------------------------
    bad = []
    def chk(name, a, b, tol=0.01):
        v = vol(a ^ b); ok = v < tol
        print(f"  {'ok ' if ok else 'HIT'} {name}: {v:.2f} mm3")
        if not ok: bad.append(name)
    print(f"\n== {cfg['name']} ==")
    print(f"board {BW} x {BH} mm; shell outside {OW:.1f} x {OD:.1f} x {H_TOT:.1f} mm closed "
          f"(+ flanges {FL_OUT_:.0f} mm each side: {OW + 2 * FL_OUT_:.1f} mm wide on the bed)")
    print(f"tallest part {TALLEST_REF} {TALLEST:.1f} mm; lid inner face {Z_IN - Z_T:.1f} mm above the board; base rim z {HB:.1f}")
    print(f"BOLTS: M3 x {BOLT_L} (x{len(holes)}), head seat z {Z_HEAD:.1f} (counterbore {CB_DEPTH:.1f} deep), tip z {TIP:.1f}, "
          f"nut pocket {Z_NUT:.1f} deep from underneath (roof {Z_B - Z_NUT:.1f} mm under the board)")
    for name, wall, u, k in port_report: print(f"  port {name:<22} {wall:<6} at {u:6.1f}  {k}")
    for w, a, t in fl_report: print(f"  flange {w} at board {a}: {t:.1f} mm thick next to the wall, {FL_T} beyond the lugs")
    for n, k, z in led_report: print(f"  LED {n:<8} {k}" + (f", guide ends {z} mm above the board" if z is not None else ""))
    for rd in cfg.get("reed_holders", []): print(f"  reed holder x {rd['x0']}-{rd['x1']}: tallest part under it {rd['_under']:.1f} mm")

    for nm, m in (("base", base), ("lid", lid)):
        if str(m.status()) != "Error.NoError": bad.append(f"{nm} invalid"); print("  INVALID", nm, m.status())
    fit = union([part_solid(r) for r in parts])
    board_slab = box(bx(0), by(BH), Z_B, bx(BW), by(0), Z_T)
    boss_zone = union([cyl_z(bx(x), by(y), Z_B - 0.1, 0.2, BOSS_D + 0.2) for _, (x, y) in holes])
    chk("base vs lid, closed", base, lid)
    chk("board vs base (except the boss tops)", board_slab, base - boss_zone)
    chk("parts vs base", fit, base)
    pillar_zone = union([cyl_z(bx(x), by(y), Z_T - 0.1, H_TOT, PILLAR_TOP_D + 0.2) for _, (x, y) in holes])
    chk("parts vs lid", fit - pillar_zone, lid)
    # pillars vs parts, other than the hole's own footprint
    hole_refs = set(cfg["bolt_holes"])
    chk("pillars vs parts", union([part_solid(r) for r in parts if r not in hole_refs]), union(pillars + pillar_tops))
    for nm, solid in cfg.get("plugs", lambda *a: [])(bx, by, Z_T, OW, OD, lcyl, lbox, wall_u):
        chk(f"{nm} vs base", solid, base)
    # bolt: shaft from head seat to tip must be clear of the plastic (it is the hole), tip under the nut's far face
    bolts = union([cyl_z(bx(x), by(y), TIP, BOLT_L, 2.9) for _, (x, y) in holes])
    chk("bolt shafts vs base", bolts, base); chk("bolt shafts vs lid", bolts, lid)
    nuts = union([hexprism(bx(x), by(y), Z_NUT - NUT_T, NUT_T, NUT_AF) for _, (x, y) in holes])
    chk("nuts vs base", nuts, base)
    heads = union([cyl_z(bx(x), by(y), Z_HEAD, HEAD_H, 5.6) for _, (x, y) in holes])
    chk("bolt heads vs lid", heads, lid)
    print(f"  {'ok ' if TIP >= TIP_MIN else 'HIT'} bolt tip {TIP:.2f} mm above the underside; nut fully threaded "
          f"({Z_NUT - NUT_T - TIP:.2f} mm of bolt below it); heads {H_TOT - Z_HEAD - HEAD_H:.2f} mm below the lid face")

    # ---- outputs ---------------------------------------------------------------------------------------------------------------
    lid_print = lid.rotate([180, 0, 0]).translate([0, OD, H_TOT])        # face down on the bed
    stem = cfg["stem"]
    outs = [(f"{stem}_base.stl", base), (f"{stem}_lid.stl", lid_print),
            (f"{stem}_closed_preview.stl", union([base, lid, fit, board_slab]))]
    if cfg.get("coupon"):                                                # a corner piece to test the fit first
        x0, y0, x1, y1 = cfg["coupon"]
        reg = box(bx(x0), by(y1), -1, bx(x1), by(y0), H_TOT + 1)
        outs.append((f"{stem}_coupon_base.stl", base ^ reg))
        outs.append((f"{stem}_coupon_lid.stl", (lid ^ reg).rotate([180, 0, 0]).translate([0, OD, H_TOT])))
    for name, m in outs:
        bb = m.bounding_box()
        print(f"{name}: {write_stl(m, os.path.join(here, name), cfg['name']):,} triangles, "
              f"{bb[3] - bb[0]:.1f} x {bb[4] - bb[1]:.1f} x {bb[5] - bb[2]:.1f} mm")
    summary = dict(board=cfg["name"], outside_mm=[round(OW, 1), round(OD, 1), round(H_TOT, 1)],
                   bed_mm=[round(OW + 2 * FL_OUT_, 1), round(OD + 2 * LUG_OUT, 1)], bolt=f"M3x{BOLT_L}", bolts=len(holes),
                   counterbore_mm=round(CB_DEPTH, 1), nut_pocket_mm=round(Z_NUT, 1), tallest=[TALLEST_REF, TALLEST],
                   ports=[p[0] for p in port_report], checks_failed=bad)
    json.dump(summary, open(os.path.join(here, f"{stem}_summary.json"), "w"), indent=1)
    return bad


def write_stl(m, path, title):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]; t = np.asarray(mesh.tri_verts)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    with open(path, "wb") as f:
        f.write(f"RiverNode {title} shell".encode().ljust(80, b" ")); f.write(struct.pack("<I", len(t)))
        rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3), ("c", "<f4", 3), ("x", "<u2")])
        rec["n"], rec["a"], rec["b"], rec["c"] = n, a, b, c
        f.write(rec.tobytes())
    return len(t)
