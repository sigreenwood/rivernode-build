# Board shell

A printed base and lid for the **v3.5** board. **Four M3 bolts through the board's own corner holes** hold the lid, board
and base together, with the nuts held in hex pockets under the base. Every cable comes in through its own entry with a
zip-tie point, the LEDs glow through thin windows in the lid, and a flush lip gives a neat seam. The shell sits inside
your weatherproof outer box.

![v3.5 board shell](RiverNode_v3.5_shell_closed.png)

| File | What it is |
|---|---|
| `RiverNode_v3.5_shell_base.stl` | The base. Print it as it lies, floor down. 217 × 150 mm on the bed with its two mounting flanges: fits a 220 mm bed |
| `RiverNode_v3.5_shell_lid.stl` | The lid, already turned face down for printing |
| `RiverNode_v3.5_shell_coupon_base.stl`, `RiverNode_v3.5_shell_coupon_lid.stl` | One corner of each: a bolt, a nut pocket, the 12 V entry and a flange. **Print these first** to check the fit and how your filament shows the LEDs |
| `RiverNode_v3.5_shell_*.png` | Pictures: closed, base, lid face, lid inside |
| [`shell-generator/`](shell-generator/) | The Python that makes the STLs, if you want to change something |
| `RiverNode_v3a_base.stl`, `_cover.stl`, `_coupon.stl` | The earlier base and flat cover, for v3a and v3a.2 boards (same outline and holes) |

Closed it measures 189 × 143 × 32 mm.

## What you need

| | |
|---|---|
| Bolts | **4 × M3 × 25 mm**, socket cap or button head |
| Nuts | **4 × M3 hex nuts** |
| **Or instead of bolts and nuts** | **4 × 2 mm zip ties**, about 150 mm long. Each goes down through a corner hole, under the base, up the side and over the lid, lying flush in the grooves at each corner |
| Mounting | 2 × M3 or M4 screws through the slotted flanges into the outer box's back plate |
| Cable ties | 2 mm, one for each cable entry |
| Filament | **PETG or ASA** in a **light colour** (white, natural or light grey) so the LEDs show through |

## Printing

- **PETG or ASA, not PLA**: PLA softens at about 55 °C.
- 0.2 mm layers, 3 walls, 15–20 % infill, **no supports**. The cable holes have pointed tops, and the overhangs print as bridges.
- Print the lid face down, as the file lies. Each LED window is the first two layers, 0.4 mm thick.
- Push a nut into each hex pocket under the base. A tap with a bolt head seats it, and the pocket stops it turning.

## Putting it together

1. Screw the base to the outer box's back plate through the two flange slots.
2. Lay the board on the four bosses. Bring each cable in through its entry and into its screw terminal.
3. Fit the lid and bolt through each corner: finger-tight, then a quarter turn. The board is clamped between the bosses
   and the lid's pillars. The fine line left at the seam is meant to be there.
4. Zip-tie each cable to the lug under its entry. The tie goes through the tunnel in the lug and round the cable.

| Entry | Side | |
|---|---|---|
| 12 V in, to J1 (or to the INA228 first, if fitted) | left | 9 mm |
| Reed switch, to J20 | left | 7 mm. The reed sits outside, on the outer box where the magnet reaches it. Bring in its own wires, or a short lead with a DuPont connector outside, so the reed plugs on or a jumper shorts it |
| Earth wire, from the E1 stud | right | 8 mm |
| Probe 1 (J5), probe 2 (J6) | right | 8 mm each |
| Radar, Qwiic cable | bottom | 8 mm: the Qwiic plug passes through |
| 4G aerial | top | a 12 mm slot over the 4G module's aerial socket. The aerial screws straight on |

**LED windows**: **ESP32**, **INA228**, **SHT45** and **OPENLOG**, each a 9 mm circle with a ring round it. Stick the
three foam-taped modules down with their LED under their window. Vents by the SHT45 let it read the air in the outer box.

The lid carries the RiverNode mark, **"board v3.5"** and the bolt size; the base's underside carries the same.

## Changing it

The generator checks every part, plug, bolt and nut against the plastic, and picks the bolt length from the usual M3
sizes. Part heights are set in `shell-generator/gen_shell_v35.py`. To rebuild:

```sh
python3 -m pip install --target ~/.cache/rivernode-enclosure-py manifold3d "numpy<2.1" fonttools
cd shell-generator && PYTHONPATH=~/.cache/rivernode-enclosure-py python3 gen_shell_v35.py
```

Licensed CC BY-NC-SA 4.0, like everything here.
