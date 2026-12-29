Deliverable written and verified:
/app/files/frontier__DCBim__p6_002/submission/model.ifc (166 IFC4 STEP entities, 43 unique IFC GlobalIds, 10,836 bytes)

Building Program & 3D Massing (all 7 footprints are 4-vertex CCW axis-aligned rectangles, extruded as IfcExtrudedAreaSolid in metres with real IfcBuildingStorey entities and DCD_Layout psets):
  DH_P1 (data_hall, Phase 1): [96, 174] x [20, 80] = 4,680 m2, aspect 1.30, 2 storeys (0.0, 5.0 m), H = 10.0 m, GFA = 9,360 m2
  DH_P2 (data_hall, Phase 2): [86, 172] x [200, 254] = 4,644 m2, aspect 1.59, 2 storeys (0.0, 5.0 m), H = 10.0 m, GFA = 9,288 m2
  SUB   (substation, Phase 1): [248, 288] x [179, 205] = 1,040 m2, 1 storey (0.0 m), H = 5.0 m
  GEN   (generator_yard, Phase 1): [274, 300] x [236, 260] = 624 m2, 1 storey (0.0 m), H = 3.5 m
  CTP   (cooling_plant, Phase 1): [210, 242] x [235, 261] = 832 m2, 1 storey (0.0 m), H = 3.5 m
  BRM   (berm, Phase 1): [176, 301] x [226, 231] = 625 m2, 1 storey (0.0 m), H = 10.0 m
  RET   (stormwater_retention, Phase 1): [206, 301] x [19, 45] = 2,470 m2, 1 storey (0.0 m), z in [-0.3, 0.0], H = 0.0 m

Networks & Graph (embedded in DCD_Networks.json on IfcSite):
  ROAD_P1 (Phase 1, 6.0 m): (182,0) -> (184,175) -> (224,220.5) -> (274,220.5), length 285.59 m (single south frontage entrance, routed through central upland corridor)
  ROAD_P2 (Phase 2, 6.0 m): (184,175) -> (182,205), length 30.07 m
  MV_UTIL (Phase 1): (320,195) -> (289,178) -> (248,178), length 76.36 m
  MV_P1   (Phase 1): (248,178) -> (196,166) -> (174.5,80), length 142.01 m
  MV_P2   (Phase 2): (248,178) -> (172.5,201), length 78.93 m
  Graph: 9 nodes (all 7 buildings + GATE + UTILITY), utility_feed (MV_UTIL), power_feed (MV_P1, MV_P2), and vehicle_access edges. All three MV lines meet at exact shared junction (248, 178) 1.0 m outside SUB and avoid both wetlands and all building interiors.

Local Round-Trip Verification Results (parsed back from submission/model.ifc, checking both Phase 1 standalone and Full build-out):
  IFC4 STEP / semantic checks: PASS (166 entities, exact IFC4 attribute counts matched against docs/example.ifc, SI METRE units, Body/SweptSolid context, storeys, GFA within 0.0%, no BoundingBox, scene extent 215 x 242 m)
  Lot-line setbacks (>= 18 m): 19.0 m min across all 7 buildings (including exempt BRM and RET)
  Lot coverage (<= 15.1%): Phase 1 = 8.009%, Full = 13.192%
  Hazard separation (GEN >= 28 m from occupied): 31.0 m min
  Wetland clearances (>= 8 m): buildings >= 10.0 m; road pavement edges >= 14.31 m; MV crosses no wetlands
  Apparatus access (<= 18 m): 15.5 m max (Phase 1 and Full)
  Stormwater retention (>= 11.8% impervious): 2,470.0 m2 provided vs 1,618.2 m2 required (1,692.0 m2 even if berm counted)
  Acoustic noise (<= 42.35 dB(A)): Phase 1 R1 = 36.52 / R2 = 38.38 dB(A); Full R1 = 37.04 / R2 = 38.40 dB(A)
  3D visual screening of GEN (eye height 1.7 m): all 100/100 dense 3D rays from R1 and R2 blocked by BRM alone in Phase 1 and Full with >= +6.53 m height margin
  MV plausibility & phasing: Phase 1 MV = 218.37 m (> 194.56 m centroid distance); no cross-phase building crossings
  Weighted objective (1.0*MV + 0.3*road): Phase 1 = 304.05 (cap 314.0); Full = 391.99 (cap 473.0, reference 454.7)

Note: This is a blind evaluation with no live oracle or ifcopenshell binary in the workspace; all checks were verified using an independent STEP/IFC4 round-trip parser and pure-Python 2D/3D verifier.