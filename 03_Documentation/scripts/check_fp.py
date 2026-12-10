"""Symbol-to-footprint check: every symbol pin number must exist as a footprint pad and vice versa."""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import kisexpr as K
FPDIR = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
root = sys.argv[1]
libs = {"CubeSat_Mag": os.path.join(root, "01_Libraries", "CubeSat_Mag.pretty")}
t = K.parse(open(os.path.join(root, "04_Exports", "CubeSat_Magnetometer.net"), encoding="utf-8").read())
pins = {}
for n in K.find(K.find1(t, "nets"), "net"):
    for x in K.find(n, "node"):
        pins.setdefault(K.find1(x, "ref")[1], set()).add(K.find1(x, "pin")[1])
ok = True
for c in K.find(K.find1(t, "components"), "comp"):
    ref, fp = K.find1(c, "ref")[1], K.find1(c, "footprint")[1]
    lib, name = fp.split(":")
    path = os.path.join(libs.get(lib, os.path.join(FPDIR, lib + ".pretty")), name + ".kicad_mod")
    pads = set(re.findall(r'\(pad "([^"]*)"', open(path, encoding="utf-8").read())) - {""}
    res = "OK" if pads == pins[ref] else "MISMATCH"
    ok &= res == "OK"
    print("%-4s %-62s symbol pins %-28s pads %-28s %s" % (ref, fp, ",".join(sorted(pins[ref], key=lambda s: (len(s), s))),
          ",".join(sorted(pads, key=lambda s: (len(s), s))), res))
print("ALL OK" if ok else "PROBLEMS FOUND")
