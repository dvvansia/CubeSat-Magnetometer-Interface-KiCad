"""Generate the CubeSat 3-axis magnetometer interface board (KiCad 9 hierarchical schematic).

Same method as Project 03 (CubeSat PDU): native KiCad 9 S-expression files are
written by script. Every symbol is copied from the official KiCad 9.0 libraries,
except the MEMSIC MMC5983MA, which comes from the project library in
01_Libraries (built by gen_lib.py from the MEMSIC datasheet). Pin coordinates
come from the library pin data, so wires end exactly on pins. Connectivity is
checked independently afterwards with kicad-cli (netlist + ERC).

Usage:  python gen_mag.py <project_root>      (writes into <project_root>/00_Project)
"""
import json
import os
import sys
import uuid as _uuid

import kisexpr as K

PROJECT = "CubeSat_Magnetometer"
DATE = "2026-12-10"
REV = "1.0"
COMPANY = "Educational design - NOT flight qualified"
NS = _uuid.UUID("3d0f7b0e-1c55-4a8e-8a5a-2f6c9e1d4b77")
MMC_DS = "https://www.memsic.com/Public/Uploads/uploadfile/files/20220119/MMC5983MADatasheetRevA.pdf"


def uid(*parts):
    return str(_uuid.uuid5(NS, "/".join(str(p) for p in parts)))


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def f(v):
    return K.fmt(float(v))


def eff(justify=None, hide=False, size=1.27, bold=False):
    s = "(effects (font (size %s %s)%s)" % (f(size), f(size), " (bold yes)" if bold else "")
    if justify:
        s += " (justify %s)" % justify
    if hide:
        s += " (hide yes)"
    return s + ")"


ROOT_UUID = uid("root")


class Part:
    def __init__(self, sheet, lib_id, ref, value, x, y, rot, mirror, flat, fields):
        self.sheet, self.lib_id, self.ref, self.value = sheet, lib_id, ref, value
        self.x, self.y, self.rot, self.mirror = x, y, rot, mirror
        self.flat, self.fields = flat, fields
        self.pin_data = K.pins(flat)

    def p(self, num):
        px, py, _, _, _ = self.pin_data[str(num)]
        if self.mirror:
            px = -px
        dx, dy = K.xform(px, py, self.rot)
        return (round(self.x + dx, 4), round(self.y + dy, 4))


class Sheet:
    def __init__(self, key, filename, title, paper="A4", page="1"):
        self.key, self.filename, self.title, self.paper, self.page = key, filename, title, paper, page
        self.parts, self.wires, self.labels, self.hlabels = [], [], [], []
        self.texts, self.rects, self.sheets, self.ncs = [], [], [], []
        self.libs = {}
        self.pwr_count = 0
        self.path = "/" + ROOT_UUID if key == "root" else None
        self.uuid = ROOT_UUID if key == "root" else uid("sheetfile", key)

    def part(self, lib, name, ref, value, x, y, rot=0, mirror=False, fp=None,
             ref_at=None, val_at=None, fields=None, ref_just=None, val_just=None, show_fields=()):
        flat = K.flat_symbol(lib, name)
        lib_id = lib + ":" + name
        self.libs[lib_id] = flat
        props = {p[1]: p[2] for p in K.find(flat, "property")}
        flds = {
            "Reference": ref,
            "Value": value,
            "Footprint": fp if fp is not None else props.get("Footprint", ""),
            "Datasheet": props.get("Datasheet", ""),
            "Description": props.get("Description", ""),
        }
        if fields:
            flds.update(fields)
        pt = Part(self, lib_id, ref, value, x, y, rot, mirror, flat, flds)
        pt.ref_at, pt.val_at = ref_at, val_at
        pt.ref_just, pt.val_just = ref_just, val_just
        pt.show_fields = show_fields
        self.parts.append(pt)
        return pt

    def gnd(self, x, y, rot=0):
        self.pwr_count += 1
        ref = "#PWR%s%02d" % (self.page, self.pwr_count)
        if rot == 0:
            return self.part("power", "GND", ref, "GND", x, y, ref_at=(x, y + 6.35), val_at=(x, y + 4.4))
        return self.part("power", "GND", ref, "GND", x, y, rot=rot,
                         ref_at=(x - 6.35, y), val_at=(x - 4.6, y), ref_just="", val_just="")

    def pwr_flag(self, x, y, rot=0):
        self.pwr_count += 1
        ref = "#FLG%s%02d" % (self.page, self.pwr_count)
        return self.part("power", "PWR_FLAG", ref, "PWR_FLAG", x, y, rot=rot,
                         ref_at=(x, y - 1.9), val_at=(x, y - 4.2))

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            if a != b:
                self.wires.append((a, b))

    def label(self, name, x, y, rot=0):
        self.labels.append((name, x, y, rot))

    def hlabel(self, name, x, y, rot, shape):
        self.hlabels.append((name, x, y, rot, shape))

    def nc(self, x, y):
        self.ncs.append((x, y))

    def text(self, s, x, y, size=1.27, bold=False):
        self.texts.append((s, x, y, size, bold))

    def rect(self, x1, y1, x2, y2, title=None):
        self.rects.append((x1, y1, x2, y2))
        if title:
            self.text(title, x1 + 1.27, y1 + 1.27, size=1.5, bold=True)

    def junctions(self):
        cnt = {}
        for a, b in self.wires:
            for p in (a, b):
                cnt[p] = cnt.get(p, 0) + 1
        pinpts = set()
        for pt in self.parts:
            for n in pt.pin_data:
                pinpts.add(pt.p(n))
        for p in list(cnt):
            if p in pinpts:
                cnt[p] += 1
        for (a, b) in self.wires:
            for p in list(cnt):
                if p in (a, b):
                    continue
                if a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1]):
                    cnt[p] += 2
                if a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0]):
                    cnt[p] += 2
        return sorted(p for p, c in cnt.items() if c >= 3)

    def render(self, comments=()):
        o = ["(kicad_sch", '\t(version 20250114)\n\t(generator "eeschema")\n\t(generator_version "9.0")',
             "\t(uuid %s)" % q(self.uuid), '\t(paper "%s")' % self.paper]
        tb = '\t(title_block\n\t\t(title %s)\n\t\t(date "%s")\n\t\t(rev "%s")\n\t\t(company %s)' % (
            q(self.title), DATE, REV, q(COMPANY))
        for i, c in enumerate(comments, 1):
            tb += "\n\t\t(comment %d %s)" % (i, q(c))
        o.append(tb + "\n\t)")
        o.append("\t(lib_symbols")
        for lid, flat in sorted(self.libs.items()):
            fl = K.deepcopy(flat)
            fl[1] = lid
            o.append(K.dump(fl, 2))
        o.append("\t)")
        for j in self.junctions():
            o.append("\t(junction (at %s %s) (diameter 0) (color 0 0 0 0) (uuid %s))" % (
                f(j[0]), f(j[1]), q(uid(self.key, "j", j))))
        for (x, y) in self.ncs:
            o.append("\t(no_connect (at %s %s) (uuid %s))" % (f(x), f(y), q(uid(self.key, "nc", x, y))))
        for i, (a, b) in enumerate(self.wires):
            o.append("\t(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid %s))" % (
                f(a[0]), f(a[1]), f(b[0]), f(b[1]), q(uid(self.key, "w", i, a, b))))
        for i, (x1, y1, x2, y2) in enumerate(self.rects):
            o.append("\t(rectangle (start %s %s) (end %s %s) (stroke (width 0.254) (type dash) (color 0 72 132 1)) (fill (type none)) (uuid %s))" % (
                f(x1), f(y1), f(x2), f(y2), q(uid(self.key, "r", i))))
        for i, (s, x, y, size, bold) in enumerate(self.texts):
            o.append("\t(text %s (exclude_from_sim no) (at %s %s 0) %s (uuid %s))" % (
                q(s), f(x), f(y), eff("left top", size=size, bold=bold), q(uid(self.key, "t", i))))
        for i, (name, x, y, rot) in enumerate(self.labels):
            just = "left bottom" if rot in (0, 90) else "right bottom"
            o.append("\t(label %s (at %s %s %d) (fields_autoplaced yes) %s (uuid %s))" % (
                q(name), f(x), f(y), rot, eff(just), q(uid(self.key, "l", i, name))))
        for i, (name, x, y, rot, shape) in enumerate(self.hlabels):
            just = "left" if rot == 0 else "right"
            o.append("\t(hierarchical_label %s (shape %s) (at %s %s %d) (fields_autoplaced yes) %s (uuid %s))" % (
                q(name), shape, f(x), f(y), rot, eff(just), q(uid(self.key, "h", i, name))))
        for pt in self.parts:
            o.append(self.render_part(pt))
        for sh in self.sheets:
            o.append(sh)
        if self.key == "root":
            o.append('\t(sheet_instances\n\t\t(path "/" (page "1"))\n\t)')
        o.append("\t(embedded_fonts no)")
        o.append(")")
        return "\n".join(o) + "\n"

    def render_part(self, pt):
        u = uid(self.key, "sym", pt.ref)
        is_pwr = pt.ref.startswith("#")
        s = "\t(symbol (lib_id %s) (at %s %s %d)%s (unit 1) (exclude_from_sim no) (in_bom %s) (on_board %s) (dnp no) (uuid %s)\n" % (
            q(pt.lib_id), f(pt.x), f(pt.y), pt.rot, " (mirror y)" if pt.mirror else "",
            "no" if is_pwr else "yes", "no" if is_pwr else "yes", q(u))
        rx, ry = pt.ref_at or (pt.x + 2.54, pt.y - 1.27)
        vx, vy = pt.val_at or (pt.x + 2.54, pt.y + 1.27)
        rj = pt.ref_just if pt.ref_just is not None else ("left" if pt.ref_at is None else None)
        vj = pt.val_just if pt.val_just is not None else ("left" if pt.val_at is None else None)
        rj = rj or None
        vj = vj or None
        fa = 0
        if pt.rot in (90, 270) and not is_pwr:
            fa = 90
        if pt.rot == 90:
            sw = {"left": "right", "right": "left"}
            rj, vj = sw.get(rj, rj), sw.get(vj, vj)
        for k, v in pt.fields.items():
            if k == "Reference":
                s += "\t\t(property \"Reference\" %s (at %s %s %d) %s)\n" % (q(v), f(rx), f(ry), fa, eff(rj, hide=is_pwr))
            elif k == "Value":
                s += "\t\t(property \"Value\" %s (at %s %s %d) %s)\n" % (q(v), f(vx), f(vy), fa, eff(vj))
            else:
                show = k in pt.show_fields
                s += "\t\t(property %s %s (at %s %s 0) %s)\n" % (
                    q(k), q(v), f(vx), f(vy + 2.54), eff(vj, hide=not show))
        for n in pt.pin_data:
            s += "\t\t(pin %s (uuid %s))\n" % (q(n), q(uid(self.key, "pin", pt.ref, n)))
        s += "\t\t(instances (project %s (path %s (reference %s) (unit 1))))\n\t)" % (
            q(PROJECT), q(self.path), q(pt.ref))
        return s


def sheet_symbol(root, child, x, y, w, h, pins, page, title_extra=""):
    """pins: list of (name, side, ypos, type)."""
    su = uid("sheetsym", child.key)
    child.path = "/%s/%s" % (ROOT_UUID, su)
    s = "\t(sheet (at %s %s) (size %s %s) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (fields_autoplaced yes)\n" % (
        f(x), f(y), f(w), f(h))
    s += "\t\t(stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000)) (uuid %s)\n" % q(su)
    s += "\t\t(property \"Sheetname\" %s (at %s %s 0) %s)\n" % (q(child.key), f(x), f(y - 0.7116), eff("left bottom"))
    s += "\t\t(property \"Sheetfile\" %s (at %s %s 0) %s)\n" % (q(child.filename), f(x), f(y + h + 0.5884), eff("left top"))
    for name, side, py, typ in pins:
        if side == "right":
            s += "\t\t(pin %s %s (at %s %s 0) (uuid %s) %s)\n" % (q(name), typ, f(x + w), f(py), q(uid("sp", child.key, name)), eff("right"))
        else:
            s += "\t\t(pin %s %s (at %s %s 180) (uuid %s) %s)\n" % (q(name), typ, f(x), f(py), q(uid("sp", child.key, name)), eff("left"))
    s += "\t\t(instances (project %s (path %s (page %s))))\n\t)" % (q(PROJECT), q("/" + ROOT_UUID), q(page))
    root.sheets.append(s)
    if title_extra:
        root.text(title_extra, x + 1.27, y + 2.54, size=1.27)


# =============================================================================
FP_C0603 = "Capacitor_SMD:C_0603_1608Metric"
FP_C1206 = "Capacitor_SMD:C_1206_3216Metric"
FP_R0603 = "Resistor_SMD:R_0603_1608Metric"
FP_TP = "TestPoint:TestPoint_Pad_D1.5mm"
FP_XH2 = "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical"
FP_GH6 = "Connector_JST:JST_GH_BM06B-GHS-TBT_1x06-1MP_P1.25mm_Vertical"
FP_JP = "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm"
FP_MMC = "CubeSat_Mag:MEMSIC_LGA-16_3x3mm_P0.5mm"


def cap(sh, ref, val, x, rail_y, spec, fp=None, note=None):
    """Vertical ceramic capacitor hanging below a horizontal wire at rail_y."""
    cy = rail_y + 6.35
    fp = fp or (FP_C1206 if spec.endswith("1206") else FP_C0603)
    c = sh.part("Device", "C", ref, val, x, cy, fp=fp,
                fields={"Spec": spec, "Datasheet": "", "Description": "Ceramic capacitor, X7R/X5R"})
    sh.wire((x, rail_y), c.p(1))
    sh.gnd(*c.p(2))
    if note:
        sh.text(note, x - 5.08, cy + 10.16, size=1.0)
    return c


def res(sh, ref, val, x, top_y, spec):
    """Vertical resistor whose pin 1 is wired up to top_y."""
    r = sh.part("Device", "R", ref, val, x, top_y + 6.35, fp=FP_R0603,
                fields={"Spec": spec, "Datasheet": "", "Description": "Thick-film chip resistor"})
    sh.wire((x, top_y), r.p(1))
    return r


def tp(sh, ref, net_desc, x, rail_y):
    y = rail_y - 5.08
    sh.wire((x, rail_y), (x, y))
    return sh.part("Connector", "TestPoint", ref, net_desc, x, y, fp=FP_TP,
                   ref_at=(x + 1.905, y - 4.445), val_at=(x + 1.905, y - 2.54),
                   ref_just="left", val_just="left",
                   fields={"Datasheet": "", "Spec": "1.5 mm round SMD test pad (no part to buy)"})


# =============================================================================
#  Sheet 01  POWER_INPUT
# =============================================================================
def build_power_input():
    sh = Sheet("POWER_INPUT", "01_POWER_INPUT.kicad_sch", "CubeSat Magnetometer - Sheet 01: POWER_INPUT", page="2")
    y = 60.96
    sh.rect(20.32, 43.18, 66.04, 78.74, "3.3 V INPUT CONNECTOR")
    j1 = sh.part("Connector_Generic", "Conn_01x02", "J1", "PWR_3V3_IN", 38.1, y, mirror=True, fp=FP_XH2,
                 ref_at=(38.1, y - 3.81), val_at=(38.1, y + 6.35),
                 fields={"Datasheet": "https://www.jst-mfg.com/product/pdf/eng/eXH.pdf",
                         "Description": "3.3 V power input: pin 1 = +3V3_IN, pin 2 = GND",
                         "Manufacturer": "JST", "MPN": "B2B-XH-A (header) / XHP-2 (housing)",
                         "Spec": "2-pin, 2.50 mm pitch, 3 A / 250 V AC/DC"})
    assert j1.p(1) == (43.18, y) and j1.p(2) == (43.18, 63.5), (j1.p(1), j1.p(2))
    sh.text("J1 Pin 1: +3V3_IN\nJ1 Pin 2: GND\nMates with PDU J5\n(SENSOR_3V3, Project 03)", 22.86, 68.58, size=1.0)
    sh.wire(j1.p(2), (50.8, 63.5), (50.8, 71.12))
    sh.gnd(50.8, 71.12)
    # +3V3_IN node
    xj = 60.96
    sh.wire(j1.p(1), (xj, y))
    sh.label("+3V3_IN", 45.72, y)
    # reverse-polarity P-MOSFET (drain = input, source = output, gate -> GND)
    sh.rect(68.58, 43.18, 101.6, 99.06, "REVERSE POLARITY")
    q1 = sh.part("Transistor_FET", "DMG2301L", "Q1", "DMG2301L", 83.82, y + 2.54, rot=90,
                 ref_at=(83.82, y - 6.35), val_at=(83.82, y - 3.81), ref_just="", val_just="",
                 fields={"Manufacturer": "Diodes Inc.", "MPN": "DMG2301L-7",
                         "Spec": "P-ch MOSFET -20 V, VGS +/-8 V, RDS(on) 150 mOhm max @ -2.5 V, SOT-23, Cu leadframe"})
    assert q1.p(3) == (78.74, y) and q1.p(2) == (88.9, y) and q1.p(1) == (83.82, round(y + 7.62, 4)), (
        q1.p(1), q1.p(2), q1.p(3))
    sh.wire((xj, y), q1.p(3))
    r1 = res(sh, "R1", "10k", 83.82, q1.p(1)[1], "10 kOhm 1% 0.1 W 0603")
    sh.gnd(*r1.p(2))
    # OBC power option through solder jumper JP1 (normally OPEN)
    sh.rect(20.32, 81.28, 66.04, 99.06, "OBC POWER OPTION")
    yj = 91.44
    sh.hlabel("+3V3_OBC", 25.4, yj, 180, "input")
    jp = sh.part("Jumper", "SolderJumper_2_Open", "JP1", "OPEN", 46.99, yj, fp=FP_JP,
                 ref_at=(46.99, yj - 3.81), val_at=(46.99, yj + 2.54), ref_just="", val_just="",
                 fields={"Spec": "2-pad solder jumper, default OPEN (no part to buy)"})
    assert jp.p(1) == (43.18, yj) and jp.p(2) == (50.8, yj), (jp.p(1), jp.p(2))
    sh.wire((25.4, yj), jp.p(1))
    sh.wire(jp.p(2), (xj, yj), (xj, y))
    # protected rail
    sh.rect(104.14, 43.18, 200.66, 99.06, "+3V3_SENSOR RAIL: BULK + DECOUPLING + TEST POINT")
    sh.wire(q1.p(2), (111.76, y), (132.08, y), (152.4, y), (165.1, y), (195.58, y))
    cap(sh, "C1", "10uF", 111.76, y, "10uF 10V X7R 1206", note="C1 bulk\n10uF 1206")
    cap(sh, "C2", "100nF", 132.08, y, "100nF 16V X7R 0603", note="C2 HF bypass\n100nF 0603")
    tp(sh, "TP1", "+3V3_SENSOR", 152.4, y)
    sh.pwr_flag(165.1, y)
    sh.label("+3V3_SENSOR", 170.18, y)
    sh.hlabel("+3V3_SENSOR", 195.58, y, 0, "output")
    # GND reference: power flag + test point
    sh.pwr_flag(177.8, 86.36)
    sh.wire((177.8, 86.36), (177.8, 88.9))
    sh.gnd(177.8, 88.9)
    tp(sh, "TP2", "GND", 190.5, 88.9)
    sh.gnd(190.5, 88.9)
    sh.text("PWR_FLAG on GND and +3V3_SENSOR: both are\nsupplied from off-board through passive parts\n(connector, Q1), which ERC cannot see.", 144.78, 68.58, size=1.0)
    sh.text(
        "DESIGN NOTES - POWER_INPUT\n"
        "1. J1 (JST XH 2-pin, 2.50 mm) is the normal 3.3 V input, e.g. from the PDU sensor output (Project 03, J5 SENSOR_3V3).\n"
        "2. JP1 (solder jumper, default OPEN) lets the board be powered from the OBC connector instead (J2 pin 1, +3V3_OBC).\n"
        "   Close JP1 ONLY if J1 is not used. Never feed J1 and J2 pin 1 at the same time (two supplies in parallel).\n"
        "3. Q1 Diodes DMG2301L P-MOSFET reverse-polarity protection: drain = input, source = output, gate to GND via R1.\n"
        "   Correct polarity: body diode conducts first, then VGS ~ -3.3 V turns Q1 fully on (RDS(on) <= 150 mOhm @ -2.5 V).\n"
        "   At the ~0.5-6 mA load the voltage drop is below 1 mV. Reversed input: VGS >= 0, Q1 stays off. VGS(max) = +/-8 V.\n"
        "4. MMC5983MA absolute maximum supply is 3.6 V (datasheet p.9). This board has NO over-voltage clamp that can hold\n"
        "   the rail below 3.6 V: the 3.3 V source (PDU LDO) must be regulated. See limitations in the documentation.\n"
        "5. C1 10 uF bulk + C2 100 nF at the input. X7R capacitance falls with DC bias: check the vendor DC-bias curve.\n"
        "6. Magnetic cleanliness: NO ferrite bead / inductor on this rail (ferromagnetic). Q1 has a copper leadframe (datasheet).",
        20.32, 106.68, size=1.27)
    return sh


# =============================================================================
#  Sheet 02  MAGNETOMETER
# =============================================================================
def build_magnetometer():
    sh = Sheet("MAGNETOMETER", "02_MAGNETOMETER.kicad_sch", "CubeSat Magnetometer - Sheet 02: MAGNETOMETER", page="3")
    ux, uy = 165.1, 101.6
    u = sh.part("CubeSat_Mag", "MMC5983MA", "U1", "MMC5983MA", ux, uy, fp=FP_MMC,
                ref_at=(ux - 12.7, uy - 19.05), val_at=(ux - 12.7, uy + 21.59), ref_just="left", val_just="left",
                fields={"Manufacturer": "MEMSIC", "MPN": "MMC5983MA",
                        "Datasheet": MMC_DS,
                        "Spec": "3-axis AMR, +/-8 G, 18-bit, VDD 2.8-3.6 V, I2C addr 0x30, LGA-16 3x3x1 mm"})
    P = {n: u.p(n) for n in u.pin_data}
    assert P["2"] == (149.86, 93.98) and P["13"] == (149.86, 99.06) and P["4"] == (149.86, 104.14) and P["10"] == (149.86, 109.22), P
    assert P["1"] == (180.34, 93.98) and P["16"] == (180.34, 99.06) and P["15"] == (180.34, 104.14) and P["5"] == (180.34, 109.22), P
    rail = 63.5
    sh.hlabel("+3V3_SENSOR", 25.4, rail, 180, "input")
    xv, xio = 137.16, 129.54
    sh.wire((25.4, rail), (99.06, rail), (114.3, rail), (xio, rail), (xv, rail))
    sh.label("+3V3_SENSOR", 30.48, rail)
    cap(sh, "C3", "1uF", 99.06, rail, "1uF 16V X7R 0603",
        note="C3: VDD (pin 2)\nplace at U1 pin 2")
    cap(sh, "C4", "100nF", 114.3, rail, "100nF 16V X7R 0603",
        note="C4: VDDIO (pin 13)\nplace at U1 pin 13")
    # VDD
    sh.wire((xv, rail), (xv, P["2"][1]), P["2"])
    # VDDIO + SPI_CS tied to VDDIO (I2C mode select, datasheet p.9/11)
    sh.wire((xio, rail), (xio, P["13"][1]), (xio, P["4"][1]))
    sh.wire((xio, P["13"][1]), P["13"])
    sh.wire((xio, P["4"][1]), P["4"])
    sh.text("SPI_CS tied to VDDIO\n= I2C mode", 118.11, 106.68, size=1.0)
    # CAP: 10 uF min. low-ESR for SET/RESET
    xc = 142.24
    sh.wire(P["10"], (xc, P["10"][1]))
    cap(sh, "C5", "22uF", xc, P["10"][1], "22uF 10V X5R 1206 low-ESR",
        fp=FP_C1206, note="")
    sh.text("C5: CAP (pin 10) SET/RESET\nreservoir, >= 10 uF effective\nlow-ESR, at U1 pin 10", 118.11, 127.0, size=1.0)
    # GND pins 9 and 11
    g9, g11 = P["9"], P["11"]
    yg = 121.92
    sh.wire(g9, (g9[0], yg), (ux, yg), (g11[0], yg))
    sh.wire(g11, (g11[0], yg))
    sh.wire((ux, yg), (ux, 124.46))
    sh.gnd(ux, 124.46)
    # digital outputs to the communication sheet
    xh = 205.74
    sh.wire(P["1"], (xh, P["1"][1]))
    sh.hlabel("I2C_SCL", xh, P["1"][1], 0, "input")
    sh.wire(P["16"], (xh, P["16"][1]))
    sh.hlabel("I2C_SDA", xh, P["16"][1], 0, "bidirectional")
    sh.wire(P["15"], (xh, P["15"][1]))
    sh.hlabel("MAG_INT", xh, P["15"][1], 0, "output")
    # unused pins: SPI_SDO (I2C mode) + NC pins -> no-connect flags
    sh.nc(*P["5"])
    for n in ("3", "6", "7", "8", "12", "14"):
        sh.nc(*P[n])
    sh.text("SPI_SDO unused in I2C mode\n(datasheet p.10 I2C diagram)", 185.42, 111.76, size=1.0)
    sh.text("Pins 3,6,7,8,12,14 = NC\n(datasheet p.9): left open", 172.72, 78.74, size=1.0)
    sh.rect(91.44, 50.8, 231.14, 137.16, "MMC5983MA 3-AXIS MAGNETOMETER (I2C, single 3.3 V supply)")
    sh.text(
        "DESIGN NOTES - MAGNETOMETER   (all pin data verified against MEMSIC MMC5983MA datasheet Rev A)\n"
        "Pin | Name        | Connection on this board\n"
        " 1  | SCL/SPI_SCK | I2C_SCL (2.7k pull-up, sheet 03)     2  | VDD   | +3V3_SENSOR, C3 1 uF\n"
        " 4  | SPI_CS      | tied to VDDIO -> I2C interface      13 | VDDIO | +3V3_SENSOR, C4 100 nF\n"
        " 16 | SDA/SPI_SDI | I2C_SDA (2.7k pull-up, sheet 03)    10 | CAP   | C5 to GND (SET/RESET reservoir)\n"
        " 15 | INT         | MAG_INT, active HIGH, hi-Z until enabled -> 100k pull-down on sheet 03\n"
        " 5  | SPI_SDO     | not used (I2C)    9, 11 | GND    3, 6, 7, 8, 12, 14 | NC, not connected\n"
        "Supply 2.8-3.6 V (abs. max 3.6 V). VDD and CAP are shorted inside the device (datasheet p.11).\n"
        "C5: MEMSIC asks for >= 10 uF low-ESR at CAP. 22 uF / 10 V 1206 is used so that >= 10 uF remains at 3.3 V DC bias.\n"
        "SET/RESET is done in software (Control register 0, 09H). The chip has NO reset or address pin (fixed address 0x30).\n"
        "Sensing axes (datasheet p.20, after SET): +X toward the pins 5-8 side, +Y toward the pins 9-12 side, Z into the board.",
        20.32, 142.24, size=1.27)
    return sh


# =============================================================================
#  Sheet 03  COMMUNICATION_INTERFACE
# =============================================================================
def build_comm():
    sh = Sheet("COMMUNICATION_INTERFACE", "03_COMMUNICATION_INTERFACE.kicad_sch",
               "CubeSat Magnetometer - Sheet 03: COMMUNICATION_INTERFACE", page="4")
    rail = 63.5
    ys, yd, yi = 88.9, 101.6, 114.3
    sh.hlabel("+3V3_SENSOR", 25.4, rail, 180, "input")
    sh.wire((25.4, rail), (76.2, rail), (91.44, rail))
    sh.label("+3V3_SENSOR", 30.48, rail)
    r2 = res(sh, "R2", "2.7k", 76.2, rail, "2.7 kOhm 1% 0.1 W 0603 (I2C pull-up)")
    r3 = res(sh, "R3", "2.7k", 91.44, rail, "2.7 kOhm 1% 0.1 W 0603 (I2C pull-up)")
    sh.wire(r2.p(2), (76.2, ys))
    sh.wire(r3.p(2), (91.44, yd))
    xt = 132.08
    sh.hlabel("I2C_SCL", 25.4, ys, 180, "bidirectional")
    sh.wire((25.4, ys), (76.2, ys), (xt, ys))
    sh.hlabel("I2C_SDA", 25.4, yd, 180, "bidirectional")
    sh.wire((25.4, yd), (91.44, yd), (xt, yd))
    sh.hlabel("MAG_INT", 25.4, yi, 180, "bidirectional")
    sh.wire((25.4, yi), (106.68, yi), (xt, yi))
    r4 = res(sh, "R4", "100k", 106.68, yi, "100 kOhm 1% 0.1 W 0603 (INT pull-down)")
    sh.gnd(*r4.p(2))
    sh.label("I2C_SCL", 40.64, ys)
    sh.label("I2C_SDA", 40.64, yd)
    sh.label("MAG_INT", 40.64, yi)
    tp(sh, "TP3", "I2C_SCL", xt, ys)
    tp(sh, "TP4", "I2C_SDA", xt, yd)
    tp(sh, "TP5", "MAG_INT", xt, yi)
    sh.text("R2: SCL pull-up", 78.74, 76.2, size=1.0)
    sh.text("R3: SDA pull-up", 93.98, 76.2, size=1.0)
    sh.text("R4: INT pull-down\n(INT is hi-Z until enabled)", 116.84, 120.65, size=1.0)
    sh.rect(20.32, 50.8, 152.4, 134.62, "I2C BUS PULL-UPS, INTERRUPT BIAS, TEST POINTS")
    sh.text(
        "DESIGN NOTES - COMMUNICATION_INTERFACE  (I2C fast mode, 400 kHz, 7-bit address 0x30 = 0110000b)\n"
        "1. I2C lines are open-drain: they need one pull-up each. MEMSIC Rp guide: 2.7k for a bus < 10 cm (datasheet p.12).\n"
        "   Rmin = (3.3 V - 0.4 V) / 3 mA = 967 Ohm.  Rmax = tr / (0.8473 x Cb) = 300 ns / (0.8473 x 100 pF) = 3.54 kOhm.\n"
        "   2.7k: tr = 0.8473 x 2.7k x 100 pF = 229 ns < 300 ns,  sink current 3.3 V / 2.7k = 1.22 mA < 3 mA.  -> OK\n"
        "   If the OBC already has pull-ups, the parallel value must stay >= 967 Ohm (e.g. 2.7k || 2.7k = 1.35k is still OK).\n"
        "   Cb (100 pF) is an estimate: sensor + PCB + ESD 1.5 pF/line + < 20 cm harness. Measure tr on the real harness.\n"
        "2. MAG_INT: INT is active HIGH and stays hi-Z until INT_meas_done_en is set (datasheet p.11/15).\n"
        "   R4 100k holds it LOW so the OBC never reads a floating line. Load when high: 3.3 V / 100k = 33 uA.\n"
        "3. No reset or control line is needed: the MMC5983MA has no reset pin; use SW_RST (Control register 1, 0AH).\n"
        "4. SPI (10 MHz) is NOT implemented in v1.0: it would need SPI_CS driven by the OBC instead of tied high, SPI_SDO routed,\n"
        "   and two more connector pins. Kept out on purpose to keep the first version simple.",
        20.32, 142.24, size=1.27)
    return sh


# =============================================================================
#  Sheet 04  OBC_INTERFACE
# =============================================================================
def build_obc():
    sh = Sheet("OBC_INTERFACE", "04_OBC_INTERFACE.kicad_sch", "CubeSat Magnetometer - Sheet 04: OBC_INTERFACE", page="5")
    jx, jy = 213.36, 88.9
    j2 = sh.part("Connector_Generic_MountingPin", "Conn_01x06_MountingPin", "J2", "OBC_IF", jx, jy, fp=FP_GH6,
                 ref_at=(jx, jy - 10.16), val_at=(jx, jy - 7.62), ref_just="", val_just="",
                 fields={"Datasheet": "https://www.jst-mfg.com/product/pdf/eng/eGH.pdf",
                         "Description": "OBC interface: 1 +3V3_OBC, 2 I2C_SCL, 3 GND, 4 I2C_SDA, 5 MAG_INT, 6 GND",
                         "Manufacturer": "JST", "MPN": "BM06B-GHS-TBT (header) / GHR-06V-S (housing)",
                         "Spec": "6-pin GH, 1.25 mm pitch, locking, 1 A / 50 V, -40..+105 C"})
    P = {n: j2.p(n) for n in j2.pin_data}
    assert P["1"] == (208.28, 83.82) and P["6"] == (208.28, 96.52) and P["MP"] == (213.36, 101.6), P
    xl, xg = 190.5, 198.12
    for n, net, shape in (("1", "+3V3_OBC", "output"), ("2", "I2C_SCL", "bidirectional"),
                          ("4", "I2C_SDA", "bidirectional"), ("5", "MAG_INT", "bidirectional")):
        sh.wire(P[n], (xl, P[n][1]))
        sh.hlabel(net, xl, P[n][1], 180, shape)
    for n in ("3", "6"):
        sh.wire(P[n], (xg, P[n][1]))
        sh.gnd(xg, P[n][1], rot=270)
    sh.nc(*P["MP"])
    sh.text("J2 OBC CONNECTOR (JST GH 6-pin, 1.25 mm)\n"
            "Pin 1  +3V3_OBC  (only used if JP1 closed)\n"
            "Pin 2  I2C_SCL\n"
            "Pin 3  GND\n"
            "Pin 4  I2C_SDA\n"
            "Pin 5  MAG_INT  (active high)\n"
            "Pin 6  GND\n"
            "MP     mechanical solder tabs, no net", 218.44, 104.14, size=1.0)
    sh.rect(182.88, 68.58, 279.4, 134.62, "OBC CONNECTOR")
    # ESD protection D1 TPD3E001 (IO1 SCL, IO2 SDA, IO3 INT)
    dx, dy = 106.68, 91.44
    d1 = sh.part("Power_Protection", "TPD3E001DRLR", "D1", "TPD3E001DRLR", dx, dy,
                 ref_at=(dx, dy - 7.62), val_at=(dx, dy - 5.08), ref_just="", val_just="",
                 fields={"Manufacturer": "Texas Instruments", "MPN": "TPD3E001DRLR",
                         "Spec": "3-ch ESD array, IEC 61000-4-2 +/-8 kV contact, 1.5 pF/ch, VCC 0.9-5.5 V, SOT-5X3 (DRL)"})
    D = {n: d1.p(n) for n in d1.pin_data}
    assert D["1"] == (116.84, 88.9) and D["2"] == (116.84, 91.44) and D["4"] == (116.84, 93.98), D
    assert D["5"] == (96.52, 91.44) and D["3"] == (106.68, 99.06), D
    for n, net in (("1", "I2C_SCL"), ("2", "I2C_SDA"), ("4", "MAG_INT")):
        sh.label(net, D[n][0], D[n][1])   # label anchored on the pin end
    sh.gnd(*D["3"])
    yv = D["5"][1]
    sh.hlabel("+3V3_SENSOR", 55.88, yv, 180, "input")
    sh.wire((55.88, yv), (81.28, yv), D["5"])
    sh.label("+3V3_SENSOR", 58.42, yv)
    cap(sh, "C6", "100nF", 81.28, yv, "100nF 16V X7R 0603", note="C6: D1 VCC bypass\n(TPD3E001 datasheet)")
    sh.text("D1 pin 1 IO1 = I2C_SCL\nD1 pin 2 IO2 = I2C_SDA\nD1 pin 4 IO3 = MAG_INT\nD1 pin 5 VCC, pin 3 GND", 121.92, 99.06, size=1.0)
    sh.rect(50.8, 68.58, 167.64, 134.62, "ESD PROTECTION OF EXTERNAL LINES (optional part, place close to J2)")
    sh.text(
        "DESIGN NOTES - OBC_INTERFACE\n"
        "1. J2 JST GH BM06B-GHS-TBT: 6 pins, 1.25 mm pitch, positive lock (survives launch vibration better than a friction fit).\n"
        "   Rated 1 A / 50 V, -40..+105 C (JST GH datasheet). GND on pins 3 and 6 gives each I2C wire a return next to it.\n"
        "2. Pin 1 +3V3_OBC is NOT connected to the sensor rail unless JP1 (sheet 01) is closed. Default: board powered from J1.\n"
        "3. D1 TI TPD3E001DRLR ESD array (pinout DRL: 1 IO1, 2 IO2, 3 GND, 4 IO3, 5 VCC; TI datasheet SLLS683F p.3).\n"
        "   1.5 pF per line adds little load to the 400 kHz bus. VCC bypassed with C6 100 nF as the datasheet requires.\n"
        "   D1 is optional: it can be left unfitted (DNP) on a bench prototype without changing anything else.\n"
        "4. Pin assignment must match the OBC harness. Check pin 1 orientation (JST 'No. 1 circuit') before the first power-up.",
        20.32, 142.24, size=1.27)
    return sh


# =============================================================================
#  ROOT
# =============================================================================
def build_root(subs):
    root = Sheet("root", PROJECT + ".kicad_sch", "CubeSat Magnetometer - Sheet 00: ROOT / System architecture",
                 paper="A3", page="1")
    pi, mg, cm, ob = subs
    w, h = 50.8, 38.1
    # sheet symbols
    sheet_symbol(root, pi, 38.1, 101.6, w, h, [("+3V3_SENSOR", "right", 121.92, "output"),
                                               ("+3V3_OBC", "right", 129.54, "input")], "2",
                 "Sheet 01\nJ1 3.3 V input (JST XH)\nQ1 reverse polarity\nJP1 OBC power option\nC1/C2, TP1/TP2")
    sheet_symbol(root, mg, 165.1, 58.42, w, h, [("+3V3_SENSOR", "left", 81.28, "input"),
                                                ("I2C_SCL", "right", 78.74, "output"),
                                                ("I2C_SDA", "right", 83.82, "bidirectional"),
                                                ("MAG_INT", "right", 88.9, "output")], "3",
                 "Sheet 02\nU1 MMC5983MA\nC3 VDD, C4 VDDIO\nC5 CAP (SET/RESET)")
    sheet_symbol(root, cm, 165.1, 132.08, w, h, [("+3V3_SENSOR", "left", 154.94, "input"),
                                                 ("I2C_SCL", "right", 152.4, "bidirectional"),
                                                 ("I2C_SDA", "right", 157.48, "bidirectional"),
                                                 ("MAG_INT", "right", 162.56, "bidirectional")], "4",
                 "Sheet 03\nR2/R3 2.7k I2C pull-ups\nR4 100k INT pull-down\nTP3-TP5")
    sheet_symbol(root, ob, 292.1, 101.6, w, h, [("+3V3_SENSOR", "left", 116.84, "input"),
                                                ("I2C_SCL", "left", 121.92, "bidirectional"),
                                                ("I2C_SDA", "left", 127.0, "bidirectional"),
                                                ("MAG_INT", "left", 132.08, "bidirectional"),
                                                ("+3V3_OBC", "left", 137.16, "output")], "5",
                 "Sheet 04\nJ2 OBC connector (JST GH 6)\nD1 TPD3E001 ESD\nC6")
    # +3V3_SENSOR distribution drawn as wires
    xb = 127.0
    root.wire((88.9, 121.92), (xb, 121.92))
    root.wire((xb, 81.28), (xb, 121.92), (xb, 154.94))
    root.wire((xb, 81.28), (165.1, 81.28))
    root.wire((xb, 154.94), (165.1, 154.94))
    root.label("+3V3_SENSOR", 91.44, 121.92)
    root.wire((xb, 154.94), (xb, 175.26), (264.16, 175.26), (264.16, 116.84), (292.1, 116.84))
    # +3V3_OBC from J2 back to the power sheet
    root.wire((88.9, 129.54), (101.6, 129.54), (101.6, 187.96), (276.86, 187.96), (276.86, 137.16), (292.1, 137.16))
    root.label("+3V3_OBC", 104.14, 187.96)
    # signals: labels at the free end of short stubs
    for name, y in (("I2C_SCL", 78.74), ("I2C_SDA", 83.82), ("MAG_INT", 88.9),
                    ("I2C_SCL", 152.4), ("I2C_SDA", 157.48), ("MAG_INT", 162.56)):
        root.wire((215.9, y), (228.6, y))
        root.label(name, 228.6, y)
    for name, y in (("I2C_SCL", 121.92), ("I2C_SDA", 127.0), ("MAG_INT", 132.08)):
        root.wire((279.4, y), (292.1, y))
        root.label(name, 279.4, y, 180)
    root.text("CUBESAT 3-AXIS MAGNETOMETER INTERFACE BOARD (ADCS) - v1.0", 15.24, 25.4, size=3.0, bold=True)
    root.text("Educational Earth-observation CubeSat ADCS sensor board. NOT a flight-qualified design. PCB layout not started.\n"
              "Signal flow: 3.3 V in (J1) -> reverse-polarity FET -> +3V3_SENSOR -> MEMSIC MMC5983MA (I2C mode)\n"
              "-> I2C pull-ups + INT pull-down -> ESD array -> OBC connector J2 (3V3 / SCL / SDA / INT / GND).\n"
              "GND is one common net on every sheet (global power symbol). Nets between sheets use hierarchical pins.",
              15.24, 33.02, size=1.5)
    root.text("NET SUMMARY\n"
              "+3V3_IN      J1 pin 1, before Q1 (sheet 01, local)\n"
              "+3V3_OBC     J2 pin 1 -> JP1 (open by default)\n"
              "+3V3_SENSOR  after Q1: sensor, pull-ups, ESD VCC\n"
              "I2C_SCL      U1 pin 1  <-> J2 pin 2\n"
              "I2C_SDA      U1 pin 16 <-> J2 pin 4\n"
              "MAG_INT      U1 pin 15 ->  J2 pin 5 (active high)\n"
              "GND          common return, J1 pin 2, J2 pins 3/6",
              15.24, 203.2, size=1.5)
    root.text("WHY MAGNETOMETER PLACEMENT MATTERS (spacecraft)\n"
              "The ADCS uses the magnetometer to measure the Earth's field (~0.2-0.5 G in LEO) for\n"
              "attitude determination and for magnetorquer control (B-dot detumbling). Any field made by\n"
              "the spacecraft itself adds directly to that reading as an error:\n"
              " - DC currents in nearby traces/harness loops (B = 20 mG at 1 cm from a 0.1 A wire),\n"
              " - magnetorquers, reaction-wheel motors, relays, speakers, inductors of DC/DC converters,\n"
              " - magnetised materials: steel screws, Ni-plated connectors, battery cans, nickel MLCC barriers.\n"
              "So: mount the board far from torquers/batteries/power converters (or on a boom), keep supply\n"
              "and return currents paired, no high-current trace under or opposite U1, non-magnetic hardware,\n"
              "and switch magnetorquers OFF while sampling. Calibrate the residual offset on the ground.",
              160.02, 203.2, size=1.5)
    return root


def write_project(out):
    pro = {
        "board": {"design_settings": {}},
        "boards": [],
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "meta": {"filename": PROJECT + ".kicad_pro", "version": 3},
        "net_settings": {"classes": [{"name": "Default", "clearance": 0.2, "track_width": 0.25,
                                      "via_diameter": 0.6, "via_drill": 0.3, "wire_width": 6,
                                      "bus_width": 12, "line_style": 0, "schematic_color": "rgba(0, 0, 0, 0.000)",
                                      "pcb_color": "rgba(0, 0, 0, 0.000)", "diff_pair_gap": 0.25,
                                      "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2,
                                      "microvia_diameter": 0.3, "microvia_drill": 0.1, "priority": 2147483647}],
                         "meta": {"version": 4}},
        "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[ROOT_UUID, "Root"]] + [[uid("sheetsym", k), k] for k in
                                            ("POWER_INPUT", "MAGNETOMETER", "COMMUNICATION_INTERFACE", "OBC_INTERFACE")],
        "text_variables": {},
    }
    with open(os.path.join(out, PROJECT + ".kicad_pro"), "w", encoding="utf-8") as fh:
        json.dump(pro, fh, indent=2)
    with open(os.path.join(out, "sym-lib-table"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "CubeSat_Mag")(type "KiCad")'
                 '(uri "${KIPRJMOD}/../01_Libraries/CubeSat_Mag.kicad_sym")(options "")'
                 '(descr "Project library: MEMSIC MMC5983MA (built from MEMSIC datasheet Rev A)"))\n)\n')
    with open(os.path.join(out, "fp-lib-table"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "CubeSat_Mag")(type "KiCad")'
                 '(uri "${KIPRJMOD}/../01_Libraries/CubeSat_Mag.pretty")(options "")'
                 '(descr "Project footprints: MEMSIC LGA-16 3x3 mm (land pattern per MEMSIC datasheet p.20)"))\n)\n')


def main(root_dir):
    K.CUSTOM_LIBS["CubeSat_Mag"] = os.path.join(root_dir, "01_Libraries", "CubeSat_Mag.kicad_sym")
    out = os.path.join(root_dir, "00_Project")
    subs = [build_power_input(), build_magnetometer(), build_comm(), build_obc()]
    root = build_root(subs)
    comments = {"root": ("Sheet 00 ROOT - system architecture",
                         "+3V3_SENSOR | I2C_SCL | I2C_SDA | MAG_INT | common GND")}
    for sh in subs + [root]:
        cm = comments.get(sh.key, ("Hierarchical sheet " + sh.key, "Parent: ROOT (" + PROJECT + ".kicad_sch)"))
        with open(os.path.join(out, sh.filename), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(sh.render(cm))
        print("wrote", sh.filename, len(sh.parts), "symbols,", len(sh.wires), "wires")
    write_project(out)


if __name__ == "__main__":
    main(sys.argv[1])
