# CubeSat 3-Axis Magnetometer Interface Board - Design Report (v1.0)

Project 04 | KiCad 9.0.7 | 2026-12-10 | Educational design, **not flight qualified** | PCB layout not started

## 1. Purpose

A small sensor board for the Attitude Determination and Control System (ADCS) of an Earth-observation CubeSat.
It measures the magnetic field along X, Y and Z with a MEMSIC MMC5983MA and hands the data to the onboard
computer (OBC) over I2C, plus a data-ready interrupt line. It shows the full path of a spacecraft sensor:
power in, protection, sensor, bus interface, connector to the OBC.

## 2. System architecture

![System architecture](System_Architecture.png)

| Sheet | File | Contents |
|---|---|---|
| 00 ROOT | `CubeSat_Magnetometer.kicad_sch` | Block diagram of the 4 sheets, net summary, placement note |
| 01 POWER_INPUT | `01_POWER_INPUT.kicad_sch` | J1 3.3 V input, Q1 reverse-polarity FET, JP1 OBC power option, C1/C2, TP1/TP2 |
| 02 MAGNETOMETER | `02_MAGNETOMETER.kicad_sch` | U1 MMC5983MA, C3 (VDD), C4 (VDDIO), C5 (CAP, SET/RESET) |
| 03 COMMUNICATION_INTERFACE | `03_COMMUNICATION_INTERFACE.kicad_sch` | R2/R3 I2C pull-ups, R4 INT pull-down, TP3-TP5 |
| 04 OBC_INTERFACE | `04_OBC_INTERFACE.kicad_sch` | J2 OBC connector, D1 ESD array, C6 |

Nets between sheets (hierarchical pins): `+3V3_SENSOR`, `+3V3_OBC`, `I2C_SCL`, `I2C_SDA`, `MAG_INT`. `GND` is one
global net (power symbol) on every sheet.

## 3. Sensor verification (MEMSIC MMC5983MA datasheet Rev A, formal release 4/3/2019)

Every requirement in the brief was checked against the official datasheet (`02_Datasheets/MEMSIC_MMC5983MA_RevA.pdf`):

| Requirement in the brief | Datasheet | Result |
|---|---|---|
| 3-axis measurement | p.1 "3-axis magnetic sensor" | Confirmed |
| 18-bit | p.1 "18bits operation", p.2 output resolution 18 bits, 16384 counts/G | Confirmed |
| +/-8 G | p.1 "+/-8G FSR", p.2 field range 8 G | Confirmed |
| Supply 2.8-3.6 V | p.2 VDD and VDDIO 2.8 / 3.0 / 3.6 V | Confirmed. **Absolute maximum is also 3.6 V** (p.9) |
| I2C | p.1, p.3: fast mode up to 400 kHz, 7-bit address 0110000b = 0x30 (p.9, p.17) | Confirmed |
| SPI | p.1, p.4: up to 10 MHz, 3-wire mode available | Confirmed (not used in v1.0) |
| Data-ready interrupt | p.1, p.11: INT pin, active HIGH, hi-Z until enabled | Confirmed |
| Temperature sensor | p.1, p.14: Tout register 07H, ~0.8 C/LSB, -75..125 C | Confirmed |

Other datasheet facts used in the design: CAP needs >= 10 uF low-ESR close to the pin (p.11); VDD and CAP are shorted
inside the device (p.11); SPI_CS must be tied to VDDIO for I2C (p.9, p.11); recommended pull-up 2.7 k for a bus
under 10 cm (p.12); single-supply I2C reference circuit with 1 uF on VDD and 10 uF on CAP (p.10).

## 4. Pin configuration table (U1, LGA-16, verified on datasheet p.9 and p.20)

| Pin | Name | Type | Connection on this board |
|---|---|---|---|
| 1 | SCL/SPI_SCK | I | I2C_SCL, R2 2.7 k pull-up, TP3, D1 IO1, J2 pin 2 |
| 2 | VDD | P | +3V3_SENSOR, C3 1 uF |
| 3 | NC | - | not connected (no-connect flag) |
| 4 | SPI_CS | I | tied to VDDIO (+3V3_SENSOR) to select I2C |
| 5 | SPI_SDO | O | not used in I2C mode (no-connect flag) |
| 6, 7, 8 | NC | - | not connected |
| 9 | GND | P | GND |
| 10 | CAP | P | C5 22 uF to GND (SET/RESET reservoir) |
| 11 | GND | P | GND |
| 12 | NC | - | not connected |
| 13 | VDDIO | P | +3V3_SENSOR, C4 100 nF |
| 14 | NC | - | not connected |
| 15 | INT | O | MAG_INT, R4 100 k pull-down, TP5, D1 IO3, J2 pin 5 |
| 16 | SDA/SPI_SDI | I/O | I2C_SDA, R3 2.7 k pull-up, TP4, D1 IO2, J2 pin 4 |

### Custom symbol and footprint (stored in `01_Libraries`)

KiCad 9 has no MMC5983MA symbol or footprint (only MMC5883MA / MMC5633NJL in `Sensor_Magnetic`), so both were built
from the datasheet by `03_Documentation/scripts/gen_lib.py`:

- Symbol `CubeSat_Mag:MMC5983MA`: 16 pins with the datasheet numbers; NC pins typed "no_connect".
- Footprint `CubeSat_Mag:MEMSIC_LGA-16_3x3mm_P0.5mm`, from the **LAND PATTERN on page 20**:
  pads 0.30 x 0.45 mm (side pads rotated 0.45 x 0.30 mm), pitch 0.50 mm, pad centre-to-centre across the body
  2.55 mm (pad centres at +/-1.275 mm), body 3.0 x 3.0 x 1.0 mm, courtyard 3.5 x 3.5 mm.
- **Pin 1 is at the TOP-RIGHT corner** of the top view, with 1-4 running right to left along the top edge. That is why
  KiCad's generic `LGA-16_3x3mm_P0.5mm` (pin 1 top-left) was **not** used: it would rotate the whole pinout.
  The silkscreen dot and the chamfer on the fab outline are at the top-right.
- The generator asserts the 2.55 mm span, the 0.5 mm pitch and the pin-1 position.

Sensing axes (page 20, after a SET): +X toward the pins 5-8 side, +Y toward the pins 9-12 side, Z into the board
(drawn as "into the page"). As drawn, this set of axes is left-handed, so treat it as the *polarity* MEMSIC indicates
and confirm each axis sign with a known field (Helmholtz coil or Earth field + compass) before writing the
sensor-to-body rotation in flight software.

## 5. Component selection and BOM

Full BOM: `04_Exports/CubeSat_Magnetometer_BOM.csv` (generated by kicad-cli from the schematic).

| Ref | Value | Part / spec | Footprint | Why |
|---|---|---|---|---|
| U1 | MMC5983MA | MEMSIC, LGA-16 3x3x1 mm | custom LGA-16 | Required sensor |
| Q1 | DMG2301L | Diodes Inc. P-MOSFET, -20 V, VGS +/-8 V, 150 mOhm max @ -2.5 V, Cu leadframe | SOT-23 | Reverse-polarity protection with negligible drop at 3.3 V |
| D1 | TPD3E001DRLR | TI 3-ch ESD, +/-8 kV contact (IEC 61000-4-2), 1.5 pF/ch, VCC 0.9-5.5 V | SOT-553 (DRL) | ESD on SCL/SDA/INT at the external connector (optional) |
| J1 | B2B-XH-A | JST XH 2-pin, 2.50 mm, 3 A | JST_XH vertical | 3.3 V input, same family as the PDU outputs (Project 03) |
| J2 | BM06B-GHS-TBT | JST GH 6-pin, 1.25 mm, locking, 1 A / 50 V, -40..+105 C | JST_GH vertical | OBC link; positive lock for launch vibration |
| JP1 | OPEN | 2-pad solder jumper | SolderJumper-2 | Optional power from the OBC connector |
| C1 | 10 uF | 10 V X7R 1206 | 1206 | Input bulk |
| C2, C4, C6 | 100 nF | 16 V X7R 0603 | 0603 | HF bypass (input, VDDIO, ESD VCC) |
| C3 | 1 uF | 16 V X7R 0603 | 0603 | VDD bypass per MEMSIC reference circuit |
| C5 | 22 uF | 10 V X5R 1206 low-ESR | 1206 | CAP: >= 10 uF *effective* at 3.3 V DC bias |
| R1 | 10 k | 1 % 0603 | 0603 | Q1 gate to GND |
| R2, R3 | 2.7 k | 1 % 0603 | 0603 | I2C pull-ups |
| R4 | 100 k | 1 % 0603 | 0603 | Holds MAG_INT low while INT is hi-Z |
| TP1-TP5 | - | 1.5 mm SMD pads | TestPoint_Pad_D1.5mm | +3V3_SENSOR, GND, SCL, SDA, INT |

21 placed references; 15 parts to buy (JP1 and the 5 test points are copper only).

Package checks: JST XH pitch 2.50 mm and JST GH pitch 1.25 mm confirmed in the JST datasheets; DMG2301L SOT-23
pinout (1 G, 2 S, 3 D) matches the KiCad symbol; TPD3E001 DRL pinout (1 IO1, 2 IO2, 3 GND, 4 IO3, 5 VCC) matches the
KiCad symbol and the SOT-553 footprint. A script (`check_fp.py`) confirms that every symbol pin number exists as a
pad in its footprint and vice versa: all 21 parts pass (`05_Results/symbol_footprint_check.txt`).

## 6. I2C communication explanation

- I2C uses two open-drain wires: SCL (clock, driven by the OBC as master) and SDA (data, both directions).
  Devices only pull a line LOW; the pull-up resistors make it HIGH. Every byte is followed by an ACK bit.
- The MMC5983MA is a slave at the fixed 7-bit address **0x30** (write byte 0x60, read byte 0x61). It has no address
  pin, so only one MMC5983MA can sit on one bus.
- Typical measurement (datasheet p.17): write 0x01 to Control register 0 (09H) to start a measurement (TM_M), wait
  until Status (08H) bit 0 is 1 **or** MAG_INT goes high, then read 7 bytes from 00H: X[17:10], X[9:2], Y.., Z..,
  and 06H with the two lowest bits of each axis for 18-bit data. Output is unsigned, null field = 131072 counts,
  16384 counts/G.
- MAG_INT: set INT_meas_done_en in Control register 0 and the pin goes HIGH when a measurement is done. Writing 1 to
  the Meas_M_Done bit clears it. With R4 the OBC sees a clean LOW when the interrupt is not in use.
- SET/RESET (Control 0 bits 3/4, or Auto_SR_en) removes the bridge offset: measure after SET (+H + offset) and after
  RESET (-H + offset), subtract and divide by 2. This needs the CAP reservoir C5.

### Pull-up calculation

| Quantity | Value |
|---|---|
| R min = (VDD - VOL) / IOL = (3.3 - 0.4) V / 3 mA | 967 Ohm |
| R max = tr / (0.8473 x Cb) = 300 ns / (0.8473 x 100 pF) | 3.54 kOhm |
| Chosen | **2.7 kOhm** (MEMSIC recommendation for < 10 cm) |
| Rise time with 2.7 k, 100 pF | 229 ns (< 300 ns fast-mode limit) |
| Sink current when LOW | 1.22 mA (< 3 mA) |

Cb = 100 pF is an estimate (sensor, PCB, 1.5 pF ESD per line, a short harness). If the OBC also has pull-ups the
parallel value must stay above 967 Ohm (2.7 k || 2.7 k = 1.35 k is fine). Measure the rise time on the real harness.

### OBC connector J2 (JST GH 6-pin)

| Pin | Net | Direction (board view) |
|---|---|---|
| 1 | +3V3_OBC | power in, only used if JP1 is closed |
| 2 | I2C_SCL | input (OBC drives) |
| 3 | GND | return |
| 4 | I2C_SDA | bidirectional |
| 5 | MAG_INT | output, active high |
| 6 | GND | return |

GND on pins 3 and 6 sits next to the I2C wires so each signal has a nearby return in the harness.

## 7. Power consumption

Supply 3.3 V. Sensor current from datasheet p.2 and p.12 (BW = 00, 450 uA typ at 7 measurements/s; current scales with
measurements per second, the datasheet's own example method).

| Item | Condition | Current |
|---|---|---|
| U1 power-down | no measurement | 1 uA |
| U1 BW=00 | 1 Hz | 64 uA |
| U1 BW=00 | 7 Hz (datasheet point) | 450 uA |
| U1 BW=00 | 10 Hz | 643 uA |
| U1 BW=00 | 50 Hz (max ODR for BW=00) | 3.21 mA |
| R4 pull-down | only while INT is high | 33 uA |
| R2/R3 pull-ups | only while a line is LOW (~3 uA average at 10 Hz reads) | 1.22 mA each when LOW |
| D1 VCC | | 1 nA typ |
| Q1 | conduction loss at 3 mA x 150 mOhm | 1.35 uW, negligible |

| Operating case | Current | Power at 3.3 V |
|---|---|---|
| Idle, sensor powered down | ~1 uA | ~3 uW |
| Typical ADCS, 10 Hz | ~0.65 mA | ~2.1 mW |
| Worst budget: 50 Hz + INT high + both I2C lines held LOW | 3.21 + 0.03 + 2.44 = ~5.7 mA | ~19 mW |

For the higher output rates (BW = 01/10/11, up to 1000 Hz) the datasheet gives only the 7 Hz currents; extrapolating
to 1000 Hz is not backed by the datasheet, so measure it if those modes are needed. Budget 10 mA / 33 mW for the board
in the satellite power budget to keep margin.

## 8. Magnetic interference considerations

Why placement matters in a spacecraft: the ADCS uses the magnetometer to measure the Earth's field (roughly 0.2-0.5 G
in LEO) for attitude determination and for magnetorquer control such as B-dot detumbling. Any field the spacecraft
makes itself adds straight onto the reading, and the ADCS cannot tell it apart from the Earth's field.
For scale: a straight wire carrying 0.1 A makes B = mu0 I / (2 pi r) = 2 uT = **20 mG at 1 cm**, already 50 times the
sensor's 0.4 mG RMS noise and 4-10 % of the Earth's field.

Interference sources and what this design does about them:

| Source | Risk | Mitigation |
|---|---|---|
| Magnetorquers | Fields of many gauss near the coils; can saturate the sensor (disturbing field 10 G, p.2) | Mount the board far away; switch torquers OFF while sampling (time-multiplex); use SET after any strong exposure |
| Reaction wheel / motors | Permanent magnets + AC fields | Distance; characterise at different wheel speeds |
| DC/DC converters, inductors | Switching current loops, magnetic cores | None on this board: power comes from an LDO rail; **no ferrite bead** used anywhere |
| Battery packs | Steel cans and large DC currents | Keep the board away; route battery current as twisted pairs |
| Current loops on this PCB | Supply/return loops | Board current is < 6 mA; route supply and GND as a pair; no trace under U1 or on the opposite side (MEMSIC p.12) |
| Ferromagnetic parts | Steel screws, nickel-plated connectors, Ni-barrier MLCC terminations, Alloy-42 leadframes | Non-magnetic (brass/titanium/aluminium) hardware; keep C3-C5 small and close but nothing else near U1; Q1 has a copper leadframe (Diodes datasheet); consider non-magnetic MLCCs for a flight build |
| Harness | Currents in nearby harness bundles | Keep the OBC harness and power harness twisted and away from U1 |

Layout rules for the future PCB (not started): U1 in a keep-out zone with no copper pours carrying current underneath,
J1/J2 at the board edge away from U1, C3/C4/C5 as close to their pins as possible, a solid GND plane with no
high-current return path through the U1 area, and the board orientation recorded relative to the spacecraft body
frame. Calibrate hard-iron / soft-iron offsets with the board installed in the spacecraft.

## 9. Validation

| Check | Tool | Result |
|---|---|---|
| ERC, all checks, all severities | `kicad-cli sch erc --severity-all` | **0 errors, 0 warnings** (`05_Results/ERC_report.rpt`, `.json`) |
| Sensor pin connections | exported netlist (`04_Exports/CubeSat_Magnetometer.net`) | match the pin table above |
| Supply / GND | netlist | VDD, VDDIO, SPI_CS on +3V3_SENSOR; pins 9 and 11 on GND |
| I2C pull-ups | netlist | R2 on SCL, R3 on SDA, both to +3V3_SENSOR |
| Connector pin assignment | netlist | J2: 1 +3V3_OBC, 2 SCL, 3 GND, 4 SDA, 5 INT, 6 GND; J1: 1 +3V3_IN, 2 GND |
| Unconnected pins | netlist | only U1 NC pins, U1 SPI_SDO and J2 MP, each with a no-connect flag |
| Hierarchical sheet connections | ERC (no hierarchical-label mismatch) | 4 sheets, all sheet pins connected |
| Symbol-to-footprint | `check_fp.py` | all 21 parts: pin numbers = pad numbers |

How the two PWR_FLAGs are justified (no error is hidden): `+3V3_SENSOR` and `GND` reach the board from outside
through passive parts (connector, Q1). ERC cannot see an external source, so each net gets one PWR_FLAG. No ERC
check was disabled or excluded.

GUI: the project was opened in the KiCad 9.0.7 Schematic Editor and ERC was run from Inspect > Electrical Rules
Checker: **0 errors, 0 warnings** (saved from the dialog as `05_Results/ERC_report_KiCad_GUI.rpt`). Screenshots of all
five sheets in the KiCad GUI are in `05_Results/screenshots/*_KiCad.png`; `*_schematic.png` are higher-resolution
renders of the exported PDF.

## 10. Design limitations

1. **No over-voltage protection below 3.6 V.** The MMC5983MA absolute maximum equals its maximum operating voltage
   (3.6 V). A TVS cannot clamp that low, so the board relies on a regulated 3.3 V source. A v2 could add a load switch
   with over-voltage lockout or a local LDO from a higher rail.
2. **JP1 option:** if JP1 is closed **and** J1 is also powered, two supplies are paralleled. Assembly instructions
   must say which source is used.
3. **No back-power protection:** if the OBC drives SCL/SDA high while this board is unpowered, current can flow into
   the sensor and ESD diodes. The OBC should power the sensor before talking to it, or use an I2C buffer in v2.
4. **SPI not implemented** (SPI_SDO open, SPI_CS tied high). The 10 MHz SPI would need two more connector pins and
   an OBC-driven chip select.
5. **Single fixed I2C address (0x30):** only one MMC5983MA per bus.
6. **Not flight qualified:** commercial (AEC-Q100) sensor, no radiation data, no thermal-vacuum or vibration
   testing, no conformal coating plan. MMC5983MA is rated -40..+105 C; X5R C5 is rated to +85 C, which sets the
   board's upper limit.
7. **Capacitor DC-bias derating** must be checked on the chosen MLCC part numbers (C1, C5); values above are
   nominal.
8. **Axis polarity** must be verified on the ground (see section 4).
9. **PCB layout not started** (as requested), so no DRC yet; the magnetic-cleanliness rules above are guidance for
   the layout step.

## 11. File map

| Folder | Contents |
|---|---|
| `00_Project` | `CubeSat_Magnetometer.kicad_pro`, root + 4 sheet files, `sym-lib-table`, `fp-lib-table` |
| `01_Libraries` | `CubeSat_Mag.kicad_sym` (MMC5983MA), `CubeSat_Mag.pretty/MEMSIC_LGA-16_3x3mm_P0.5mm.kicad_mod` |
| `02_Datasheets` | MEMSIC MMC5983MA Rev A, Diodes DMG2301L, TI TPD3E001, JST GH, JST XH |
| `03_Documentation` | this report, architecture diagram, datasheet references, generator scripts |
| `04_Exports` | schematic PDF, SVGs, BOM CSV, netlist |
| `05_Results` | ERC reports (kicad-cli + GUI), symbol/footprint check, screenshots |

Regenerate everything: `python gen_lib.py ..\..\01_Libraries` then `python gen_mag.py ..\..` from
`03_Documentation/scripts`, then run the kicad-cli ERC / export commands.
