"""Generate the custom KiCad 9 symbol + footprint for the MEMSIC MMC5983MA.

Source of every number below: MEMSIC MMC5983MA datasheet Rev A (formal release
4/3/2019), stored in 02_Datasheets/MEMSIC_MMC5983MA_RevA.pdf
  - Pin table ............................ page 9  ("Pin Description: LGA Package")
  - Pin functions / CAP / INT notes ...... page 11
  - Package drawing + LAND PATTERN ....... page 20 (all dimensions in mm)

Land pattern (page 20, top view):
  pad size  0.30 x 0.45 mm (top/bottom rows), 0.45 x 0.30 mm (left/right columns)
  pitch     0.50 mm
  pad centre-to-centre across the package 2.55 mm  -> pad centres at +/-1.275 mm
  outline   3.00 x 3.00 mm, pin-1 mark at the TOP-RIGHT corner of the top view.
Pin order (top view): 1-4 top row right->left, 5-8 left column top->bottom,
9-12 bottom row left->right, 13-16 right column bottom->top.

Usage: python gen_lib.py <01_Libraries dir>
"""
import os
import sys
import uuid

NS = uuid.UUID("0b8f5a3e-5e7c-4d55-9c55-6d3c1b2a4f01")
DS_URL = "https://www.memsic.com/Public/Uploads/uploadfile/files/20220119/MMC5983MADatasheetRevA.pdf"


def uid(*p):
    return str(uuid.uuid5(NS, "/".join(map(str, p))))


def fm(v):
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


# ---------------------------------------------------------------- symbol --
# (number, name, electrical type, side, position)
#   side L/R: position = y (library units, y up); side T/B: position = x
PINS = [
    ("2", "VDD", "power_in", "L", 7.62),
    ("13", "VDDIO", "power_in", "L", 2.54),
    ("4", "SPI_CS", "input", "L", -2.54),
    ("10", "CAP", "passive", "L", -7.62),
    ("1", "SCL/SPI_SCK", "input", "R", 7.62),
    ("16", "SDA/SPI_SDI", "bidirectional", "R", 2.54),
    ("15", "INT", "tri_state", "R", -2.54),
    ("5", "SPI_SDO", "tri_state", "R", -7.62),
    ("9", "GND", "power_in", "B", -2.54),
    ("11", "GND", "power_in", "B", 2.54),
    ("3", "NC", "no_connect", "T", -7.62),
    ("6", "NC", "no_connect", "T", -5.08),
    ("7", "NC", "no_connect", "T", -2.54),
    ("8", "NC", "no_connect", "T", 0.0),
    ("12", "NC", "no_connect", "T", 2.54),
    ("14", "NC", "no_connect", "T", 5.08),
]


def sym_pin(num, name, typ, side, pos):
    if side == "L":
        at = (-15.24, pos, 0)
    elif side == "R":
        at = (15.24, pos, 180)
    elif side == "T":
        at = (pos, 15.24, 270)
    else:
        at = (pos, -15.24, 90)
    return ('\t\t\t(pin %s line (at %s %s %d) (length 2.54)\n'
            '\t\t\t\t(name "%s" (effects (font (size 1.27 1.27))))\n'
            '\t\t\t\t(number "%s" (effects (font (size 1.27 1.27))))\n\t\t\t)') % (
        typ, fm(at[0]), fm(at[1]), at[2], name, num)


def prop(name, val, x, y, hide=False, just=None):
    e = "(font (size 1.27 1.27))"
    if just:
        e += " (justify %s)" % just
    if hide:
        e += " (hide yes)"
    return '\t\t(property "%s" "%s" (at %s %s 0) (effects %s))' % (name, val, fm(x), fm(y), e)


def symbol_lib():
    o = ['(kicad_symbol_lib', '\t(version 20241209)', '\t(generator "gen_lib.py")', '\t(generator_version "9.0")',
         '\t(symbol "MMC5983MA"', '\t\t(pin_names (offset 1.016))', '\t\t(exclude_from_sim no)',
         '\t\t(in_bom yes)', '\t\t(on_board yes)']
    o.append(prop("Reference", "U", -12.7, 19.05, just="left"))
    o.append(prop("Value", "MMC5983MA", -12.7, -19.05, just="left"))
    o.append(prop("Footprint", "CubeSat_Mag:MEMSIC_LGA-16_3x3mm_P0.5mm", 0, -22.86, hide=True))
    o.append(prop("Datasheet", DS_URL, 0, -25.4, hide=True))
    o.append(prop("Description",
                  "MEMSIC 3-axis AMR magnetic sensor, +/-8 G, 18-bit, I2C (400 kHz) / SPI (10 MHz), "
                  "SET/RESET, temperature sensor, LGA-16 3x3x1 mm", 0, -27.94, hide=True))
    o.append(prop("Manufacturer", "MEMSIC", 0, -30.48, hide=True))
    o.append(prop("MPN", "MMC5983MA", 0, -33.02, hide=True))
    o.append(prop("ki_keywords", "magnetometer compass AMR 3-axis I2C SPI MEMSIC", 0, 0, hide=True))
    o.append(prop("ki_fp_filters", "MEMSIC*LGA*16*3x3mm*", 0, 0, hide=True))
    o.append('\t\t(symbol "MMC5983MA_0_1"\n\t\t\t(rectangle (start -12.7 12.7) (end 12.7 -12.7) '
             '(stroke (width 0.254) (type default)) (fill (type background)))\n\t\t)')
    o.append('\t\t(symbol "MMC5983MA_1_1"')
    for p in PINS:
        o.append(sym_pin(*p))
    o.append('\t\t)')
    o.append('\t\t(embedded_fonts no)')
    o.append('\t)')
    o.append(')')
    return "\n".join(o) + "\n"


# ------------------------------------------------------------- footprint --
C = 1.275    # pad centre offset from package centre (2.55 / 2)
P = 0.5      # pitch
ROW = [0.75, 0.25, -0.25, -0.75]


def pad_positions():
    pads = {}
    for i, x in enumerate(ROW):                 # 1..4 top row, right -> left
        pads[str(1 + i)] = (x, -C, 0.30, 0.45)
    for i, y in enumerate([-0.75, -0.25, 0.25, 0.75]):   # 5..8 left column, top -> bottom
        pads[str(5 + i)] = (-C, y, 0.45, 0.30)
    for i, x in enumerate([-0.75, -0.25, 0.25, 0.75]):   # 9..12 bottom row, left -> right
        pads[str(9 + i)] = (x, C, 0.30, 0.45)
    for i, y in enumerate([0.75, 0.25, -0.25, -0.75]):   # 13..16 right column, bottom -> top
        pads[str(13 + i)] = (C, y, 0.45, 0.30)
    return pads


def footprint():
    n = "MEMSIC_LGA-16_3x3mm_P0.5mm"
    o = ['(footprint "%s"' % n, '\t(version 20241229)', '\t(generator "gen_lib.py")', '\t(generator_version "9.0")',
         '\t(layer "F.Cu")',
         '\t(descr "MEMSIC MMC5983MA LGA-16 3.0x3.0x1.0 mm, 0.5 mm pitch. Land pattern per MEMSIC MMC5983MA '
         'datasheet Rev A page 20: pads 0.30x0.45 mm, centre-to-centre 2.55 mm. PIN 1 IS AT THE TOP-RIGHT CORNER '
         '(top view). %s")' % DS_URL,
         '\t(tags "LGA-16 MEMSIC MMC5983MA magnetometer")']

    def fprop(name, val, x, y, layer, hide=False, size=1.0, th=0.15):
        h = " (hide yes)" if hide else ""
        return ('\t(property "%s" "%s" (at %s %s 0) (layer "%s") (uuid "%s")\n'
                '\t\t(effects (font (size %s %s) (thickness %s))%s)\n\t)') % (
            name, val, fm(x), fm(y), layer, uid(n, name), fm(size), fm(size), fm(th), h)

    o.append(fprop("Reference", "REF**", 0, -2.8, "F.SilkS"))
    o.append(fprop("Value", "MMC5983MA", 0, 2.8, "F.Fab"))
    o.append(fprop("Datasheet", DS_URL, 0, 0, "F.Fab", hide=True))
    o.append(fprop("Description", "MEMSIC LGA-16 3x3 mm, 0.5 mm pitch, pin 1 top-right", 0, 0, "F.Fab", hide=True))
    o.append('\t(attr smd)')

    k = 0

    def line(a, b, layer, w):
        nonlocal k
        k += 1
        return ('\t(fp_line (start %s %s) (end %s %s) (stroke (width %s) (type solid)) (layer "%s") (uuid "%s"))'
                % (fm(a[0]), fm(a[1]), fm(b[0]), fm(b[1]), fm(w), layer, uid(n, "l", k)))

    # silkscreen: corner marks only (pads reach the package edge), >=0.2 mm from copper
    s, e = 1.65, 1.1
    for sx in (-1, 1):
        for sy in (-1, 1):
            o.append(line((sx * s, sy * s), (sx * e, sy * s), "F.SilkS", 0.12))
            o.append(line((sx * s, sy * s), (sx * s, sy * e), "F.SilkS", 0.12))
    # pin-1 dot outside the TOP-RIGHT corner
    o.append('\t(fp_circle (center 2.0 -2.0) (end 2.15 -2.0) (stroke (width 0.12) (type solid)) (fill yes) '
             '(layer "F.SilkS") (uuid "%s"))' % uid(n, "dot"))
    # fabrication outline 3x3 with chamfer at pin-1 corner (top-right)
    ch = 0.5
    pts = [(-1.5, -1.5), (1.5 - ch, -1.5), (1.5, -1.5 + ch), (1.5, 1.5), (-1.5, 1.5), (-1.5, -1.5)]
    for a, b in zip(pts, pts[1:]):
        o.append(line(a, b, "F.Fab", 0.1))
    # courtyard: package body 3x3 + 0.25 mm
    cy = 1.75
    cpts = [(-cy, -cy), (cy, -cy), (cy, cy), (-cy, cy), (-cy, -cy)]
    for a, b in zip(cpts, cpts[1:]):
        o.append(line(a, b, "F.CrtYd", 0.05))
    o.append(('\t(fp_text user "${REFERENCE}" (at 0 0 0) (layer "F.Fab") (uuid "%s")\n'
              '\t\t(effects (font (size 0.6 0.6) (thickness 0.09)))\n\t)') % uid(n, "fabref"))
    o.append(('\t(fp_text user "Sensing axes per datasheet p.20 (after SET): +X toward pins 5-8 side, '
              '+Y toward pins 9-12 side, Z into board" (at 0 4.2 0) (layer "Cmts.User") (uuid "%s")\n'
              '\t\t(effects (font (size 0.4 0.4) (thickness 0.06)))\n\t)') % uid(n, "axes"))
    for num, (x, y, w, h) in sorted(pad_positions().items(), key=lambda t: int(t[0])):
        o.append('\t(pad "%s" smd rect (at %s %s) (size %s %s) (layers "F.Cu" "F.Paste" "F.Mask") (uuid "%s"))' % (
            num, fm(x), fm(y), fm(w), fm(h), uid(n, "pad", num)))
    o.append('\t(embedded_fonts no)')
    o.append(')')
    return n, "\n".join(o) + "\n"


def main(libdir):
    with open(os.path.join(libdir, "CubeSat_Mag.kicad_sym"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(symbol_lib())
    n, txt = footprint()
    pretty = os.path.join(libdir, "CubeSat_Mag.pretty")
    os.makedirs(pretty, exist_ok=True)
    with open(os.path.join(pretty, n + ".kicad_mod"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(txt)
    # self-checks against the datasheet numbers
    pads = pad_positions()
    assert len(pads) == 16
    assert abs((pads["16"][0] - pads["5"][0]) - 2.55) < 1e-9      # 2.550 mm centre-to-centre
    assert abs((pads["9"][1] - pads["1"][1]) - 2.55) < 1e-9
    assert all(abs(abs(pads[a][0] - pads[b][0]) - P) < 1e-9 for a, b in (("1", "2"), ("2", "3"), ("3", "4")))
    assert pads["1"][0] > 0 and pads["1"][1] < 0                  # pin 1 top-right
    print("wrote CubeSat_Mag.kicad_sym and", n)


if __name__ == "__main__":
    main(sys.argv[1])
