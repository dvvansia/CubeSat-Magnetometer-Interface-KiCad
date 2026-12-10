"""Render every page of the exported schematic PDF to PNG (05_Results/screenshots)."""
import os, sys, pymupdf
root = sys.argv[1]
names = ["00_ROOT", "01_POWER_INPUT", "02_MAGNETOMETER", "03_COMMUNICATION_INTERFACE", "04_OBC_INTERFACE"]
d = pymupdf.open(os.path.join(root, "04_Exports", "CubeSat_Magnetometer_Schematic.pdf"))
for i, p in enumerate(d):
    out = os.path.join(root, "05_Results", "screenshots", names[i] + "_schematic.png")
    p.get_pixmap(dpi=160).save(out)
    print(out)
