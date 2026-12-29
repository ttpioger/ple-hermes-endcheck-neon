Delivered the Building A2 lateral package (roof deck diaphragm, chords, collectors, and precast shear wall connections) to:

/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip

Archive contents (exact 5 deliverables):
1. lateral_schedule.xlsx (24,787 bytes) — all 9 worksheets matching template headings, zero blanks/placeholders, ASD (0.6W) magnitudes at mesh level L2 (H = 5.0 ft)
2. diaphragm_plan.dxf (96,616 bytes) — building-grid coordinates in feet, all 7 required layers (S-DIAP-SHEAR, S-DIAP-ZONE, S-WALL-REAC, S-CHRD, S-COLL, S-ANNO-TEXT, S-GRID), both TRANSVERSE and LONGITUDINAL plan views drawn and labelled, ASD (0.6W) noted on the face
3. constraint_register.xlsx (13,352 bytes) — sheet Register, 105 audited rows citing only governing (non-superseded) documents and verbatim clauses with <= 8 numeric tokens per row
4. calculations.pdf (25,566 bytes) — 6 pages, 8.5 x 11 in portrait, ASD (0.6W) face notice, vector roof plan schematic, wind pressures, parapet/screen-wall cantilever transfer, as-built pier stiffness take-off, VE-1 verification, L1/L2/L3 mesh convergence, diaphragm shears, chord forces, shear wall/connection design, drift checks, and cost summary
5. design_basis.md (9,327 bytes) — required 9-item parameter table, 6-line governing scenario table, and prose resolution of all conflicts across issued and superseded documents

Key design & verification summary (all quantities ASD 0.6W, Level L2):
- Governing wind basis: 2021 IBC / ASCE 7-16, Risk Category III, V = 115 mph, Exposure C, Kd = 0.85, Kzt = 1.19 (TS-2026-02), Ke = 0.8671 (zg = 3,940.0 ft NAVD 88 per ALTA-2025-77), q_h(28 ft) = 28.75 psf, q_p(31 ft) = 29.37 psf, q_p(36 ft) = 30.31 psf (screen wall on N108-N111 per SR-2026-118 & 2026 IFC).
- As-built geometry: 39,600 sf net roof area (generator yard re-entrant notch + 40 x 30 ft mechanical well); 63 precast panels / 73 active piers including post-erection field-cut opening S14-O1 in panel S14 (2.50 ft west leg retained, 1.50 ft east leg omitted per §5.4).
- DIAPH-MT 1.0 verification: VE-1 reproduced exactly (240 elements / 273 nodes, 20.00 kips resultant, 10.00 kips reactions, 185.23 plf max shear, 2.571 kips max chord force, 0.1669 in max Y displacement).
- Mesh convergence (Wall W reaction in W01): L1 = 46.179 kips (396 elems), L2 = 46.363 kips (1,584 elems), L3 = 46.455 kips (6,336 elems); L2-to-L3 relative change = 0.198% (<= 5.0% limit).
- Roof deck selection (4 distinct types <= 4 max; Z22 G' x 1.15 for 4 ft span): D22-36/4-2 (Z11, Z13, Z22, Z23), D22-36/4-4 (Z21, Z31, Z42), D22-36/7-4 (Z32, Z33, Z41, Z43), D18-36/7-4 (Z12). Max zone shear DCR = 0.866.
- Chords & collectors: C-E2 = PL12x1, K-N2 = PL4x3/8, all other 10 lines = PL3x3/8. All tension/compression forces well within KRS-CH allowables.
- Panel connections & stability: All 63 panels satisfy B1 base shear <= 1.40 kip/ft (governing E201: 13.65 <= 14.00 kips); 141 E1 embeds; 8 T1 base tie-down assemblies (N201, N202, N204, E201-E204, N112).
- Deflections: Max relative diaphragm deflection X = 0.3567 in, Y = 0.5310 in (<= 0.55 in limit); max pier drift = 0.0407 in (<= h/400 = 0.8400 in).
- Total installed cost: $206,041.24 (Deck $141,300.00 + Chords/Collectors $19,056.24 + Embeds $26,085.00 + Tie-Downs $19,600.00), $103,958.76 below the $310,000.00 cap.