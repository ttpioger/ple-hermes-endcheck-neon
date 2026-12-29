Completed the electrical device takeoff and priced bill of materials for Meridian Data Center, Phase 1, Data Hall 1 (ec_0205_d100) and wrote the final deliverable to:

  /filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip

Contents verified inside output/submission.zip:
  - takeoff.csv   (17 type marks, 242 total scheduled devices; R8 = 0, F6 = 0)
  - locations.csv (141 rows aggregated by sheet, type_mark, grid_bay, condition)
  - bom.csv       (83 attribution rows across 32 (type_mark, condition) pairs + 17 (PURCHASE)/(STOCK) rows)
  - register.csv  (all 23 clauses E-01 through E-22 mapped to governing project documents)
  - basis.md      (counting conventions C1-C9, per-sheet derivations, ADD-02/Rev 2 governance, unresolved symbols, condition split, assemblies and spec clauses, mounting heights, spare-stock/carton method, and totals)

Takeoff Summary (242 devices across 15 active type marks):
  R1: 51  (19 DRY-STUD, 19 DRY-MASONRY, 10 RATED-2HR, 3 DAMP; reflects ADD-02 deleting 4 R1 in E-201 Bay A1 cloud)
  R2:  8  (6 DRY-STUD, 2 DRY-MASONRY; reflects ADD-02 adding 2 R2 at 1st and 2nd deleted positions from south on E-201)
  R3:  8  (7 DRY-STUD, 1 DAMP)
  R4:  6  (6 IG)
  R5: 32  (4 DAMP drawn on E-201 Entry Vestibule + 28 DRY-STUD per Keynote <2> for 28 CRAH units on A-101/M-101 Rev 2)
  R6:  4  (4 EMERGENCY)
  R7:  6  (6 ACCESS-FLOOR per Keynote <3> for PDU-01 through PDU-06)
  R8:  0  (no instance on any plan)
  J1: 38  (5 DRY-STUD, 18 DRY-MASONRY, 13 RATED-2HR, 2 DAMP)
  P1:  7  (3 DRY-STUD, 1 RATED-2HR, 3 DAMP)
  F1: 12  (8 DRY-MASONRY per Keynote <1> North/South column bays + 2 RATED-2HR & 2 DRY-STUD per Keynote <4> egress doors D-01, D-02, D-04, D-05)
  F2:  4  (1 DRY-STUD, 2 RATED-2HR, 1 DAMP)
  F3:  3  (1 DRY-STUD, 1 DRY-MASONRY, 1 RATED-2HR)
  F4:  6  (6 CEILING)
  F5: 30  (30 ACCESS-FLOOR: 25 on E-211 + 5 on E-232/E-233)
  F6:  0  (no instance on any plan)
  D1: 27  (27 CEILING: 25 on E-211 + 1 on E-231 + 1 on E-232; Div 26 install-only per 28 31 76 1.3)

Unresolved Symbols Excluded (0 quantity carried, documented in basis.md):
  1. E-232, Detail 9 (PDU Gallery - 2 of 7), Grid Bay A4 (x = 25.20 m, y = 5.28 m): diamond-inside-square symbol not in E-001 legend.
  2. E-233, Detail 13 (PDU Gallery - 6 of 7), Grid Bay C4 (x = 25.20 m, y = 18.72 m): diamond-inside-square symbol not in E-001 legend.

Pricing & Verification:
  - Basket Total (sum of attribution rows, required work quantities priced at each item's required-quantity band): $17,933.05
  - Purchase Total (5% owner spare stock rounded up to whole price-list cartons, priced at the same required-quantity band rates): $21,116.30
  - Verified by automated pixel/template detection + full-sheet visual overlay inspection across all 8 device plans (E-201..E-204, E-211, E-231..E-233), residual dark-blob audit (zero uncounted symbols), A-102 spatial overlay, and full programmatic schema/reconciliation/pricing audit against all 23 criteria clauses.