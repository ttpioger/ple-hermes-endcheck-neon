Signed technical disposition saved to:
/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx

Document details:
  Dated: 10/10/2025 (rev A, 9 pages, visually verified via rendered PDF/PNG)
  Letterhead: The CFD Mechanical Engineer, LLC (The CFD ME), Tucson, AZ
  Signed & stamped: Gordon Selby, PE (AZ PE #48213) and Marguerite Falk, PE (AZ PE #42798)
  Stamp boundary: CFD thermal analysis only. Fire-resistance rating certified separately by others.

Headline disposition and verified findings:

1. Residual plateau diagnosis and steady-solution existence
   - Attempt 3 (SLURM Job 41304, log.solve_20251009_attempt3.txt) entered a periodic limit cycle after iteration 400 (Ux initial residual 3.24e-4 to 7.83e-4 dimensionless; p initial residual 2.02e-5 to 2.86e-5 dimensionless; probe 0 oscillating ~40 K in T and ~2.4 m/s in Uz).
   - Root cause: physical buoyant-plume puffing instability, not convergence stalling or solver noise.
   - Expected (Cetegen-Ahmed, D = 3.0 m, Modeling Standard rev 4 Sec. 4): 0.87 Hz and 1.15 s (unrounded 0.8660 Hz and 1.1547 s).
   - Observed in Attempt 3: 1.15 s period, corresponding to 0.87 Hz frequency (1 / 1.15 s = 0.8696 Hz).
   - Closeness: within 0.41% of unrounded analytical theory (-0.41% on period, +0.41% on frequency; 99.59% match), and 0.00% difference at two-decimal reporting precision.
   - Steady solution: None exists. All three of Mulshi's recommendations are rejected; Attempt 4 is halted.

2. Delivered setup audit vs. firm standards (Modeling Standard rev 4)
   - Conforming: fluid thermo (hePsiThermo / reactingMixture / sutherland / janaf); fireFoam binary; velocity profile of atmBoundaryLayerInletVelocity.
   - Partial / requires update: companion atmBoundaryLayer* turbulence BCs (switch from RAS k/epsilon to LES-consistent fields); EDC combustion (remove every-5-outer-iteration freeze; solve every time step); probes (add z = 0.75 D* = 2.82 m Pope TKE probe, exposed-face flux/T, tie/mid-panel solid T, and post-startup wall y+).
   - Non-conforming: steady SIMPLE override via pimpleControl; delivered controlDict; RAS kEpsilon turbulence (must be LES — WALE preferred per Sec. 5, or Dynamic Smagorinsky); fvDOM single-band greyMeanCombustion (must be 2 wavelength bands split at 2.5 um for 1200-1700 K per Sec. 3.4 / Appendix A, plus cavity radiation with emissivities 0.90 concrete / 0.25 steel); single-region fluid-only execution on the 5-cellZone mesh (must be 5-region coupled chtMultiRegion* CHT with temperature-dependent solid properties per Sec. 3.5 and Sec. 6, and tie-concrete mesh refinement audited/remediated from L7 = 31.25 mm vs. L6 = 62.5 mm [2x] to >= 4x per Sec. 6).

3. Authorized transient controlDict, reference dictionary, and diff against Mulshi
   - Governing reference dictionary: /Firm/Standards/Reference_Cases/fireFoam_transient_controlDict.txt (sets maxDeltaT = 0.01 s, initial deltaT = 0.001 s, startFrom = latestTime, writePrecision = 8).
   - Largest allowable writeInterval (>= 25 samples/period): 0.0461 s (from unrounded 1.1547 s / 25 = 0.046188 s, floored to 4 decimals = 25.05 samples/period; nearest 0.0462 s drops to 24.99 < 25; rounded T = 1.15 s gives 0.0460 s; reference dict 0.1000 s yields only 11.55 samples/period).
   - Shortest allowable endTime (8.00 s startup clearing + 20 puffing cycles): 31.10 s (unrounded 8.00 s + 23.0940 s = 31.0940 s, rounded up to 2 decimals to strictly cover >= 20 full exact cycles; nearest 31.09 s; rounded T = 1.15 s gives 31.00 s).
   - All 9 differing entries vs. Mulshi's delivered Case/system/controlDict (tabulated side by side in Section 3.3): startFrom (latestTime vs. startTime), endTime (31.10 s vs. 2000 iterations), deltaT (0.001 s vs. 0.01 s fixed), writeControl (adjustableRunTime vs. timeStep), writeInterval (0.0461 s vs. 100 steps), writePrecision (8 vs. 6), adjustTimeStep (yes vs. no), maxCo (0.9 dimensionless vs. omitted), maxDeltaT (0.01 s vs. omitted).

4. Mesh provenance, verification scope, and carry-forward elements
   - Attempt 3 ran on the 11,214,862-cell production multi-region mesh (log.snappyHexMesh_20251009.txt, borrego/41287, OAS-WUI-01_revC, z_top = 40.0 m, 5 cellZones) — not the 11,196,000-cell fluid-only study fine grid (case_fine, z_top = 60.0 m, 1 cellZone).
   - Verification covers: production checkMesh quality (Mesh OK.); plume-core D*/dx = 7.52 (within 5-10); and fluid-only Pope TKE = 84% (>= 80%) on the separate study mesh only.
   - Verification does NOT cover: Pope TKE on the production conjugate mesh, conjugate wall/cavity/tie thermal resolution, Sec. 6 tie-interface 4x refinement compliance (currently 2x: 31.25 mm vs. 62.5 mm), post-startup wall y+, coupled CHT interface conservation, GCI (prohibited for LES per QA Verification Standard rev 3 Sec. 4 & 6), or uncontracted revD geometry.
   - Carry-forward inlet settings (atmBoundaryLayerInletVelocity): Uref = 8.0 m/s (Case 3.1-B; matrix 5.0, 8.0, 12.0 m/s), Zref = 6.1 m (20 ft SOW reference), z0 = 0.03 m, d = 0.0 m, flowDir = (cos(240 deg), sin(240 deg), 0) (matrix 240 deg and 270 deg), T_amb = 308.15 K (35.00 C), with LES-compatible companion atmBoundaryLayer* turbulence BCs.

5. Cost, projection-basis audit, and Attempt 3 consumption
   - Linear-scaled solver wall clock from case_fine (40.00 s in 5 h 45 min = 6.96 s/h): 4 h 28 min for one authorized case (31.10 s; identical at 31.09 s; 4 h 27 min at 31.00 s) and 26 h 49 min for the 6-case SOW Sec. 3.1 matrix (no restart discount; solver wall clock only, excluding queue wait, burst latency, staging, 3 h 12 min meshing, and post-processing).
   - Firm projection basis (M. Falk, 10/09/2025) CANNOT be met: fails on fixed mesh (Point 1a/2: production V_min = 3.02e-6 m^3, L_min ~ 14.5 mm vs. case_fine V_min = 1.936e-3 m^3, L_min ~ 124.6 mm), fixed solver stack (Point 1b: fluid-only vs. 5-region CHT + 2-band fvDOM), and fixed core count (Point 1c: case_fine core count unrecorded on borrego + cloud burst vs. 64 internal cores in Attempt 3).
   - Time step and Courant margin: case_fine already hit Max Co = 0.90 against maxCo = 0.9 (0.00 headroom) at average deltaT = 0.0022 s (4.55x below non-binding maxDeltaT = 0.01 s). Moving onto cells 4.0x to 8.62x finer near the wall/cavity (and 12.0 m/s wind) will compress deltaT well below 0.0022 s. Thus 4 h 28 min / 26 h 49 min is only a non-binding optimistic lower-bound floor; a timed 8.00 s pilot on the actual production CHT mesh at the fixed production core count is required before committing schedule or cloud-burst budget.
   - Attempt 3 consumed 6 h 41 min wall clock (424.3 user CPU-hours on 64 cores; 3.14 GiB/rank) — 1.49x (+2 h 13 min) over one projected authorized case — for 0.00 s of valid LES time. Zero flow or thermal fields from Attempt 3 are usable downstream; only diagnostic puffing confirmation, memory/decomposition sizing data, compliant setup elements, and the QA audit log carry forward.