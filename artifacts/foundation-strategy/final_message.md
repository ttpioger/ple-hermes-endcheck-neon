Deliverable written to:
/filesystem/dc_structural__foundation_strategy__blind/output/submission.zip (41,602 bytes, 6 files at archive root: foundation_geometry.json, ground_improvement_plan.json, foundation_schedule.xlsx, foundation_feasibility_matrix.md, constraint_register.xlsx, design_basis.md).

Campus Programme Summary
  Frost protection: 100-yr AFI = 556 F-days (NOAA NCEI 1981-2010 normals, USC00444909 LINCOLN, VA; superseded 1951-1980 value = 416 F-days set aside per AHJ Amendment 3 and RFI-007) -> minimum bearing depth = 42 in.
  Pads improved (4): CR-P1, CR-P2, CR-P4, CR-P6 (30-in rammed aggregate piers, ns = 10, Ra in [0.33, 0.4627] staggered grid, q_g <= 18,000 psf, pad-specific kg = 165 / 140 / 195 / 155 pci, 1 production modulus test per improved pad).
  Pads on shallow spread footings (2): CR-P3, CR-P5.
  Rigs mobilised: 2 ($80,000 lump sum; RIG-1: CR-P1, CR-P2; RIG-2: CR-P4, CR-P6). CR-P4 takes the unused 4th slot on RIG-2 at $0 incremental mobilisation, saving $21,430.09 net over its spread-only design.
  Total campus foundation cost: $344,463.53 (vs $793,599.59 all-spread baseline, saving $449,136.06).

Pad Decisions and Costs (pad costs exclude campus rig mobilisation; improved pad costs include $9,500 modulus test)
  CR-P1 (FS 3.5, 4000 psi, w/cm 0.50, S1): IMPROVED_SPREAD at Df = 42 in | $54,096.35 vs $233,627.75 spread | governing: SETTLEMENT | 545 LF piers (max depth 9 ft)
  CR-P2 (FS 3.5, 4500 psi, w/cm 0.45, S2): IMPROVED_SPREAD at Df = 42 in | $65,286.91 vs $252,197.70 spread | governing: SETTLEMENT | 669 LF piers (max depth 10 ft)
  CR-P3 (FS 3.5, 4000 psi, w/cm 0.50, S0): SPREAD at Df = 45 in          | $32,853.12 vs $39,315.23 improved | governing: BEARING
  CR-P4 (FS 3.0, 4000 psi, w/cm 0.50, S1): IMPROVED_SPREAD at Df = 42 in | $35,579.89 vs $57,009.98 spread  | governing: BEARING    | 344 LF piers (max depth 8 ft)
  CR-P5 (FS 2.5, 5000 psi, w/cm 0.40, S0): SPREAD at Df = 45 in          | $17,827.08 vs $31,989.63 improved | governing: BEARING
  CR-P6 (FS 3.5, 4500 psi, w/cm 0.45, S2): IMPROVED_SPREAD at Df = 42 in | $58,820.17 vs $200,084.04 spread | governing: BEARING    | 652 LF piers (max depth 11 ft)

Verification Completed
  Independent audit of the unpacked submission.zip passed with 0 errors and 0 warnings:
  - Exact 6 root files, zero nulls, 3-in dimensioning grid, single bearing elevation per pad, 0 dewatering days across all selected pads (Df <= 45 in < GW).
  - 100% agreement between foundation_geometry.json, ground_improvement_plan.json, foundation_schedule.xlsx (36 rows), and design_basis.md opening JSON; independent repricing matches $344,463.53 exactly.
  - All 36 footings verified for drained bearing capacity (UFC 3-220-20 Brinch Hansen / Meyerhof / Vesic / Terzaghi with groundwater correction), total settlement <= 1.0 in, adjacent angular distortion <= 1/500 (0.25-ft layered elastic compression / two-layer GEC 13 method), two-way and one-way shear (phi_v = 0.75), flexural and thick-footing reinforcement, concrete durability classes, and W1 stability (sliding FS >= 2.53, eccentricity <= 7.50 in << B/6, uplift FS >= 2.92).
  - constraint_register.xlsx contains 77 rows (<= 96 limit): 70 live governing rows citing verified data-room documents and clauses plus 7 explicitly marked set-aside rows for cancelled, superseded, and inapplicable documents.