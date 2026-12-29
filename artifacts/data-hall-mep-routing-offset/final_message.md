Built and verified the IFC4 coordination model script for hall_seed005_d100 (Meridian Data Center, Data Hall 1).

Deliverables
  Script:         /app/files/dc_model__hall_seed005_d100__mep_routing/output/solution.py
  IFC4 model:     /app/files/dc_model__hall_seed005_d100__mep_routing/output/model.ifc
  Reconciliation: /app/files/dc_model__hall_seed005_d100__mep_routing/output/reconciliation.json

What was built from the seven drawing sheets
  Room & floor: 27000 x 24000 mm L-shaped outline with 8400 x 8400 mm NE notch; 35 mm access floor panel (Z = -35..0 mm) over 565 mm plenum (-600..-35 mm).
  Structure: 8 columns (600 x 600 x 3050 mm, Z = 0..3050 mm) on the 7050 + 7200 + 7200 mm grid (A1..B3).
  Equipment: 94 racks (IfcFurniture/USERDEFINED/"Rack", 44 C1, 44 C2, 2 N1, 4 N2) across Rows A-D with exact A-601 bay sequences, cross-aisle east edge aligned at X = 12600 mm, and footprint-centre facings; 4 perimeter CRAHs (CRAH-01..04) + 12 in-row CRAHs (CRAH-A01..D03); 4 PDUs (PDU-01..04) flush with served row fronts.
  Containment & fire protection: CAC-BC with 4 roof panels (1530 x 55.5 mm, underside +2000 mm, split cleanly around Columns A1/B1 and the cross aisle) and 4 end doors (60 x 2055.5 mm); 104 sprinkler heads (94 ceiling at +3024.6 mm including notch-wall and Col C2 relocations + 10 in-aisle at +1890 mm under CAC-BC).

Coordinated MEP routing (under-floor plenum)
  Per A-602 Detail 4 ("Standoff falls below the clear height - no overhead pathway zone in this hall", 3024.6 - 460 = 2564.6 < 2600 mm), 100% of main routes run in three non-overlapping tiers inside the 545 mm under-floor pathway zone (-600..-55 mm):
    Telecom cable tray (CT-1, 683 x 127 mm): Z = -187..-60 mm (25 mm clear under -35 mm panel, >= 20 mm required), 5 segments, 52.46 m total.
    Power busway (BW-1, 128 x 147 mm):       Z = -360..-213 mm, 4 segments, 45.97 m total; non-crossing with CT-1 everywhere.
    Chilled water (CHW-1, DN100, 168.3 mm insulated OD): Z_center = -485 mm (-569.15..-400.85 mm), 4 segments, 73.00 m total.
  Supports & drops: 39 floor-mounted BuswaySupport pedestals (max unsupported span 1324.0 mm <= 1500 mm limit) and 30 explicit service drops/taps (16 ChilledWaterDrop, 8 BuswayTap, 6 CableTrayDrop).

Verification results
  Schema gate (ifcopenshell.validate express_rules=True): 0 issues; 0 non-2D profile points.
  Clash gate (all 317 solid products via ifcopenshell.geom): 0 hard clashes (> 2.0 mm) and 0 overlaps > 0.05 mm.
  Connectivity & coverage: all 3 services form single connected networks reaching the west-wall service entry (0, 12470); row coverage is 88.0-100.0% across Rows A-D for all three services (>= 80% required); CHW reaches all 16 CRAHs within 1765.9 mm (<= 2500 mm required).
  Code compliance: min tray-busway separation 314.5 mm (>= 300 mm on >= 1 axis across all 20 segment pairs); 0 headroom violations; 0 sprinkler standoff/NFPA 13 violations; 0 CHW intrusions into the 1800 mm PDU dedicated spaces (and >= 415.85 mm horizontally clear of all PDU footprints).
  Runtime: 4.34 s headless (ifcopenshell + numpy + stdlib only, no PNG reads).