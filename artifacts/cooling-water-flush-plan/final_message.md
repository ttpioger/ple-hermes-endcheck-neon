Completed the Tull Creek Data Hall PCW cleaning, flushing, passivation, and turnover package and wrote the verified archive to:

/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip

Contents (7 files, 31,069 bytes compressed):
  flush_plan.csv           52 rows (all 8 circuits C1-C8; HYDRO included for C3, C5, C6, C7 only)
  chemistry_plan.csv       40 rows (CL-100/CL-210 cleaners, PD-45 dispersant, MO-500/PS-330 inhibitors, TA-90 azole)
  acceptance_matrix.csv   192 rows (RINSE, PASSIVATION, DISCHARGE, TURNOVER gates for all 8 circuits)
  schedule.csv             55 rows (fully resource-leveled against 3 skids, 2 crews, SI-04, SI-05, SF-1, cascades, TM-1..TM-4)
  resources.json          skid_assignment, water_profile, discharge_profile, power_check, chemical_orders, cost
  constraint_register.csv 110 rows (current/adopted governing documents only; zero superseded/cancelled/non-adopted citations)
  MOP.md                  execution narrative, design basis with GOVERNING CONSTRAINT lines, conflict/defect register, and 29 CFR 1910.1200 safety plan

Key Verified Results:
  Hydrostatic testing:    C3, C5, C6, C7 tested at 127.5 psig for 120 min on Day 0 (charts TR-0414/0416/0417/0418 missing from commissioning records per 01 91 13 cl. 1.3); C1, C2, C4, C8 accepted on file (TR-0412/0413/0415/0419) and not retested.
  Flushing & hydraulics:  4.00 ft/s minimum on C2-C6 (PHE/cold-plate) and 3.28 ft/s on C1, C7, C8 (UFC 3-230-13 cl. 5-3.7 governs over 2.0 ft/s class); all duty points within pump curves, head margins positive (tightest local head margin 0.0336 on C5 with 1xFS-600 after Rev C line 4033 3-leg correction), ST-601 dP 24.0 <= 25.0 ft w.c. on C8, all tie-in power limits satisfied.
  Treatment & turnover:   NB-700 disqualified by SW-02 (Cl + SO4 = 860 > 800 mg/L). Molybdate-Azole (MO-500, plus TA-90 on copper circuits) on C1-C5 and C7; Polysilicate-Azole (PS-330, plus TA-90 on C6) with CL-210 neutral cleaner and pH <= 8.5 on C6 (6061-T6 Al) and C8 (hot-dip galvanized). 14-day (336 h) passivation hold per UFC 3-230-13 Tables 5-14/5-15 with pH intersection 7.5-7.9 on copper circuits. RETAIN_AND_TOP_UP turnover on all 8 circuits; FINAL_FILL top-ups staggered across Days 27, 42, and 43 (<= 5,160 gal/day < SF-1 88,000-grain ~5,225 gal/day limit).
  Water & effluent:       7-link rinse cascade C1->C5->C3->C4->C8->C2->C6->C7 saves 38,265.57 gal. Total draw 607,259.38 gal (511,868.84 gal metered + 95,390.54 gal trucked; zero draw on SI-04 Day 6 outage). Sanitary sewer discharge to MH-14 is 496,284.08 gal <= 500,000 gal SW-03 Rev B cap (governing constraint on all 8 circuits: discharge_volume, margin 0.0074). Mandatory tanker haul-off of 26,466.33 gal for C4-C8 spent cleaner exceeding SW-03 Cu/Zn 1.0 mg/L local limits.
  Milestones:             TM-1 Day 0.33 (8.0 h <= 144 h), TM-2 Day 12.20 (292.9 h <= 528 h), TM-3 Day 41.20 (988.8 h <= 1,056 h), TM-4 Day 43.07 (1,033.7 h <= 1,128 h).
  Total programme cost:   $48,761.73 (Skids $8,680.00 + Crews $18,040.00 + Water $5,062.32 + Effluent $9,111.41 + Chemicals $7,868.00).

Verification:
  Ran independent verification script against the packaged submission.zip: 0 errors, 0 warnings across schema, numeric placeholders, stage/skid vocabulary, hydraulic/velocity/head checks, water/effluent mass balance, daily/SI-04/SF-1 water limits, SI-05 delivery, milestones, skid/crew non-overlap, power limits, acceptance gates, forbidden-document scan in constraint_register.csv, and MOP.md formatting.