Deliverable written to:
  /filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip
  (root entries: conveyance_study.xlsx, conveyance_study_report.md; 67,326 bytes)

Summary of Recommended Conveyances (Total Project Cost = $1,214,507.70):
  C01 (SS1-F1 -> MB1-ERA, 640 A, 100% LF): CEDB | 2 sets 500 kcmil Al | 331.55 A/set | 839.32 ft | $264,544.41 ($315.19/LF)
      1x3 5" EB-20 CE ductbank (1 spare), 50 ft HDD (4x6" HDPE, 84" cover below SUE 56" W-12) across Mission Dr, 1 MH at (695,730).
  C02 (SS1-F2 -> MB1-ERB, 560 A, 100% LF): OH   | 2 sets 336.4 ACSR / 350 kcmil Al UG risers | 299.15 A/set | 1,328.46 ft | $237,803.55 ($179.01/LF)
      80.3% OH strictly outside congested area (y=290 & x>1150, 7 poles incl. 50 ft poles at Mission Dr), 1 MH at (290,390).
  C03 (SS1-F3 -> CUP1-S, 400 A, 75% LF):   CEDB | 1 set 350 kcmil Al | 410.13 A/set | 413.80 ft | $62,148.14 ($150.19/LF)
      Routed west of P-1 and G-4 (zero pavement cut, zero G-4 crossing, 100% B-1/B-6 rho<=90, 0 MH, single pull SWBP 554.5 lb/ft <= 600).
  C04 (CUP1-E -> TX-LS2, 60 A, 75% LF):    OH   | 1 set 1/0 ACSR / 250 kcmil Al UG risers | 196.00 A/set | 1,509.73 ft | $199,841.36 ($132.37/LF)
      Shares 50 ft Mission Dr HDD (4x5" HDPE, 84" cover) and 130 ft 1x3 CE ductbank 50/50 with C07; 1 MH at (1160,950); 52.8% OH along y=860 outside congested area and across DC-1 channel (5 poles, eliminates 120" deep channel HDD).
  C05 (MSG-A -> USS-A1, 200 A, 40 C air):  RMC  | 2 sets 250 kcmil Al in 2x5" RGS | 160.00 A/set | 400.00 ft | $208,878.02 ($522.20/LF)
      Sole permitted indoor method (EMT prohibited >600 V & in equipment rooms; TRAY-LD prohibited; TRAY-EN blocked by 14-16 in ceiling space vs 18 in required); 2 sets 250 kcmil avoids 500 kcmil jam in 5" RGS (J=3.08); routed via MR-2 clearing SCIF keep-out, 1 pull box, 2 firestopped 2-hr walls, 15 seismic braces.
  C06 (SS1-F4 -> TX-GH1, 40 A, 75% LF):    OH   | 1 set 1/0 ACSR / 250 kcmil Al UG risers | 196.00 A/set | 1,819.42 ft | $112,893.92 ($62.05/LF)
      88.3% OH south of y=300 (8 poles incl. 50 ft poles at Mission Dr), west CE riser 186.4 ft <= 200 ft clearing missing arborist tree T-208 (0 MH).
  C07 (CUP1-N -> TX-W3, 120 A, 75% LF):    CEDB | 1 set 250 kcmil Al | 315.90 A/set | 681.48 ft | $128,397.32 ($188.41/LF)
      Routes south of 12 ft RR-SPUR-2 rail buffer & crane area (zero rail jack-and-bore), shares Mission Dr HDD & 130 ft CE ductbank 50/50 with C04, 1 MH at (1030,1060).

Key Estimating Parameters & Findings Reported (Findings sheet, 7 items):
  - Wage determination: CA20260022 Mod 5 (2026-08-06) per 29 CFR 1.6(c)(2)(ii)(A) (superseding Attachment J-3 Mod 2).
  - Equipment rates: EP 1110-1-8 Vol 7 Region VII (2016) adjusted per 3.9/3.10 for jobsite fuel ($5.12 gas, $4.38 off-road diesel) plus Rental Quote RQ-26-0419.
  - Markups: JOOH 9.5%, HOOH 4.5%, Weighted Guidelines Profit 7.9494%, Bond 1.3217% (Class B + 3% for 15 mo), Escalation 1.019388 (UFS 3-701-01 Table 4-2 daily interpolation), Contingency 5.0%, SIOH 5.7% on contract+contingency, ACF = 1.0 (correcting the Government Estimate Template's improper 1.16 ACF per UFS 3-701-01 4-1.1).
  - Technical GFD defects documented & corrected: E-001 Rev B F1 pickup (560 A vs Rev D 640 A); TD-15AL-133 SWBP (1,000 lb/ft vs approved submittal 600 lb/ft); C-101 W-12 depth (72 in vs SUE 56 in); C-101 missing retained tree T-208 & undersized 0.8 ft/in TPZ circles; GEO-24-0117 Table 2 misclassifying granular/wet B-7 and B-10 as Type B instead of Type C; Government Estimate Template ACF 1.16; Attachment J-3 Mod 2 vs effective Mod 5.

Verification Completed:
  - Workbook matches all 11 template sheet names and row-1 headers (Items 7, Segments 22, Structures 25, Pulls 15, Alternatives 34, Takeoff 673, LaborRates 9, EquipmentRates 10, Markups 9, Register 29, Findings 7).
  - Live formulas verified on LaborRates!G, Alternatives!F:U, and Items!I:J, including perturbation tests confirming live recalculation.
  - Automated geometry, clearance, setback, pulling, ampacity, short-circuit, and visual route audit passed with 0 errors and 0 warnings.