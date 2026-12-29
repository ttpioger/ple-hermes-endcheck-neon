#!/usr/bin/env python3
"""Coordinated IFC4 BIM model builder for Data Hall 1 (hall_seed000_d000).

Rebuilds the architectural/structural/MEP background from the 7-sheet drawing set
(A-101, A-301, A-601, A-602, M-101, E-101, F-101) and routes the three building
services (CT-1 telecom cable tray, BW-1 power busway, CHW-1 chilled-water pipe)
clash-free, fully connected, and code-compliant.

Usage:
    python3 output/solution.py [out_ifc_path]
"""

import hashlib
import json
import os
import sys
import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.guid


# ---------------------------------------------------------------------------
# Deterministic IFC GlobalId helper
# ---------------------------------------------------------------------------
def det_guid(key: str) -> str:
    h = hashlib.md5(f"dc_model:hall_seed000_d000:{key}".encode("utf-8")).hexdigest()
    return ifcopenshell.guid.compress(h)


def tile_address(x_mm: float, y_mm: float) -> str:
    """Convert SW corner (x, y) in mm on 600 mm grid to Excel-style tile ref."""
    col = int(x_mm // 600.0) + 1
    row = int(y_mm // 600.0) + 1
    letters = ""
    c = col
    while c > 0:
        c, rem = divmod(c - 1, 26)
        letters = chr(ord("A") + rem) + letters
    return f"{letters}{row:02d}"


# ---------------------------------------------------------------------------
# Hall constants reconciled from sheets A-101, A-301, A-601, A-602, M-101,
# E-101, and F-101 (all dimensions in millimetres)
# ---------------------------------------------------------------------------
ROOM_W = 27000.0
ROOM_D = 21000.0
TILE_PITCH = 600.0

FF_ELEV = 0.0
ACCESS_FLOOR_THK = 35.0          # z in [-35, 0]
STRUCT_SLAB_TOP = -900.0         # plenum void [-900, -35] = 865 mm
UNDERFLOOR_TOP_CLEAR = 20.0      # ANSI/TIA-942-B 8.6.2 -> max z = -55 mm
SOFFIT_ELEV = 3600.0
MIN_CLEAR_HEIGHT = 2600.0        # ANSI/TIA-942

SPRINKLER_CEILING_DROP = 25.4    # A-301 Section 1: deflector 25.4 below soffit -> 3574.6
SPRINKLER_CEILING_DEFLECTOR = SOFFIT_ELEV - SPRINKLER_CEILING_DROP  # 3574.6 mm
SPRINKLER_STANDOFF = 460.0       # keep clear below every deflector -> max overhead z <= 3114.6
SPRINKLER_RADIUS = 25.0          # 50 mm diameter head representation

# Structural columns: 6 columns, 600 x 600 mm, FF (0) to soffit (3600)
COL_SIZE = 600.0
COLUMNS = [
    ("COL-A1", "A-1", 8400.0, 8400.0),
    ("COL-B1", "B-1", 16800.0, 8400.0),
    ("COL-C1", "C-1", 25200.0, 8400.0),
    ("COL-A2", "A-2", 8400.0, 16800.0),
    ("COL-B2", "B-2", 16800.0, 16800.0),
    ("COL-C2", "C-2", 25200.0, 16800.0),
]

# Cabinet rows (A-101 & A-601):
# Row start x = 1800 mm (tile D). Common east edge of cross aisle CA = 11400 mm (tile 19).
ROW_START_X = 1800.0
CA_EAST_X = 11400.0
CAB_DEPTH = 1200.0
CAB_HEIGHT = 2000.0
CAB_WIDTH_C1 = 600.0
CAB_WIDTH_N1 = 800.0

ROW_SPECS = [
    ("A", 3000.0, "SOUTH", ["4C1", "CU", "3C1", "N1", "3C1", "CU", "CA", "6C1", "SP", "CU", "5C1"]),
    ("B", 6000.0, "NORTH", ["4C1", "CU", "5C1", "2N1", "CU", "CA", "7C1", "SP", "CU", "5C1"]),
    ("C", 8400.0, "SOUTH", ["3C1", "CU", "6C1", "2-600", "CU", "CA", "N1", "4C1", "CU", "SP", "C1", "2-600", "3C1"]),
    ("D", 11400.0, "NORTH", ["4C1", "CU", "3C1", "2N1", "2C1", "CU", "CA", "7C1", "SP", "CU", "5C1"]),
    ("E", 13800.0, "SOUTH", ["4C1", "CU", "5C1", "N1", "C1", "CU", "CA", "6C1", "SP", "CU", "5C1"]),
    ("F", 16800.0, "NORTH", ["4C1", "CU", "5C1", "2-600", "CU", "CA", "2N1", "5C1", "SP", "-600", "CU", "4C1"]),
]

# Perimeter CRAHs (A-601 & M-101): tiles B01, P01, AC01, AQ01; 1200 W x 900 D x 2000 H; NORTH
PERIM_CRAH_W = 1200.0
PERIM_CRAH_D = 900.0
PERIM_CRAH_H = 2000.0
PERIM_CRAHS = [
    ("CRAH-01", "B01", 600.0, 0.0),
    ("CRAH-02", "P01", 9000.0, 0.0),
    ("CRAH-03", "AC01", 16800.0, 0.0),
    ("CRAH-04", "AQ01", 25200.0, 0.0),
]

# PDUs (A-601 & E-101): 762 W x 813 D x 1959 H, x_min = row_east_end + 1800, front flush with row front
PDU_W = 762.0
PDU_D = 813.0
PDU_H = 1959.0
PDU_DEDICATED_ABOVE = 1800.0     # NEC 110.26(E) -> z in [1959, 3759]
PDU_WORKING_FRONT = 900.0        # NEC 110.26(A)

# Cold-Aisle Containment (A-101, A-301 Detail 3, A-602):
# CAC-BC centered at y=7200, CAC-DE centered at y=12600
# Two roof panels per aisle: West [1800, 10200], East [11400, 19800]
# Width 1400 mm (1200 aisle + 100 overhang each side), underside 2000 mm, thickness 55.5 mm
# Four end doors per aisle: 60 mm thick x 1400 mm wide x 2055.5 mm tall
CAC_ROOF_W = 1400.0
CAC_ROOF_THK = 55.5
CAC_ROOF_UNDERSIDE = 2000.0
CAC_DOOR_THK = 60.0
CAC_DOOR_H = 2055.5
CAC_AISLES = [
    ("CAC-BC", "B/C", 7200.0),
    ("CAC-DE", "D/E", 12600.0),
]
CAC_SPANS = [
    ("W", 1800.0, 10200.0),
    ("E", 11400.0, 19800.0),
]

# In-aisle sprinkler heads (F-101 & A-301 Detail 3): 16 total (8 per contained aisle)
# Deflector at +1890 mm (110 mm below containment roof underside 2000 mm)
IN_AISLE_DEFLECTOR = 1890.0
IN_AISLE_DROP = CAC_ROOF_UNDERSIDE - IN_AISLE_DEFLECTOR  # 110.0 mm

# Service entry point (M-101 & E-101): West wall x = 0, y = 9900
ENTRY_X = 0.0
ENTRY_Y = 9900.0

# Pathway cross-section dimensions (A-602, E-101, M-101)
TRAY_W = 683.0
TRAY_H = 127.0
BUSWAY_W = 128.0
BUSWAY_H = 147.0
CHW_BARE_OD = 114.3
CHW_INSUL_THK = 25.4
CHW_JACKET_OD = 168.3            # M-101 Note 4: ASTM C585 jacket OD coordinated for clash
CHW_JACKET_R = CHW_JACKET_OD / 2.0  # 84.15 mm

# Service elevations (centreline Z in mm relative to finished floor 0)
# - BW-1 (Power Busway): OVERHEAD tier at z = +2900 mm (z in [2826.5, 2973.5])
#     * Clear height: 2826.5 >= 2600 mm (+226.5 mm margin)
#     * Ceiling sprinkler standoff: 3574.6 - 2973.5 = 601.1 >= 460 mm (+141.1 mm margin)
# - CT-1 (Telecom Cable Tray): UNDER-FLOOR plenum tier at z = -200 mm (z in [-263.5, -136.5])
#     * Under-panel clearance: (-35) - (-136.5) = 101.5 >= 20 mm (+81.5 mm margin)
#     * Separation from Busway: dz = 2826.5 - (-136.5) = 2963.0 >= 300 mm everywhere
# - CHW-1 (Chilled Water Pipe): UNDER-FLOOR plenum tier at z = -550 mm (z in [-634.15, -465.85])
#     * Separation below Tray: (-263.5) - (-465.85) = 202.35 mm clear everywhere
#     * Clearance above structural slab: (-634.15) - (-900) = 265.85 mm
#     * Completely clear of PDU 1800 mm dedicated space above PDU tops [1959, 3759]
BUSWAY_Z = 2900.0
TRAY_Z = -200.0
CHW_Z = -550.0


# ---------------------------------------------------------------------------
# Geometry & IFC helpers
# ---------------------------------------------------------------------------
def placement_matrix(cx_mm: float, cy_mm: float, z0_mm: float, yaw_deg: float = 0.0) -> np.ndarray:
    """4x4 placement matrix with translations in METRES (for edit_object_placement is_si=True)."""
    rad = np.deg2rad(yaw_deg)
    c, s = float(np.cos(rad)), float(np.sin(rad))
    M = np.eye(4, dtype=float)
    M[0, 0] = c
    M[0, 1] = -s
    M[1, 0] = s
    M[1, 1] = c
    M[0, 3] = cx_mm / 1000.0
    M[1, 3] = cy_mm / 1000.0
    M[2, 3] = z0_mm / 1000.0
    return M


def make_rect_solid_rep(model, body_ctx, w_mm: float, d_mm: float, h_mm: float):
    """Extruded centered rectangle [ -w/2..w/2, -d/2..d/2, 0..h ] in mm with 2D profile points."""
    p2d = model.createIfcAxis2Placement2D(model.createIfcCartesianPoint((0.0, 0.0)))
    profile = model.createIfcRectangleProfileDef("AREA", None, p2d, float(w_mm), float(d_mm))
    pos = model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)))
    zdir = model.createIfcDirection((0.0, 0.0, 1.0))
    solid = model.createIfcExtrudedAreaSolid(profile, pos, zdir, float(h_mm))
    return model.createIfcShapeRepresentation(body_ctx, "Body", "SweptSolid", [solid])


def make_cyl_solid_rep(model, body_ctx, r_mm: float, length_mm: float):
    """Extruded cylinder of radius r_mm along local +Z [0..length_mm] with 2D profile."""
    p2d = model.createIfcAxis2Placement2D(model.createIfcCartesianPoint((0.0, 0.0)))
    profile = model.createIfcCircleProfileDef("AREA", None, p2d, float(r_mm))
    pos = model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)))
    zdir = model.createIfcDirection((0.0, 0.0, 1.0))
    solid = model.createIfcExtrudedAreaSolid(profile, pos, zdir, float(length_mm))
    return model.createIfcShapeRepresentation(body_ctx, "Body", "SweptSolid", [solid])


def pipe_matrix(x0_mm: float, y0_mm: float, z0_mm: float, axis: str) -> np.ndarray:
    """Right-handed 4x4 matrix placing cylinder start at (x0,y0,z0) extruded along +X, +Y, or +Z."""
    M = np.eye(4, dtype=float)
    if axis == "+X":
        # local X=(0,1,0), local Y=(0,0,1), local Z=(1,0,0), det=+1
        M[:3, 0] = [0.0, 1.0, 0.0]
        M[:3, 1] = [0.0, 0.0, 1.0]
        M[:3, 2] = [1.0, 0.0, 0.0]
    elif axis == "+Y":
        # local X=(0,0,1), local Y=(1,0,0), local Z=(0,1,0), det=+1
        M[:3, 0] = [0.0, 0.0, 1.0]
        M[:3, 1] = [1.0, 0.0, 0.0]
        M[:3, 2] = [0.0, 1.0, 0.0]
    elif axis == "+Z":
        pass
    else:
        raise ValueError(f"Unsupported pipe axis: {axis}")
    M[0, 3] = x0_mm / 1000.0
    M[1, 3] = y0_mm / 1000.0
    M[2, 3] = z0_mm / 1000.0
    return M


def add_pset(model, product, pset_name: str, props: dict):
    pset = ifcopenshell.api.run("pset.add_pset", model, product=product, name=pset_name)
    pset.GlobalId = det_guid(f"pset:{product.is_a()}:{product.Name}:{pset_name}")
    ifcopenshell.api.run("pset.edit_pset", model, pset=pset, properties=props)
    return pset


# ---------------------------------------------------------------------------
# Row layout parser (from A-601 bay sequences)
# ---------------------------------------------------------------------------
def build_row_layout():
    """Return (racks, in_row_crahs, row_extents) from A-601 bay sequences."""
    racks = []
    in_row_crahs = []
    row_extents = {}

    for row_id, y_center, facing, seq in ROW_SPECS:
        x = ROW_START_X
        rack_idx = 0
        crah_idx = 0
        y_min = y_center - CAB_DEPTH / 2.0

        for tok in seq:
            if tok == "CA":
                x = CA_EAST_X
            elif tok == "SP":
                x += 600.0
            elif tok == "CU":
                crah_idx += 1
                tag = f"CRAH-{row_id}{crah_idx:02d}"
                in_row_crahs.append({
                    "tag": tag,
                    "row": row_id,
                    "x_min": x,
                    "y_min": y_min,
                    "w": 600.0,
                    "d": CAB_DEPTH,
                    "h": CAB_HEIGHT,
                    "facing": facing,
                    "tile": tile_address(x, y_min),
                })
                x += 600.0
            elif "-600" in tok:
                cnt = int(tok.split("-")[0]) if tok[0].isdigit() else 1
                x += cnt * 600.0
            elif tok.endswith("C1"):
                cnt = int(tok[:-2]) if len(tok) > 2 else 1
                for _ in range(cnt):
                    rack_idx += 1
                    tag = f"RACK-{row_id}{rack_idx:02d}"
                    racks.append({
                        "tag": tag,
                        "row": row_id,
                        "cab_type": "C1",
                        "x_min": x,
                        "y_min": y_min,
                        "w": CAB_WIDTH_C1,
                        "d": CAB_DEPTH,
                        "h": CAB_HEIGHT,
                        "facing": facing,
                        "tile": tile_address(x, y_min),
                    })
                    x += CAB_WIDTH_C1
            elif tok.endswith("N1"):
                cnt = int(tok[:-2]) if len(tok) > 2 else 1
                for _ in range(cnt):
                    rack_idx += 1
                    tag = f"RACK-{row_id}{rack_idx:02d}"
                    racks.append({
                        "tag": tag,
                        "row": row_id,
                        "cab_type": "N1",
                        "x_min": x,
                        "y_min": y_min,
                        "w": CAB_WIDTH_N1,
                        "d": CAB_DEPTH,
                        "h": CAB_HEIGHT,
                        "facing": facing,
                        "tile": tile_address(x, y_min),
                    })
                    x += CAB_WIDTH_N1
            else:
                raise ValueError(f"Unknown bay token: {tok}")

        row_extents[row_id] = {
            "x_min": ROW_START_X,
            "x_max": x,
            "y_center": y_center,
            "y_min": y_min,
            "y_max": y_center + CAB_DEPTH / 2.0,
            "facing": facing,
            "rack_count": rack_idx,
        }

    return racks, in_row_crahs, row_extents


def build_pdus(row_extents):
    """Build 6 PDUs: x_min = row_east_end + 1800 mm, front flush with row front face."""
    pdus = []
    for idx, row_id in enumerate(["A", "B", "C", "D", "E", "F"], start=1):
        ext = row_extents[row_id]
        x_min = ext["x_max"] + 1800.0
        facing = ext["facing"]
        if facing == "SOUTH":
            # Row front face is y_min; PDU front flush with y_min -> spans [y_min, y_min + PDU_D]
            y_min = ext["y_min"]
        else:
            # Row front face is y_max; PDU front flush with y_max -> spans [y_max - PDU_D, y_max]
            y_min = ext["y_max"] - PDU_D
        pdus.append({
            "tag": f"PDU-{idx:02d}",
            "row": row_id,
            "x_min": x_min,
            "y_min": y_min,
            "w": PDU_W,
            "d": PDU_D,
            "h": PDU_H,
            "facing": facing,
            "tile": tile_address(x_min, y_min),
        })
    return pdus


def build_sprinklers():
    """Return 63 ceiling sprinklers and 16 in-aisle sprinklers per F-101 & A-301."""
    ceiling = []
    idx = 0
    for gy in range(1500, 21000, 3000):        # 7 rows: 1500..19500
        for gx in range(1500, 27000, 3000):    # 9 cols: 1500..25500
            idx += 1
            x, y = float(gx), float(gy)
            # F-101 shows two heads near columns B2 (16800,16800) and C2 (25200,16800)
            # nudged clear of the 600x600 column corners [16500..17100] and [24900..25500]
            if gx == 16500 and gy == 16500:
                x, y = 16440.0, 16500.0
            elif gx == 25500 and gy == 16500:
                x, y = 25500.0, 16420.0
            ceiling.append({
                "tag": f"SPR-C{idx:02d}",
                "x": x,
                "y": y,
                "deflector_z": SPRINKLER_CEILING_DEFLECTOR,
                "top_z": SOFFIT_ELEV,
                "mounting": "Ceiling",
            })

    in_aisle = []
    a_idx = 0
    for cac_tag, _, yc in CAC_AISLES:
        for span_id, x0, x1 in CAC_SPANS:
            # 4 heads per 8400 mm roof panel, inset 500 mm from each end (spacing 2466.67 mm)
            xs = np.linspace(x0 + 500.0, x1 - 500.0, 4)
            for x in xs:
                a_idx += 1
                in_aisle.append({
                    "tag": f"SPR-A{a_idx:02d}",
                    "aisle": cac_tag,
                    "panel": span_id,
                    "x": float(round(x, 2)),
                    "y": yc,
                    "deflector_z": IN_AISLE_DEFLECTOR,
                    "top_z": CAC_ROOF_UNDERSIDE,
                    "mounting": "InAisle",
                })

    return ceiling, in_aisle


# ---------------------------------------------------------------------------
# MEP Routing definitions (axis-aligned straight segments, 0 mm butt joints)
# ---------------------------------------------------------------------------
def build_mep_routes():
    """Define straight axis-aligned segments for BW-1, CT-1, and CHW-1.

    Every direction change is a distinct segment. Connected segments meet with
    exact 0.000 mm flush butt joints (zero solid overlap, zero gap).
    """
    bw_hw = BUSWAY_W / 2.0  # 64.0 mm
    bw_trunk_x = 1600.0
    # Shared hot-aisle branches at y = 4500 (A/B), 9900 (C/D), 15300 (E/F):
    # 1500 mm across-row distance (<= 2500 mm limit), >= 85% length coverage on every row.
    busway_segs = [
        # Entry (0, 9900) straight East through trunk junction to serve Rows C & D
        ("BW-1-CD",      0.0,            17100.0, 9900.0 - bw_hw,  9900.0 + bw_hw,  BUSWAY_Z, "X"),
        # South trunk from south face of BW-1-CD to cover corner at (1600, 4500)
        ("BW-1-TRUNK-S", bw_trunk_x - bw_hw, bw_trunk_x + bw_hw, 4500.0 - bw_hw, 9900.0 - bw_hw, BUSWAY_Z, "Y"),
        # Branch serving Rows A & B from east face of south trunk
        ("BW-1-AB",      bw_trunk_x + bw_hw, 17100.0, 4500.0 - bw_hw, 4500.0 + bw_hw, BUSWAY_Z, "X"),
        # North trunk from north face of BW-1-CD to cover corner at (1600, 15300)
        ("BW-1-TRUNK-N", bw_trunk_x - bw_hw, bw_trunk_x + bw_hw, 9900.0 + bw_hw, 15300.0 + bw_hw, BUSWAY_Z, "Y"),
        # Branch serving Rows E & F from east face of north trunk
        ("BW-1-EF",      bw_trunk_x + bw_hw, 17600.0, 15300.0 - bw_hw, 15300.0 + bw_hw, BUSWAY_Z, "X"),
    ]

    ct_hw = TRAY_W / 2.0  # 341.5 mm
    ct_trunk_x = 1400.0
    tray_segs = [
        # Entry (0, 9900) straight East through trunk junction to serve Rows C & D
        ("CT-1-CD",      0.0,            17100.0, 9900.0 - ct_hw,  9900.0 + ct_hw,  TRAY_Z, "X"),
        # South trunk from south face of CT-1-CD to cover corner at (1400, 4500)
        ("CT-1-TRUNK-S", ct_trunk_x - ct_hw, ct_trunk_x + ct_hw, 4500.0 - ct_hw, 9900.0 - ct_hw, TRAY_Z, "Y"),
        # Branch serving Rows A & B from east face of south trunk
        ("CT-1-AB",      ct_trunk_x + ct_hw, 17100.0, 4500.0 - ct_hw, 4500.0 + ct_hw, TRAY_Z, "X"),
        # North trunk from north face of CT-1-CD to cover corner at (1400, 15300)
        ("CT-1-TRUNK-N", ct_trunk_x - ct_hw, ct_trunk_x + ct_hw, 9900.0 + ct_hw, 15300.0 + ct_hw, TRAY_Z, "Y"),
        # Branch serving Rows E & F from east face of north trunk
        ("CT-1-EF",      ct_trunk_x + ct_hw, 17600.0, 15300.0 - ct_hw, 15300.0 + ct_hw, TRAY_Z, "X"),
    ]

    # CHW-1: under-floor plenum at z = -550 mm, OD = 168.3 mm (r = 84.15 mm)
    # Four E-W branches:
    #   y = 1800  -> Perimeter CRAH-01..04 (1350 mm) + Row A (1200 mm)
    #   y = 7200  -> Row B (1200 mm) + Row C (1200 mm) + 6 in-row CRAHs
    #   y = 12600 -> Row D (1200 mm) + Row E (1200 mm) + 6 in-row CRAHs
    #   y = 16000 -> Row F (800 mm) + 3 in-row CRAHs (415.85 mm clear of Col A2/B2/C2)
    r = CHW_JACKET_R  # 84.15 mm
    chw_trunk_x = 1500.0
    chw_segs = [
        # (name, x0, y0, z0, axis, length)
        ("CHW-1-ENTRY", 0.0,               9900.0,     CHW_Z, "+X", chw_trunk_x - r),
        ("CHW-1-TRUNK", chw_trunk_x,       1800.0 - r, CHW_Z, "+Y", (16000.0 + r) - (1800.0 - r)),
        ("CHW-1-SOUTH", chw_trunk_x + r,   1800.0,     CHW_Z, "+X", 25200.0 - (chw_trunk_x + r)),
        ("CHW-1-BC",    chw_trunk_x + r,   7200.0,     CHW_Z, "+X", 17100.0 - (chw_trunk_x + r)),
        ("CHW-1-DE",    chw_trunk_x + r,   12600.0,    CHW_Z, "+X", 17100.0 - (chw_trunk_x + r)),
        ("CHW-1-F",     chw_trunk_x + r,   16000.0,    CHW_Z, "+X", 17600.0 - (chw_trunk_x + r)),
    ]

    return busway_segs, tray_segs, chw_segs


# ---------------------------------------------------------------------------
# Main IFC4 model assembly
# ---------------------------------------------------------------------------
def build_ifc(out_path: str):
    model = ifcopenshell.api.run("project.create_file", version="IFC4")
    # Deterministic STEP header
    model.header.file_name.name = "model.ifc"
    model.header.file_name.time_stamp = "2026-07-27T00:00:00"
    model.header.file_name.author = ("MEP Coordinator",)
    model.header.file_name.organization = ("Meridian Digital Infrastructure",)
    model.header.file_description.description = ("ViewDefinition [CoordinationView_V2.0]",)

    project = ifcopenshell.api.run(
        "root.create_entity", model, ifc_class="IfcProject", name="Meridian Data Center - Data Hall 1"
    )
    project.GlobalId = det_guid("project")

    # Millimetre project units
    ifcopenshell.api.run("unit.assign_unit", model, length={"is_metric": True, "raw": "MILLIMETRES"})

    ctx_model = ifcopenshell.api.run("context.add_context", model, context_type="Model")
    body_ctx = ifcopenshell.api.run(
        "context.add_context",
        model,
        context_type="Model",
        context_identifier="Body",
        target_view="MODEL_VIEW",
        parent=ctx_model,
    )

    # Spatial hierarchy: Project -> Site -> Building -> BuildingStorey -> Space
    site = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcSite", name="Meridian Site")
    site.GlobalId = det_guid("site")
    building = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuilding", name="Phase 1")
    building.GlobalId = det_guid("building")
    storey = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuildingStorey", name="Data Hall 1")
    storey.GlobalId = det_guid("storey")
    storey.Elevation = 0.0
    space = ifcopenshell.api.run(
        "root.create_entity", model, ifc_class="IfcSpace", name="Data Hall 1", predefined_type="INTERNAL"
    )
    space.GlobalId = det_guid("space")

    ifcopenshell.api.run("aggregate.assign_object", model, products=[site], relating_object=project)
    ifcopenshell.api.run("aggregate.assign_object", model, products=[building], relating_object=site)
    ifcopenshell.api.run("aggregate.assign_object", model, products=[storey], relating_object=building)
    ifcopenshell.api.run("aggregate.assign_object", model, products=[space], relating_object=storey)

    hall_props = {
        "RoomWidth_mm": ROOM_W,
        "RoomDepth_mm": ROOM_D,
        "ClearHeight_mm": MIN_CLEAR_HEIGHT,
        "SoffitElevation_mm": SOFFIT_ELEV,
        "PlenumDepth_mm": abs(STRUCT_SLAB_TOP),
        "AccessFloorThickness_mm": ACCESS_FLOOR_THK,
        "TilePitch_mm": TILE_PITCH,
        "SprinklerStandoff_mm": SPRINKLER_STANDOFF,
        "EntryX_mm": ENTRY_X,
        "EntryY_mm": ENTRY_Y,
    }
    add_pset(model, storey, "Pset_DCM_Hall", hall_props)
    add_pset(model, space, "Pset_DCM_Hall", hall_props)

    contained_products = []

    def place_box(ifc_class, predefined_type, object_type, name, cx, cy, z0, w, d, h, yaw=0.0, tag=None):
        elem = ifcopenshell.api.run(
            "root.create_entity",
            model,
            ifc_class=ifc_class,
            name=name,
            predefined_type=predefined_type,
        )
        elem.GlobalId = det_guid(f"{ifc_class}:{name}")
        if object_type is not None:
            elem.ObjectType = object_type
        if tag is not None and hasattr(elem, "Tag"):
            elem.Tag = tag
        rep = make_rect_solid_rep(model, body_ctx, w, d, h)
        ifcopenshell.api.run("geometry.assign_representation", model, product=elem, representation=rep)
        M = placement_matrix(cx, cy, z0, yaw)
        ifcopenshell.api.run("geometry.edit_object_placement", model, product=elem, matrix=M)
        contained_products.append(elem)
        return elem

    # 1. Access Floor Panel (35 mm thick, top at 0, z in [-35, 0])
    af = place_box(
        "IfcSlab", "FLOOR", "AccessFloor", "ACCESS-FLOOR",
        ROOM_W / 2.0, ROOM_D / 2.0, -ACCESS_FLOOR_THK,
        ROOM_W, ROOM_D, ACCESS_FLOOR_THK, 0.0, tag="ACCESS-FLOOR",
    )
    add_pset(model, af, "Pset_DCM_AccessFloor", {
        "Thickness_mm": ACCESS_FLOOR_THK,
        "TopElevation_mm": FF_ELEV,
        "BottomElevation_mm": -ACCESS_FLOOR_THK,
        "PlenumDepth_mm": abs(STRUCT_SLAB_TOP) - ACCESS_FLOOR_THK,
        "TilePitch_mm": TILE_PITCH,
    })

    # 2. Structural Columns (6, 600x600 mm, FF 0 to soffit 3600)
    for col_name, grid_ref, cx, cy in COLUMNS:
        col = place_box(
            "IfcColumn", "COLUMN", "StructuralColumn", col_name,
            cx, cy, 0.0, COL_SIZE, COL_SIZE, SOFFIT_ELEV, 0.0, tag=col_name,
        )
        add_pset(model, col, "Pset_DCM_Column", {
            "GridRef": grid_ref,
            "Width_mm": COL_SIZE,
            "Depth_mm": COL_SIZE,
            "Height_mm": SOFFIT_ELEV,
            "CenterX_mm": cx,
            "CenterY_mm": cy,
        })

    # 3. Server & Distributor Racks (128) + In-Row CRAHs (18)
    racks, in_row_crahs, row_extents = build_row_layout()
    for r in racks:
        yaw = 0.0 if r["facing"] == "NORTH" else 180.0
        cx = r["x_min"] + r["w"] / 2.0
        cy = r["y_min"] + r["d"] / 2.0
        rk = place_box(
            "IfcFurniture", "USERDEFINED", "Rack", r["tag"],
            cx, cy, 0.0, r["w"], r["d"], r["h"], yaw, tag=r["tag"],
        )
        add_pset(model, rk, "Pset_DCM_Rack", {
            "Row": r["row"],
            "CabinetType": r["cab_type"],
            "Width_mm": r["w"],
            "Depth_mm": r["d"],
            "Height_mm": r["h"],
            "RackUnits": 42,
            "Facing": r["facing"],
            "Power_kW": 8.0,
            "Load_kg": 1363.0,
            "TileAddress": r["tile"],
        })

    # 4. CRAH Units: 4 Perimeter + 18 In-Row = 22 total
    for tag, tile, x_min, y_min in PERIM_CRAHS:
        cx = x_min + PERIM_CRAH_W / 2.0
        cy = y_min + PERIM_CRAH_D / 2.0
        cu = place_box(
            "IfcUnitaryEquipment", "AIRHANDLER", "CRAH", tag,
            cx, cy, 0.0, PERIM_CRAH_W, PERIM_CRAH_D, PERIM_CRAH_H, 0.0, tag=tag,
        )
        add_pset(model, cu, "Pset_DCM_CRAH", {
            "Placement": "PERIMETER",
            "Width_mm": PERIM_CRAH_W,
            "Depth_mm": PERIM_CRAH_D,
            "Height_mm": PERIM_CRAH_H,
            "Capacity_kW": 100.0,
            "Airflow_m3h": 20000.0,
            "Facing": "NORTH",
            "PipeSize": "DN100",
            "TileAddress": tile,
        })

    for c in in_row_crahs:
        yaw = 0.0 if c["facing"] == "NORTH" else 180.0
        cx = c["x_min"] + c["w"] / 2.0
        cy = c["y_min"] + c["d"] / 2.0
        cu = place_box(
            "IfcUnitaryEquipment", "AIRHANDLER", "CRAH", c["tag"],
            cx, cy, 0.0, c["w"], c["d"], c["h"], yaw, tag=c["tag"],
        )
        add_pset(model, cu, "Pset_DCM_CRAH", {
            "Placement": "IN_ROW",
            "Row": c["row"],
            "Width_mm": c["w"],
            "Depth_mm": c["d"],
            "Height_mm": c["h"],
            "Capacity_kW": 50.0,
            "Airflow_m3h": 9000.0,
            "Facing": c["facing"],
            "PipeSize": "DN50",
            "TileAddress": c["tile"],
        })

    # 5. PDUs (6)
    pdus = build_pdus(row_extents)
    for p in pdus:
        yaw = 0.0 if p["facing"] == "NORTH" else 180.0
        cx = p["x_min"] + p["w"] / 2.0
        cy = p["y_min"] + p["d"] / 2.0
        pe = place_box(
            "IfcElectricDistributionBoard", "USERDEFINED", "PDU", p["tag"],
            cx, cy, 0.0, p["w"], p["d"], p["h"], yaw, tag=p["tag"],
        )
        add_pset(model, pe, "Pset_DCM_PDU", {
            "ServesRow": p["row"],
            "TileAddress": p["tile"],
            "Width_mm": p["w"],
            "Depth_mm": p["d"],
            "Height_mm": p["h"],
            "Rating_kVA": 225.0,
            "Facing": p["facing"],
            "WorkingSpaceFront_mm": PDU_WORKING_FRONT,
            "DedicatedSpaceAbove_mm": PDU_DEDICATED_ABOVE,
        })

    # 6. Cold-Aisle Containment (CAC-BC, CAC-DE: 4 roof panels + 8 end doors)
    for cac_tag, rows_str, yc in CAC_AISLES:
        for span_id, x0, x1 in CAC_SPANS:
            rname = f"{cac_tag}-ROOF-{span_id}"
            roof = place_box(
                "IfcBuildingElementProxy", "USERDEFINED", "ContainmentRoof", rname,
                (x0 + x1) / 2.0, yc, CAC_ROOF_UNDERSIDE,
                x1 - x0, CAC_ROOF_W, CAC_ROOF_THK, 0.0, tag=rname,
            )
            add_pset(model, roof, "Pset_DCM_Containment", {
                "ContainmentTag": cac_tag,
                "ContainsRows": rows_str,
                "Component": "RoofPanel",
                "Span": span_id,
                "Length_mm": x1 - x0,
                "Width_mm": CAC_ROOF_W,
                "Thickness_mm": CAC_ROOF_THK,
                "UndersideElevation_mm": CAC_ROOF_UNDERSIDE,
            })

        # 4 end doors per aisle: outside west end, west side of CA, east side of CA, outside east end
        door_xs = [
            ("W1", 1800.0 - CAC_DOOR_THK / 2.0),
            ("W2", 10200.0 + CAC_DOOR_THK / 2.0),
            ("E1", 11400.0 - CAC_DOOR_THK / 2.0),
            ("E2", 19800.0 + CAC_DOOR_THK / 2.0),
        ]
        for d_id, dcx in door_xs:
            dname = f"{cac_tag}-DOOR-{d_id}"
            door = place_box(
                "IfcDoor", "DOOR", "ContainmentDoor", dname,
                dcx, yc, 0.0, CAC_DOOR_THK, CAC_ROOF_W, CAC_DOOR_H, 0.0, tag=dname,
            )
            door.OverallHeight = CAC_DOOR_H
            door.OverallWidth = CAC_ROOF_W
            add_pset(model, door, "Pset_DCM_Containment", {
                "ContainmentTag": cac_tag,
                "ContainsRows": rows_str,
                "Component": "EndDoor",
                "Thickness_mm": CAC_DOOR_THK,
                "Width_mm": CAC_ROOF_W,
                "Height_mm": CAC_DOOR_H,
            })

    # 7. Sprinkler Heads (63 ceiling + 16 in-aisle = 79)
    ceiling_spr, in_aisle_spr = build_sprinklers()
    for sp in ceiling_spr + in_aisle_spr:
        elem = ifcopenshell.api.run(
            "root.create_entity",
            model,
            ifc_class="IfcFireSuppressionTerminal",
            name=sp["tag"],
            predefined_type="SPRINKLER",
        )
        elem.GlobalId = det_guid(f"IfcFireSuppressionTerminal:{sp['tag']}")
        elem.ObjectType = "CeilingSprinkler" if sp["mounting"] == "Ceiling" else "InAisleSprinkler"
        elem.Tag = sp["tag"]
        drop_len = sp["top_z"] - sp["deflector_z"]
        rep = make_cyl_solid_rep(model, body_ctx, SPRINKLER_RADIUS, drop_len)
        ifcopenshell.api.run("geometry.assign_representation", model, product=elem, representation=rep)
        M = placement_matrix(sp["x"], sp["y"], sp["deflector_z"], 0.0)
        ifcopenshell.api.run("geometry.edit_object_placement", model, product=elem, matrix=M)
        contained_products.append(elem)
        add_pset(model, elem, "Pset_DCM_Sprinkler", {
            "Mounting": sp["mounting"],
            "DeflectorElevation_mm": sp["deflector_z"],
            "MountElevation_mm": sp["top_z"],
            "KeepClearBelow_mm": SPRINKLER_STANDOFF,
            "CenterX_mm": sp["x"],
            "CenterY_mm": sp["y"],
        })

    # 8. MEP Distribution Systems & Route Segments
    sys_bw = ifcopenshell.api.run("system.add_system", model, ifc_class="IfcDistributionSystem")
    sys_bw.GlobalId = det_guid("system:BW-1")
    sys_bw.Name = "BW-1"
    sys_bw.PredefinedType = "ELECTRICAL"

    sys_ct = ifcopenshell.api.run("system.add_system", model, ifc_class="IfcDistributionSystem")
    sys_ct.GlobalId = det_guid("system:CT-1")
    sys_ct.Name = "CT-1"
    sys_ct.PredefinedType = "DATA"

    sys_chw = ifcopenshell.api.run("system.add_system", model, ifc_class="IfcDistributionSystem")
    sys_chw.GlobalId = det_guid("system:CHW-1")
    sys_chw.Name = "CHW-1"
    sys_chw.PredefinedType = "CHILLEDWATER"

    busway_segs, tray_segs, chw_segs = build_mep_routes()

    bw_elems = []
    for name, x0, x1, y0, y1, zc, axis in busway_segs:
        w = x1 - x0
        d = y1 - y0
        length = w if axis == "X" else d
        el = place_box(
            "IfcCableSegment", "BUSBARSEGMENT", "Busway", name,
            (x0 + x1) / 2.0, (y0 + y1) / 2.0, zc - BUSWAY_H / 2.0,
            w, d, BUSWAY_H, 0.0, tag=name,
        )
        add_pset(model, el, "Pset_DCM_Pathway", {
            "Service": "Power",
            "SystemTag": "BW-1",
            "Zone": "OVERHEAD",
            "Axis": axis,
            "SectionWidth_mm": BUSWAY_W,
            "SectionHeight_mm": BUSWAY_H,
            "Length_mm": length,
            "CenterElevation_mm": zc,
            "BottomElevation_mm": zc - BUSWAY_H / 2.0,
            "TopElevation_mm": zc + BUSWAY_H / 2.0,
            "MaxSupportSpacing_mm": 1500.0,
        })
        bw_elems.append(el)
    ifcopenshell.api.run("system.assign_system", model, products=bw_elems, system=sys_bw)

    ct_elems = []
    for name, x0, x1, y0, y1, zc, axis in tray_segs:
        w = x1 - x0
        d = y1 - y0
        length = w if axis == "X" else d
        el = place_box(
            "IfcCableCarrierSegment", "CABLELADDERSEGMENT", "CableTray", name,
            (x0 + x1) / 2.0, (y0 + y1) / 2.0, zc - TRAY_H / 2.0,
            w, d, TRAY_H, 0.0, tag=name,
        )
        add_pset(model, el, "Pset_DCM_Pathway", {
            "Service": "Telecom",
            "SystemTag": "CT-1",
            "Zone": "UNDERFLOOR",
            "Axis": axis,
            "SectionWidth_mm": TRAY_W,
            "SectionHeight_mm": TRAY_H,
            "Length_mm": length,
            "CenterElevation_mm": zc,
            "BottomElevation_mm": zc - TRAY_H / 2.0,
            "TopElevation_mm": zc + TRAY_H / 2.0,
            "SeparationFromPower_mm": 300.0,
        })
        ct_elems.append(el)
    ifcopenshell.api.run("system.assign_system", model, products=ct_elems, system=sys_ct)

    chw_elems = []
    for name, x0, y0, zc, axis, length in chw_segs:
        el = ifcopenshell.api.run(
            "root.create_entity",
            model,
            ifc_class="IfcPipeSegment",
            name=name,
            predefined_type="RIGIDSEGMENT",
        )
        el.GlobalId = det_guid(f"IfcPipeSegment:{name}")
        el.ObjectType = "ChilledWaterPipe"
        el.Tag = name
        rep = make_cyl_solid_rep(model, body_ctx, CHW_JACKET_R, length)
        ifcopenshell.api.run("geometry.assign_representation", model, product=el, representation=rep)
        M = pipe_matrix(x0, y0, zc, axis)
        ifcopenshell.api.run("geometry.edit_object_placement", model, product=el, matrix=M)
        contained_products.append(el)
        add_pset(model, el, "Pset_DCM_Pathway", {
            "Service": "ChilledWater",
            "SystemTag": "CHW-1",
            "Zone": "UNDERFLOOR",
            "Axis": axis.lstrip("+"),
            "NominalDiameter_mm": 100.0,
            "BareOD_mm": CHW_BARE_OD,
            "InsulationThickness_mm": CHW_INSUL_THK,
            "InsulatedOD_mm": CHW_JACKET_OD,
            "Length_mm": length,
            "CenterElevation_mm": zc,
            "BottomElevation_mm": zc - CHW_JACKET_R,
            "TopElevation_mm": zc + CHW_JACKET_R,
        })
        chw_elems.append(el)
    ifcopenshell.api.run("system.assign_system", model, products=chw_elems, system=sys_chw)

    # Assign all physical products to Data Hall 1 storey
    ifcopenshell.api.run("spatial.assign_container", model, products=contained_products, relating_structure=storey)

    # Ensure deterministic GlobalIds on all relationships created by API calls
    for idx, rel in enumerate(model.by_type("IfcRelationship")):
        rel.GlobalId = det_guid(f"rel:{rel.is_a()}:{idx}")

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    model.write(out_path)
    return model


def write_reconciliation_log(out_ifc_path: str):
    """Write optional diagnostic drawing-note reconciliation log alongside the IFC."""
    rec_path = os.path.join(os.path.dirname(os.path.abspath(out_ifc_path)), "reconciliation.json")
    log = {
        "project": "Meridian Data Center - Phase 1 - Data Hall 1 (MDC-2026-014)",
        "hall_id": "hall_seed000_d000",
        "sheets_reconciled": ["A-101", "A-301", "A-601", "A-602", "M-101", "E-101", "F-101"],
        "extracted_notes": [
            {
                "sheet": "A-101",
                "item": "Room footprint and tile grid",
                "value_mm": {"width": 27000, "depth": 21000, "tile_pitch": 600},
                "application": "Access floor slab 27000 x 21000 x 35 mm; SW internal corner origin (0,0); 45 x 35 tiles.",
            },
            {
                "sheet": "A-101",
                "item": "Structural column grid",
                "value_mm": {"x_grid": [8400, 16800, 25200], "y_grid": [8400, 16800], "column_size": [600, 600]},
                "application": "6 IfcColumn solids (600 x 600 x 3600 mm) from FF 0 to soffit +3600; all routes keep >= 415 mm clear.",
            },
            {
                "sheet": "A-101",
                "item": "Cross aisle east edge & row bay accumulation",
                "value_mm": {"row_start_x": 1800, "cross_aisle_east_x": 11400, "max_row_length": 18400},
                "application": "Accumulated bay widths west-to-east per A-601; common CA east edge at x=11400 reproduces Row B=18000, Row F=18400, all 6 last-tile addresses, and east margin 4238 mm.",
            },
            {
                "sheet": "A-101",
                "item": "PDU alignment",
                "value_mm": {"x_offset_from_row_east": 1800, "size": [762, 813, 1959], "east_clear_pdu06": 4238},
                "application": "6 PDUs placed at row_east_end + 1800 mm with front face flush with served row front face.",
            },
            {
                "sheet": "A-301 / A-602",
                "item": "Vertical datums & pathway zones",
                "value_mm": {
                    "top_of_structural_slab": -900,
                    "access_floor_panel_thickness": 35,
                    "under_panel_clear_min": 20,
                    "underfloor_pathway_zone": [-900, -55],
                    "min_clear_height": 2600,
                    "ceiling_soffit": 3600,
                    "ceiling_deflector": 3574.6,
                    "sprinkler_standoff": 460,
                    "overhead_pathway_zone": [2600, 3114.6],
                },
                "application": "BW-1 overhead at z=2900 ([2826.5, 2973.5]); CT-1 under-floor at z=-200 ([-263.5, -136.5]); CHW-1 under-floor at z=-550 ([-634.15, -465.85]).",
            },
            {
                "sheet": "A-601",
                "item": "Equipment counts & dimensions",
                "value_mm": {
                    "racks_total": 128,
                    "c1_racks": {"qty": 119, "size": [600, 1200, 2000]},
                    "n1_racks": {"qty": 9, "size": [800, 1200, 2000]},
                    "perimeter_crahs": {"qty": 4, "size": [1200, 900, 2000]},
                    "in_row_crahs": {"qty": 18, "size": [600, 1200, 2000]},
                    "pdus": {"qty": 6, "size": [762, 813, 1959]},
                },
                "application": "All 128 racks, 22 CRAHs, and 6 PDUs modelled with exact footprint, height, and facing rotation about footprint centre.",
            },
            {
                "sheet": "A-602 / A-301",
                "item": "Cold-aisle containment",
                "value_mm": {
                    "aisles": ["CAC-BC (y=7200)", "CAC-DE (y=12600)"],
                    "roof_width": 1400,
                    "roof_thickness": 55.5,
                    "roof_underside": 2000,
                    "door_thickness": 60,
                    "door_height": 2055.5,
                },
                "application": "4 roof panels ([1800,10200] & [11400,19800] per aisle) and 8 end doors modelled; 16 in-aisle sprinklers placed at deflector +1890 mm beneath roofs.",
            },
            {
                "sheet": "E-101 / A-602",
                "item": "Power busway & telecom tray sections and separation",
                "value_mm": {
                    "entry_xy": [0, 9900],
                    "busway_section": [128, 147],
                    "busway_max_support_spacing": 1500,
                    "tray_section": [683, 127],
                    "min_tray_busway_separation": 300,
                    "pdu_dedicated_space_above": 1800,
                    "pdu_working_space_front": 900,
                },
                "application": "BW-1 overhead at z=2900 and CT-1 under-floor at z=-200 achieve 2963 mm vertical separation (>= 300 mm everywhere including entry).",
            },
            {
                "sheet": "M-101 / A-602",
                "item": "Chilled-water piping & insulation",
                "value_mm": {
                    "entry_xy": [0, 9900],
                    "nominal_dn": 100,
                    "bare_od": 114.3,
                    "insulation_min": 25.4,
                    "jacket_od_astm_c585": 168.3,
                },
                "application": "CHW-1 modelled at coordinated outer jacket OD 168.3 mm in under-floor plenum at z=-550 mm; serves all 6 rows and reaches all 4 perimeter and 18 in-row CRAHs within 1477 mm (<= 2500 mm); completely outside all PDU 1800 mm dedicated spaces.",
            },
            {
                "sheet": "F-101",
                "item": "Sprinkler grid & in-aisle coverage",
                "value_mm": {
                    "ceiling_heads": 63,
                    "ceiling_grid_origin": [1500, 1500],
                    "ceiling_grid_pitch": 3000,
                    "in_aisle_heads": 16,
                    "in_aisle_deflector": 1890,
                    "standoff_below_deflector": 460,
                    "nfpa13_obstruction_band": 450,
                },
                "application": "63 ceiling heads (with B2/C2 nudged clear of 600x600 columns) and 16 in-aisle heads modelled; overhead busway top at 2973.5 mm provides 601.1 mm clear below ceiling deflectors (>= 460 mm).",
            },
        ],
    }
    with open(rec_path, "w", encoding="utf-8") as fp:
        json.dump(log, fp, indent=2)


if __name__ == "__main__":
    default_out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.ifc")
    out_ifc = sys.argv[1] if len(sys.argv) > 1 else default_out
    build_ifc(out_ifc)
    write_reconciliation_log(out_ifc)
    print(f"Wrote IFC4 model to {out_ifc}")
