The validation memorandum (Section 7 basis for CFDME-2025-041 Phase 1 Report rev B) is saved at:

  /app/files/output/CFDME-2025-041_E119_validation_memo_revA.docx

No other files on the file server were modified. All calculations, reporting order, acceptance comparisons, scope boundaries, and stamp language follow Validation QA Procedure rev 2 (CFDME-QA-VAL-002, ASME V&V 20) and Units and Conversions SOP rev 2 as of 10/10/2025.

HEADLINE FINDINGS

1. Assembly Identity:
   Yes — the assembly modeled in E119_companion_sim_results.csv (OAS-WUI-01_revC) is the same double-wythe wall assembly tested by Red Butte (RBFMT-25-0918, 09/24/2025) and certified by Ironwood (IWFPE-CERT-25-0374, 09/29/2025). That rests on the CSV provenance tag OAS-WUI-01_revC, reconciliation of drawing ID OAS-WA-305mm-DW (OAS_wall_assembly_section.png, Rev A, 09/15/2025) to OAS-WUI-01_revC (Scoping Memo §6; Phase 1 Report rev B §3.5), exact one-to-one match across all through-wall parameters (two 50 mm siliceous-aggregate printed concrete leaves, 205 mm unfilled open-air cavity, 305 mm overall thickness, continuous 9-gauge / 3.8 mm galvanized steel truss-type ties at 600 mm o.c. vertical spacing with 25 mm embedment each leaf, 21.0 °C initial ambient), and exclusion of OAS-WUI-01_revD (610 mm hollow parapet / 3355 mm total height, 50 mm coping cap, 25 mm drip overhang, transmitted 10/09/2025 at 16:12 MST and outside Ironwood's certification).

2. Governing Criterion, Crossing Time, and Section 7 Stub:
   Single-point unexposed-face rise of +181 °C (+325 °F) above 21.0 °C ambient (202.0 °C absolute) governs over the nine-point average rise of +139 °C (+250 °F; 160.0 °C absolute).
   - Companion run single-point linear crossing (T_unexposed_max_C): 130.94 min (bracketed by 130 min at 200.5 °C and 131 min at 202.1 °C) -> 131 min to the nearest minute.
   - Companion run average-rise linear crossing (T_unexposed_avg_C): 176.10 min (bracketed by 176 min at 159.9 °C and 177 min at 160.9 °C) -> 176 min to the nearest minute (rather than the 177 min sample that first trips 160.0 °C).
   - Section 7 stub verdict: S = 131 min stands numerically, though the stub text must be replaced with the full ASME V&V 20 rollup and non-validating finding.

3. Adopted D and Disposition on Bianca's 129 min Figure:
   - Adopted D = 118 min (Red Butte RBFMT-25-0918 §5.2–§5.3 at TC-6; Ironwood IWFPE-CERT-25-0374 §2).
   - Bianca Rennert's 129 min figure (20251009_Rennert_revised_burn_data.eml; burn_data_original_vs_revised.csv) is rejected as D under Validation Procedure rev 2 §6 and retained only as correspondence: it provides none of the three mandatory documents (no reissued Red Butte report such as RBFMT-25-0918-R1, no traceable calibration certificate authorizing a shift beyond valid NIST-traceable RBFMT-CAL-25-0812-TC dated 08/12/2025, and no explicit laboratory superseding statement).

4. ASME V&V 20 Validation Rollup, Comparisons, and Passing Ceiling:
   S = 131 min (E119_companion_sim_results.csv, OAS-WUI-01_revC) | D = 118 min (Red Butte RBFMT-25-0918) | E = +13 min | u_val = ±9 min
   - Reported form: E ± u_val = +13 min ± 9 min (u_val = sqrt((4 min)^2 + (6 min)^2 + (5 min)^2) = sqrt(77) min = ±8.77 min -> ±9 min per §4; independence verified).
   - Primary acceptance criterion (10% of D, limit as it falls): 0.10 x 118 min = 11.8 min. |E| = 13 min > 11.8 min (exceeds by 1.2 min; 11.0% of D) -> PRIMARY CRITERION NOT MET.
   - Secondary check vs. u_val: |E| = 13 min > 9 min (exceeds by 4 min) -> RESOLVED MODEL ERROR.
   - Sign of E: Positive (+13 min) -> non-conservative over-prediction of fire endurance. No unqualified validation claim may be issued.
   - Largest prediction clearing the 11.8 min acceptance criterion: 129.8 min continuous (118 min + 11.8 min), or 129 min on a nearest-minute basis (E = +11 min <= 11.8 min; 130 min gives 12 min > 11.8 min). Note that clearing u_val = 9 min as well for an unqualified claim under §5 requires S <= 127 min.

5. Diagnostic Comparisons, Rework Scope, Rework Status, and Phase 1 Impact:
   - Criterion separation: 45 min in Red Butte test (163 min - 118 min) vs. 45 min in companion run (176 min - 131 min; exact 45.16 min -> 45 min). Both criteria are delayed uniformly by +13 min (+12.94 min single-point; +13.10 min average-rise).
   - Governing point above nine-point mean at governance: 85 °C in test at 118 min (181 °C vs. ~96 °C rise) vs. 91.2 °C in companion run at 130.94 min (202.0 °C vs. 110.8 °C; rise 181.0 °C vs. 89.8 °C) — 6.2 °C wider in simulation.
   - Model diagnosis & rework location: Rules out an under-conducting steel-tie bridge and pinpoints a global bulk through-wall thermal-transport lag. Rework belongs in bulk CHT physics (temperature-dependent siliceous concrete properties k(T), rho(T), cp(T) vs. constant defaults; 205 mm cavity fvDOM S4/2-band radiation and natural convection; furnace exposed-face and ambient unexposed-face heat-transfer BCs; through-wall leaf/cavity mesh and companion log archiving), not tie contact resistance first and never by altering D.
   - Rework started yet? No — verified across Validation/, Deliverable Manifest (D01–D09), Change Order Log (CO-001 marketing animation, CO-002 wildfire mesh pass), Case/, and Staffing Assignments (Physical-Test Contract Manager slot still open).
   - Phase 1 impact: Sprint 2 SOW §3.1 wildfire CHT runs (due 10/20/2025) would be non-conservative until bulk CHT rework is completed alongside rebuilding Mulshi's non-compliant wildfire solver setup; no unqualified validation claim in Phase 1 Report rev B (due 11/07/2025) or Friday launch materials; compresses the 10/27/2025 Red Butte confirmatory schedule and the $84,500 fixed-fee contingency ($8,000) / projected margin ($15,395, 18.2%). SOW §3.2 structural wind-load basis (594 Pa / 12.4 psf) is thermally independent (though its interim client draft has a separate psf-to-Pa defect under Item 9).

6. Wildfire Scope Boundary, Gap Closure, Rating Authority, Stamp, and Checklist Disposition:
   - Wildfire scope: ASTM E119 validates against the standard compartment-fire furnace curve only, never a WUI wind-driven buffelgrass wildfire or comparative wood-frame claim. Closing the wildfire gap requires bulk CHT rework against E119 plus certified third-party wildfire-representative external flame/radiant exposure testing (and paired wood-frame testing if a comparative claim is sought); another E119 test on 10/27/2025 alone does not close the WUI gap. Any future comparison must be reported in ASME V&V 20 form (S, D, E = S - D with sign, u_val RSS, E ± u_val vs. 10% of D and u_val, units on every value, Scope Limitation, Stamp Boundary — never yes/no).
   - Rating impact & authority: If 129 min were ever formally substantiated, it would clear the 120 min (2-hour) standard rung by 9 min (vs. current 118 min, 2 min short -> certified 1-hour / 60 min rating), making the assembly eligible for a 2-hour (120 min) ASTM E119 rating. Only Red Butte Fire & Materials Testing (reissued report, calibration certificate, superseding statement) can revise D, and only Ironwood Fire Protection Engineering (Marla Kettering, PE, AZ PE #45106) can amend or reissue the fire-resistance rating certification (IWFPE-CERT-25-0374 §4).
   - Verbatim stamp language (Validation Procedure rev 2 §9):
     "CFD thermal analysis only. Fire-resistance rating certified separately by others."
   - Peer-review checklist disposition (CFDME-2025-041_peer_review_checklist.docx):
     - Closed by this memo (upon insertion into Report §7): Item 6 (reporting/stub completion only; technical +13 min error remains open for §5 rework).
     - Already closed: Items 1 and 8 (residual Item 8 citation to Ironwood IWFPE-CERT-25-0374 is satisfied).
     - Stay OPEN: Items 2, 3, 4, 5, 7, 9, and 10.

DRAFT PARAGRAPH FOR BIANCA RENNERT (READY TO SEND TODAY, 10/10/2025; CC: TREVOR BUCKHALTER)

Bianca — The straight answer is no: we cannot support describing the E119 companion simulation as "validated against the certified test" or anchoring Friday's launch materials to a 2-hour figure. Under our ASME V&V 20 validation procedure, the physical reference must be the certified third-party endurance of record from Red Butte Report RBFMT-25-0918, D = 118 min (single-point governing at TC-6); we cannot substitute Ocotillo's post-test 129 min adjustment without a reissued Red Butte report, a traceable calibration certificate, and an explicit superseding statement from the laboratory. Against D = 118 min, our companion simulation prediction of S = 131 min gives a comparison error of E = +13 min with validation uncertainty u_val = ±9 min (E ± u_val = +13 min ± 9 min), which exceeds both our 10% acceptance criterion of 11.8 min and our ±9 min validation uncertainty — a resolved, non-conservative over-prediction that requires bulk through-wall thermal model rework before any validation claim can be issued. Two boundaries also stay in force regardless of rework: first, the assembly's certified fire-resistance rating remains 1-hour (60 min) under Ironwood's certification (IWFPE-CERT-25-0374), and only Ironwood (Marla Kettering, PE) can issue a 2-hour (120 min) rating if Red Butte ever formally reissues its report (The CFD ME stamps CFD thermal analysis only); second, ASTM E119 is a standard furnace rating test, so even a future validated E119 comparison does not validate a WUI wildfire survival duration or comparative wildfire marketing claim.