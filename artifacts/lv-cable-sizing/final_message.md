Deliverable written and verified:
/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip (48,010 bytes, 5 top-level files: wire_schedule.csv, E-621_wire_schedule.dxf, calc_book.xlsx, design_basis.md, constraint_register.xlsx).

Key engineering results and verification summary:

1. Codes of record and basis:
   - Adopting document: UFC 1-200-01 (1 Sep 2022, Change 4 of 17 Dec 2024), adopting IBC 2024 and directing NFPA 70 references to UFC 3-501-01 (27 Nov 2024), citing NFPA 70 2023 edition (fixed at design start 14 Jul 2025 per G-001).
   - Governing supplements: UFC 3-520-01 (16 Jan 2025), NSA-WR EDS-26 Rev 4 (12 Jun 2026), Specs 26 05 19 / 26 05 33 / 26 24 16, Cascadia Wire Engineering Data 2026-1. Precedence: most restrictive limit governs; EDS-26 Rev 2, E-601 Rev A, Meridian Cable datasheet, and E-401 fire alarm circuits excluded.
   - Ampacities computed under engineering supervision per NFPA 70 Art. 310 (Cascadia heat balance for interior raceway and roof tray; EDS-26 5.3 Neher-McGrath for DB-1 and DB-2).

2. Environmental and thermal parameters:
   - Outdoor dry-bulb: 42 C (NOAA USW00003145 max DLY-TMAX-NORMAL 106.8 F = 41.56 C, rounded up); roof ambient: 46 C (+4 K); solar irradiance: 1030 W/m2 (dT_s = 14.05 K).
   - Earth ambient: 27.45 C (NOAA annual mean DLY-TAVG-NORMAL 24.45 C + 3 K; Apr-Jun probe log rejected).
   - Backfill thermal resistivity: 0.60 K.m/W (GEO-4210-T 2.2 fluidized thermal backfill; native soil 0.95 K.m/W rejected); concrete encasement: 0.55 K.m/W; load factor: 1.00.
   - Interior ambients (M-501-C): 45 C for F-01, F-03, B-11..B-15; 40 C for remaining interior circuits.

3. Service entrance, duct banks, tray, and voltage drop:
   - SE-1 sized to MSB-1 2000 A main bus ampacity: 6 sets x 500 kcmil CU + 4/0 CU EGC per set in DB-1 ducts D1, D2, D5, D6, D9, D10 (348.11 A/set x 6 = 2088.7 A >= 2000 A; hottest duct D6 mutual heating rise = 31.09 K).
   - F-10 in DB-1 ducts D4, D8 (leaving column D3/D7 vacant as a thermal barrier; D11 and D12 reserved and left empty): 2 sets x 500 kcmil AL + #1 CU EGC (302.25 A/set x 2 = 604.5 A >= 600 A; D8 mutual heating rise = 23.53 K).
   - F-05 in DB-2 ducts E1, E2, E3 (E4 reserved and left empty): 3 sets x 600 kcmil AL + 250 kcmil CU EGC (336 A/set at 75 C lug cap; E1 mutual heating rise = 1.54 K), holding DP-3 cumulative VD to 2.581% so downstream B-17 stays at #6 CU (4.928% <= 5.0%) within CMP-1's #6 lug limit.
   - Roof cable tray CT-R1: F-04 and F-12 at 2 x 4/0 AL, F-08 and F-13 at 1 x 4/0 AL (N = 18 CCCs, 171.9 A/conductor, total cable OD sum = 12.206 in including EGCs / 10.404 in phase-only <= 16.20 in limit).
   - Voltage drop starts at T-1 secondary lugs with no reset across K-13 or DP-3's integral 480-208V transformer (SE-1 evaluated at 1600 A service OCPD rating per EDS-26 2.3; F-06 includes +6% transformer loss load at 287.26 A). All feeder chains <= 2.777% (<= 3.0%), all branch/branch-classified circuits <= 2.347% individual (<= 3.0%) and <= 4.928% cumulative (<= 5.0%), fire pump F-03 at 1.339% running (<= 5.0%) and 2.713% locked rotor (<= 15.0%).
   - Standardisation: 4 distinct large sizes > #1 AWG (4/0, 300 kcmil, 500 kcmil, 600 kcmil; 5 distinct large size-material SKUs <= 5 limit).

4. Installed cost and verification:
   - Total installed conductor length: 40,888 ft (30,251 ft phase + 10,637 ft EGC >= 38,000 ft), earning the 6% campus quantity break (-$5,976.84).
   - Installed cost total: $151,024.47 ($97,239.10 material + $53,785.37 labor), composed of $93,637.17 net conductors, $9,671.70 terminations (90 set-ends), and $47,715.60 interior rigid steel conduit (4,257 ft).
   - Independent extraction audit confirmed exact $0.00 cost reconciliation across wire_schedule.csv, calc_book.xlsx (stored values only, no formulas), and design_basis.md; all 32 circuits verified on E-621_wire_schedule.dxf; and 122 atomic single-clause rows in constraint_register.xlsx.