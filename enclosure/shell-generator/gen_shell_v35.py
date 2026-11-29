#!/usr/bin/env python3
"""RiverNode v3.5 board shell (2026-11-29): base + lid, four M3 bolts through the corner holes H1-H4, nuts held in
the base. The corner holes are near the edges, so zip ties through them work instead of bolts: grooves on the lid, walls and
underside let a 2 mm tie lie flush.

    PYTHONPATH=~/.cache/rivernode-enclosure-py python3 gen_shell_v35.py

Board data: board_parts.json, written from the KiCad board by dump_board.py (run it with KiCad's own Python after the board
moves). Shared code: shell_engine.py. Exits 1 if any check fails.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shell_engine as E

# Heights above the board's top face, mm: ESTIMATES from the parts' classes (CHECK on a built board, the tallest first).
RULES = [("CP_Radial_D10.0", 20.0),      # C31 470u 35 V: 10 x 20 mm is common; it sets the shell's height
         ("CP_Radial_D8.0", 12.5), ("CP_Radial_D6.3", 11.5), ("CP_Radial_D5.0", 11.5), ("C_Disc", 8.0),
         ("DO-15", 4.5), ("DO-35", 2.5), ("DO-41", 3.5), ("Fuse_Bourns_MF-R010", 11.0), ("GDT_Bourns_2026", 9.0),
         ("Module_DS3231", 11.0), ("Module_ESP32-S3-Pico", 13.5),     # 8.5 mm sockets + module + its parts
         ("Module_SIM7600X", 17.0),                                    # 8.5 mm sockets + module, shield and SMA up
         ("MountingHole_3.2mm_M3_Pad_Via", 10.0),                      # E1 earth stud: bolt, ring terminal, nut
         ("MountingHole", 0.0), ("PinHeader_1x02", 9.0), ("PinSocket_1x06", 12.0), ("R_Axial", 3.5),
         ("SOT-23-6", 1.3), ("TO-220F", 5.5), ("TO-92", 8.0), ("KF128", 10.5), ("TE_282837", 11.0),
         ("TestPoint", 1.0)]
def height(ref, f):
    for k, h in RULES:
        if k in f["fpid"]: return h
    print("  (no height rule for", ref, f["fpid"], "- using 3.0)"); return 3.0

SMA_X, SMA_ZC = 157.5, 13.3      # SIM7600's SMA (its aerial screws straight on): CHECK x and the height above the board
LOGO = os.path.join(HERE, "logo_mark.json")
cfg = dict(
    name="v3.5", stem="RiverNode_v3.5_shell", out_dir=HERE, board_json=os.path.join(HERE, "board_parts.json"),
    height=height,
    extra_blocks={   # off-board modules on foam tape (their printed outlines) and the buck's body beside its socket
        "INA228 (foam tape)": ([2.0, 48.0, 29.6, 70.6], 11.0), "SHT45 (foam tape)": ([12.0, 102.5, 41.5, 124.5], 8.0),
        "OpenLog (foam tape)": ([85.0, 103.0, 115.0, 131.0], 9.0), "MOD4 buck body": ([22.0, 78.0, 55.3, 94.4], 12.0),
        "SIM7600 SMA": ([SMA_X - 5.0, 5.0, SMA_X + 5.0, 14.6], SMA_ZC + 4.0)},
    bolt_holes=["H1", "H2", "H3", "H4"],
    tie_grooves=["H1", "H2", "H3", "H4"],
    ports=[
        dict(name="12 V in (J1 / INA228)", wall="left", along=21.6, kind="hole", d=9.0, zc=5.5, lug=True),
        dict(name="reed switch wires (J20)", wall="left", along=76.2, kind="hole", d=7.0, zc=5.5, lug=True),
        dict(name="earth wire (E1)", wall="right", along=73.66, kind="hole", d=8.0, zc=6.0, lug=True),
        dict(name="probe 1 (J5)", wall="right", along=95.0, kind="hole", d=8.0, zc=5.5, lug=True),
        dict(name="probe 2 (J6)", wall="right", along=117.0, kind="hole", d=8.0, zc=5.5, lug=True),
        dict(name="radar Qwiic cable", wall="bottom", along=125.0, kind="hole", d=8.0, zc=6.0, lug=True),
        dict(name="4G aerial (SIM7600 SMA)", wall="top", along=SMA_X, kind="notch", w=12.0, zb=SMA_ZC - 6.0 - 2.3, lug=False),
    ],
    vents=[dict(wall="bottom", along0=16.0, along1=38.0, z0=3.0, h=1.6, pitch=3.4, n=3)],   # by the SHT45's outline
    flange_out=14.0, flange_slot=(6.5, 10.0),    # 216.8 mm on the bed: fits a 220 mm bed
    flanges=[("left", 48.0), ("right", 48.0)],
    leds=[   # thin windows; the foam-taped modules go down with their LED under the window
        dict(name="ESP32", x=81.25, y=53.0, kind="skin", d=9.0, label="ESP32", label_at=(87.6, 53.0), label_anchor="l"),
        dict(name="INA228", x=15.8, y=59.3, kind="skin", d=9.0, label="INA228", label_at=(15.8, 66.3)),
        dict(name="SHT45", x=26.75, y=113.5, kind="skin", d=9.0, label="SHT45", label_at=(26.75, 120.5)),
        dict(name="OpenLog", x=100.0, y=117.0, kind="skin", d=9.0, label="OPENLOG", label_at=(100.0, 124.0)),
    ],
    logo=dict(path=LOGO, w=24.0, x=128.0, y=76.0),
    face_text=lambda L: [dict(s="RiverNode", cap=9.0, x=128.0, y=95.0), dict(s="board v3.5", cap=4.5, x=128.0, y=106.0),
                         dict(s=f"M3x{L}", cap=2.8, x=16.0, y=131.0, anchor="l")],
    underside_text=lambda L: [("RiverNode v3.5", 7.0, (91.0, 80.0)), (f"M3x{L} bolts + M3 nuts, or zip ties", 4.0, (91.0, 66.0)),
                              ("PETG / ASA", 4.0, (91.0, 57.0))],
    coupon=(-12.0, -12.0, 50.0, 62.0),                  # H1 corner, 12 V entry and lug, the left flange
)

if __name__ == "__main__":
    bad = E.build(cfg)
    print("FAILED:", bad) if bad else print("all checks passed")
    sys.exit(1 if bad else 0)
