Deliverable written to:
/filesystem/final_batch4__electrical_task8_electrical_specs__blind/output/submission.zip (362,330 bytes)

Contents of submission.zip:
  design_basis.xlsx (30,037 bytes)
  specs/26 05 73.docx — POWER SYSTEM STUDIES (93 paragraphs)
  specs/26 20 00.docx — INTERIOR DISTRIBUTION SYSTEM (621 paragraphs)
  specs/26 24 13.docx — SWITCHBOARDS (369 paragraphs)
  specs/26 32 15.docx — ENGINE-GENERATOR SET STATIONARY 15-2500 KW, WITH AUXILIARIES (1,354 paragraphs)
  specs/26 36 23.docx — AUTOMATIC TRANSFER SWITCHES AND BY-PASS/ISOLATION SWITCH (240 paragraphs)
  specs/26 51 00.docx — INTERIOR LIGHTING (358 paragraphs)

Verification summary:

1. Specifications (6 Army design-bid-build UFGS sections per SOW 3.9)
   - Edited directly from the August 2026 UFGS SpecsIntact .SEC masters (90.7% to 97.6% master vocabulary retention), keeping Army tailoring and English inch-pound units only, removing all designer notes, non-Army options, excluded systems, and invalid cross-references.
   - Verified zero unresolved brackets, zero blanks, zero leftover designer notes, zero UFC citations in DBB body text, 100% valid project-manual cross-references (SOW Appendix A plus all 10 Division 26 sections), reconciled 1.1 REFERENCES, SOW 3.6 Table 2 reviewer codes (AE/DO/RO) on every Government-approved submittal, SOW 3.7 O&M and Army facility data (01 78 23 and 01 78 24.00 10), literal typed UFGS numbering, and -- End of Section -- termination.

2. Electrical design basis workbook (design_basis.xlsx)
   - Sections (6 rows): scope basis for all six delivered Division 26 sections.
   - Feeders (17 rows): routed lengths and raceways parsed from BLDG4410-E_RevC.ifc (excluding TELECOMMUNICATIONS, FIRE ALARM, and E-SUPERSEDED); all 17 feeders sized to minimum compliant copper under FDB-01, IES-26 4.6/4.7, and UFC 3-501-01 3-2.7.1 (all <= 40% fill, normal <= 3% VD, emergency <= 2% VD, all cumulative paths <= 2.814% normal and 1.805% emergency).
   - ShortCircuit (11 rows): recalculated per SCB-01 using UP-4410 Rev 2 (1000 kVA, Z = 5.75%, X/R = 6.5) and final feeder routes/sizes (MSB 17.08 kA -> 18 kA; H1A 15.18 kA -> 18 kA; ATS-E 15.16 kA -> 18 kA; HE1 14.24 kA -> 18 kA; HM1/H2A/ATS-L -> 14 kA; 208 V buses 2.79 to 5.84 kA -> 10 kA minimum).
   - Photometric (36 rows): computed per PCB-01 using LM-63 candela-table zonal integration, A-601 reflectances, LLF = 0.81, 1 ft grid, and IES-26 11.6/11.7 limits. All 36 spaces pass maintained illuminance and uniformity; whole-building interior LPD = 0.2680 W/ft2 (10,290 W / 38,400 ft2 <= 0.285 W/ft2).
   - StepLoad (2 rows): optimal 2-step sequence per GSB-01 and IES-26 10.7 (Step 1: ATS-L plus CHWP-1, CHWP-2, EF-1-4, RECEPT-HE1 = 177.8 kVA start, 10.22% dip, 1.42 s recovery; Step 2: AHU-1, AHU-2 = 189.0 kVA start, 10.25% dip, 1.42 s recovery; total 144 kVA / 115.2 kW <= 150 kW).
   - Register (52 rows): governing criteria from SOW, OPR Rev B, IES-26 Rev 4, DD-03, UP-4410 Rev 2, drawings/schedules, UFCs, UFS 1-300-02, and federal regulations mapped to sections.
   - Findings (13 rows): documented and resolved defects including OPR 5.3 sole-source 2029 transformer efficiency conflict with FAR 11.002 and June 2028 delivery (resolved to 10 CFR 431.196(a)(2)), BIM feeder LE1 1.25 in EMT fill failure (51.27% -> upsized to 1.5 in EMT at 37.67%), E-601 Rev C undersized LE1 #6 AWG and 35% feeder selections, BIM under-lit Rooms 102 and 116 and grossly over-lit Rooms 140, 198, and 280 (reducing whole-building LPD from 0.2940 to 0.2680 W/ft2), superseded SCB-01 Table 2, E-701 phase imbalance/spare capacity/LE1 fire-protection leg, and SOW/M-601/E-601 motor coordination discrepancies.