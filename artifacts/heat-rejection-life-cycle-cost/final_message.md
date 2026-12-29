Deliverable written and verified at:
/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip (101,792 bytes)

Package contents (8 files):
  CT_SCHEDULE_CUP.dxf, CT_SCHEDULE_ANNEX.dxf, CT_SCHEDULE_LAB.dxf
  CT_CALC_CUP.xlsx, CT_CALC_ANNEX.xlsx, CT_CALC_LAB.xlsx
  constraint_register.csv (136 atomic rows; zero superseded/cancelled documents cited)
  design_basis.md

Summary of Selected Plants (all SS-304, DE-2 0.002% drift, 10 CFR 431 compliant 20 hp 6-pole TEFC 91.7% motors, BASINCLR 4.0 ft, EVAPMETHOD SATURATED-EXIT, BASINHEATER NO, BLOWDOWNCTRL YES, EQUALIZING YES):

1. CUP (Courthouse Central Utility Plant)
   Selection: 4 x CTX-0600-S (2 cells in CUP-S1 at 126 psf, 2 in CUP-S2 at 120 psf; 117.0 psf)
   Duty: 1,800 gpm total (450 gpm/cell, WFRR 0.750), WBDESIGN 80.0 F, CWSDESIGN 86.0 F (achieved 85.36 F, CWR 98.02 F), CWSMIN 65.5 F, CWSOFFSET 11.5 F, COC 4.14 (MaxAllowableCOC 4.1421, PSI 5.6004)
   Performance: 2,127,902 kWh/yr, Peak demand 515.07 / 528.00 kW, Annual makeup 9,564.4 / 10,300 kgal, Peak day makeup 49,034 / 58,000 gal
   LCC: $5,647,745 vs Basic $5,893,759 -> Net Savings $246,014
   Governing constraint: electrical capacity (relative margin 0.0245)

2. ANNEX (Data Annex Condenser Water Plant)
   Selection: 4 x CTX-0600-S (2 cells in ANNEX-S1 at 128 psf, 2 in ANNEX-S2 at 124 psf; 117.0 psf)
   Duty: 1,800 gpm total (450 gpm/cell, WFRR 0.750), WBDESIGN 80.0 F, CWSDESIGN 86.5 F (achieved 85.69 F, CWR 99.38 F), CWSMIN 79.45 F, CWSOFFSET 11.5 F, COC 4.00 (MaxAllowableCOC 4.0009, PSI 5.6002)
   Performance: 3,597,139 kWh/yr, Peak demand 570.73 / 590.00 kW, Annual makeup 12,583.1 / 12,600 kgal (PW-LTR-019 Amendment 1), Peak day makeup 52,972 / 62,000 gal
   LCC: $7,642,161 vs Basic $7,904,327 -> Net Savings $262,166
   Governing constraint: water allocation (relative margin 0.0013)

3. LAB (Laboratory Wing Condenser Water Plant)
   Selection: 3 x CTX-0900-H (all 3 cells in LAB-S1 at 126 psf; 123.96 psf)
   Duty: 2,028 gpm total (676 gpm/cell, WFRR 0.751), WBDESIGN 80.0 F, CWSDESIGN 86.5 F (achieved 85.99 F, CWR 100.57 F), CWSMIN 57.5 F, CWSOFFSET 8.75 F, COC 3.88 (MaxAllowableCOC 3.8810, PSI 5.6002)
   Performance: 3,179,221 kWh/yr, Peak demand 634.17 / 641.14 kW (RFI-034 reduced MCC-R3 spare), Annual makeup 16,920.8 / 17,400 kgal, Peak day makeup 73,494 / 80,000 gal
   LCC: $7,778,958 vs Basic $8,068,023 -> Net Savings $289,065
   Governing constraint: electrical capacity (relative margin 0.0109)

Verification completed directly against the unpacked submission.zip:
- All 3 DXF files parse cleanly on layers M-CTWR-SCHD, M-CTWR-PLAN, and G-TBLK (with revision), satisfy M-401 Rev C equipment zones, VD-01 6 ft air-inlet clearances, S-401 Rev C single-zone structural bearing limits, and >= 25 ft OAI separations.
- All 3 XLSX workbooks have all 5 required sheets populated with numeric values, 180 scenario bins summing to 8,760.0 hours, exact LCC and energy arithmetic identities, and full YorkCalc / VD-01 / VD-03 / N-1 redundancy compliance.
- constraint_register.csv contains 136 rows covering all governing criteria with zero superseded/cancelled documents in the document column.
- design_basis.md includes exact formatted GOVERNING CONSTRAINT and CONFLICT 1-3 lines verified consistent with the calculation workbooks.