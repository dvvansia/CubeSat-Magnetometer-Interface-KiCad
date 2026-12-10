# Datasheet references (Project 04)

All PDFs were downloaded from the manufacturers on 2026-12-10 and are stored in `02_Datasheets`.

| Part | Manufacturer | Document | Local file | Source URL | Used for |
|---|---|---|---|---|---|
| MMC5983MA | MEMSIC | MMC5983MA Rev A, formal release 4/3/2019 (20 pages) | `MEMSIC_MMC5983MA_RevA.pdf` | https://www.memsic.com/Public/Uploads/uploadfile/files/20220119/MMC5983MADatasheetRevA.pdf | Specs (p.1-2), I2C timing (p.3), pin table (p.9), reference circuits (p.10-11), layout rules (p.12), registers (p.13-16), protocol (p.17-18), package + land pattern (p.20) |
| DMG2301L | Diodes Inc. | DS37540 Rev. 4-2, June 2021 | `Diodes_DMG2301L.pdf` | https://www.diodes.com/assets/Datasheets/DMG2301L.pdf | Q1: -20 V, VGS +/-8 V, RDS(on) 150 mOhm @ -2.5 V, SOT-23 pinout, copper leadframe |
| TPD3E001 | Texas Instruments | SLLS683F, rev. October 2015 | `TI_TPD3E001.pdf` | https://www.ti.com/lit/ds/symlink/tpd3e001.pdf | D1: DRL pinout (p.3), 1.5 pF, VCC 0.9-5.5 V, 0.1 uF VCC bypass |
| GH series | JST | GH connector catalogue | `JST_GH_Connector.pdf` | https://www.jst-mfg.com/product/pdf/eng/eGH.pdf | J2: 1.25 mm pitch, 1 A / 50 V, -40..+105 C, BM06B-GHS-TBT header, GHR-06V-S housing |
| XH series | JST | XH connector catalogue | `JST_XH_Connector.pdf` | https://www.jst-mfg.com/product/pdf/eng/eXH.pdf | J1: 2.50 mm pitch, B2B-XH-A header, XHP-2 housing (copied from Project 03) |

Passive parts (R, C) are generic thick-film resistors and X7R/X5R MLCCs; pick exact part numbers when ordering and
check their DC-bias curves (C1, C5). The datasheet PDFs are vendor-copyrighted: keep them out of any public repository.
