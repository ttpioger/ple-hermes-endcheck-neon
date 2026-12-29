Deliverable written to:
  /filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/submission.zip (35,671 bytes)

Archive contents (at root):
  1. deck_design.xlsx        — Zones, DesignBasis, Drifts, CalcSummary, Diaphragm, BOM
  2. roof_deck_plan.dxf      — Roof framing plan in feet on S-DECK-ZONE (14 closed LWPOLYLINEs),
                               S-DECK-TEXT (3 zone labels inside zone rectangles), S-FRAMING, and S-OPENING
  3. constraint_register.xlsx — Register sheet (98 verified rows from governing documents only)
  4. design_basis.md         — Governance resolution, load/drift/seismic bases, FE diaphragm analysis, zoning, BOM

Key design basis values:
  Snow:    pg = 63 psf (SNOW-2026-014 Rev 0, RC II basis), Ce = 0.90, Ct = 1.00, Is = 1.10 ->
           pf = 43.66 psf, gamma = 22.19 pcf, hb = 1.968 ft; Lr = 20 psf unreduced (EOR-DC-RD-01 Rev 2).
  Drifts:  MEP-PH-1 W: 104.28 psf (x = 60.00 to 41.20 ft); SCR-N S: 89.46 psf (y = 163.67 to 147.54 ft);
           PARAPET N: 34.01 psf (y = 179.33 to 167.07 ft); RTU-1 E: 98.17 psf (x = 36.00 to 53.70 ft).
  Wind:    qh = 29.93 psf, a = 12.8 ft, C&C uplift -101.2 / -74.2 / -47.3 / -32.3 psf;
           MWFRS WIND_X = 118.0 kip, WIND_Y = 152.0 kip.
  Seismic: SDS = 0.44, Ie = 1.25, R = 3.25, Omega_0 = 2.0, W_SEISMIC = 26.73 psf (18.0 + 0.20*pf),
           FPX = 195.43 kip, DIAPHRAGM_CLASS = SEMI-RIGID.

Selected roof deck design (NORDECK B-36, 6 ft-0 in 3-span continuous, 42,192 sf net of RO-1/RO-2/RO-3):
  2 gages (18, 22 — both ex-stock <= 4 wk vs 9 wk limit; 16 ga excluded), 3 attachment patterns,
  3 zones, 14 axis-aligned 6 ft-module rectangles; all zones meet Clause 10.4 (>= 36/7, >= 3/span)
  and button punch (BP) is used only on 22 gage:
    Z1 (2 rects,  8,640 sf): 18 ga, 36/9, SCREW-10, 5/span — West [0,18]x[0,180] & East [210,240]x[0,180]
       (gov S04: 160.94/176.87 psf; shear 957.9/1225.7 plf; uplift 101.2/125.96 psf)
    Z2 (8 rects, 17,784 sf): 18 ga, 36/7, SCREW-10, 3/span — MEP-PH-1, SCR-N, RTU drift & opening bands
       (gov S02: 160.94/176.87 psf; shear 636.5/742.7 plf; uplift 74.2/99.37 psf)
    Z3 (4 rects, 15,768 sf): 22 ga, 36/9, BP, 4/span       — S/N perimeters, W interior, MEP-PH-1 interior
       (gov S04: 103.51/106.00 psf; shear 495.3/521.5 plf; uplift 74.2/79.96 psf)

Verification summary (all 10 scenarios S01-S10 pass across parallel-wall, linear-shift, polar-couple, and net-Fpx checks):
  Gravity strength max DCR:    0.976 (Z3 S04)
  Gravity deflection max DCR:  0.944 (<= L/240 = 0.30 in)
  Wind uplift max DCR:         0.928 (Z3 S09)
  Diaphragm shear max DCR:     0.950 (Z3)
  Max in-plane deflection:     1.357 in (S08, <= 1.60 in; flex ratio 0.52-1.13 <= 2.0 -> SEMI-RIGID)
  Max chord force:             30.32 kip (S08, <= 38.0 kip splice capacity)
  Max collector force (x2):    56.67 kip (S10, <= 58.0 kip splice capacity)
  BOM & installed cost:        26,424 sf 18 ga + 15,768 sf 22 ga, 19,120 support fasteners,
                               8,868 sidelap connectors; total installed cost $218,128.36 (CP-RD-2026).