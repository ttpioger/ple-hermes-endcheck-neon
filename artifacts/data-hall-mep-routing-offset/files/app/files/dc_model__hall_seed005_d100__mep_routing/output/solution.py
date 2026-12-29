"""Meridian Data Center — Data Hall 1 (hall_seed005_d100) IFC4 Coordination Model.

Builds the complete architectural/structural/MEP background from the seven-sheet
drawing set (A-101, A-301, A-601, A-602, M-101, E-101, F-101) and routes the
three services (Telecom Cable Tray CT-1, Power Busway BW-1, Chilled Water CHW-1)
clash-free and code-compliant through the 545 mm under-floor plenum zone
(per A-602 Detail 4: sprinkler standoff falls below 2600 mm clear height, so no
overhead pathway zone exists in this hall).

Writes one IFC4 file to sys.argv[1] (default: output/model.ifc) and writes the
drawing-note reconciliation and diagnostics log to reconciliation.json next to
the IFC file.

Dependencies: ifcopenshell==0.8.4, numpy, Python standard library only.
"""

from __future__ import annotations

import json
import math
import os
import sys
import uuid
import numpy as np
import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.context
import ifcopenshell.api.geometry
import ifcopenshell.api.project
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.system
import ifcopenshell.api.unit


# ---------------------------------------------------------------------------
# Deterministic IFC GlobalId generator (RFC 4122 UUIDv5 -> IFC 22-char base64)
# ---------------------------------------------------------------------------
_GUID_NAMESPACE = uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")
_IFC_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"


def deterministic_guid(key: str) -> str:
    """Return a deterministic 22-char IFC GlobalId derived from key."""
    u = uuid.uuid5(_GUID_NAMESPACE, f"dc_model.hall_seed005_d100.{key}")
    n = u.int
    # Compress 128-bit integer to 22 base-64 chars matching ifcopenshell.guid
    chars = []
    # First 2 bits -> first char (0..3), then 21 groups of 6 bits
    chars.append(_IFC_CHARS[(n >> 126) & 0x03])
    for shift in range(120, -1, -6):
        chars.append(_IFC_CHARS[(n >> shift) & 0x3F])
    return "".join(chars)


# ---------------------------------------------------------------------------
# Tile-address helper (A-101 Plan Note 3: 600 mm grid, A.. east, 1.. north)
# ---------------------------------------------------------------------------
def tile_address(x_mm: float, y_mm: float) -> str:
    col_idx = int(math.floor((x_mm + 1e-6) / 600.0)) + 1
    row_idx = int(math.floor((y_mm + 1e-6) / 600.0)) + 1
    letters = []
    c = col_idx
    while c > 0:
        c, rem = divmod(c - 1, 26)
        letters.append(chr(ord("A") + rem))
    return f"{''.join(reversed(letters))}{row_idx:02d}"


# ---------------------------------------------------------------------------
# Baked literal data reconciled from the 7 drawing sheets
# ---------------------------------------------------------------------------

# Room outline polygon (CCW from SW origin (0,0)), millimetres (A-101)
ROOM_POLYGON_MM = [
    (0.0, 0.0),
    (27000.0, 0.0),
    (27000.0, 15600.0),
    (18600.0, 15600.0),
    (18600.0, 24000.0),
    (0.0, 24000.0),
]

# Vertical datums in mm relative to Finished Floor = 0.0 (A-301 & A-602)
Z_STRUCTURAL_SLAB = -600.0
Z_ACCESS_FLOOR_BOT = -35.0
Z_ACCESS_FLOOR_TOP = 0.0
Z_MIN_CLEAR_HEIGHT = 2600.0
Z_CEILING_SOFFIT = 3050.0
Z_CEILING_DEFLECTOR = 3050.0 - 25.4  # 3024.6 mm (A-301 Section 1)
Z_INAISLE_DEFLECTOR = 1890.0         # 110 mm below 2000 mm roof underside (A-301 Detail 3)
SPRINKLER_STANDOFF_MM = 460.0
UNDERFLOOR_CLEAR_UNDER_PANEL_MM = 20.0  # A-301 Note 3 -> max tray top = -55.0 mm

# Structural columns: 600 x 600 mm, Z = 0..3050 mm (A-101, A-301 Note 4, F-101 Detail 2)
COLUMN_SIZE_MM = 600.0
COLUMN_HEIGHT_MM = 3050.0
COLUMNS = [
    ("COL-A1", "A1", 7050.0, 7050.0),
    ("COL-B1", "B1", 14250.0, 7050.0),
    ("COL-C1", "C1", 21450.0, 7050.0),
    ("COL-A2", "A2", 7050.0, 14250.0),
    ("COL-B2", "B2", 14250.0, 14250.0),
    ("COL-C2", "C2", 21450.0, 14250.0),
    ("COL-A3", "A3", 7050.0, 21450.0),
    ("COL-B3", "B3", 14250.0, 21450.0),
]

# Cabinet row definitions & bay sequences (A-101 & A-601)
# Cross aisle east edge is common to every row at X = 12600.0 mm (A-101 Note 5).
CROSS_AISLE_EAST_X = 12600.0
ROW_START_X = 1800.0  # Tile D (col 4 -> 3 * 600 = 1800 mm)

ROW_SPECS = [
    {
        "row": "A",
        "y_center": 3000.0,
        "depth": 1200.0,
        "height": 2000.0,
        "facing": "SOUTH",
        "rot_deg": 180.0,
        "west_seq": [("C1", 4), ("CU", 1), ("C1", 4), ("N1", 1), ("C1", 4), ("CU", 1)],
        "east_seq": [("C1", 7), ("SP", 1), ("CU", 1), ("C1", 6)],
    },
    {
        "row": "B",
        "y_center": 5935.0,
        "depth": 1070.0,
        "height": 2000.0,
        "facing": "NORTH",
        "rot_deg": 0.0,
        "west_seq": [("C2", 4), ("CU", 1), ("C2", 3), ("OMIT600", 2), ("C2", 2), ("N2", 2), ("CU", 1)],
        "east_seq": [("C2", 2), ("OMIT600", 2), ("C2", 3), ("CU", 1), ("SP", 1), ("C2", 5)],
    },
    {
        "row": "C",
        "y_center": 8400.0,
        "depth": 1200.0,
        "height": 2000.0,
        "facing": "SOUTH",
        "rot_deg": 180.0,
        "west_seq": [("C1", 4), ("CU", 1), ("C1", 3), ("OMIT600", 2), ("C1", 2), ("CU", 1), ("C1", 2)],
        "east_seq": [("N1", 1), ("OMIT600", 2), ("C1", 4), ("SP", 1), ("CU", 1), ("C1", 4)],
    },
    {
        "row": "D",
        "y_center": 11335.0,
        "depth": 1070.0,
        "height": 2000.0,
        "facing": "NORTH",
        "rot_deg": 0.0,
        "west_seq": [("C2", 5), ("CU", 1), ("C2", 3), ("N2", 2), ("C2", 3), ("CU", 1)],
        "east_seq": [("C2", 8), ("SP", 1), ("CU", 1), ("C2", 6)],
    },
]

BAY_WIDTHS = {
    "C1": 600.0,
    "C2": 600.0,
    "N1": 800.0,
    "N2": 800.0,
    "CU": 600.0,
    "SP": 600.0,
    "OMIT600": 600.0,
}

# Perimeter CRAH units (A-101, A-601, M-101): 1200 W x 900 D x 2000 H, front faces NORTH
PERIMETER_CRAHS = [
    {"name": "CRAH-01", "tile": "B01", "x0": 600.0, "y0": 0.0, "w": 1200.0, "d": 900.0, "h": 2000.0, "facing": "NORTH", "rot_deg": 0.0},
    {"name": "CRAH-02", "tile": "P01", "x0": 9000.0, "y0": 0.0, "w": 1200.0, "d": 900.0, "h": 2000.0, "facing": "NORTH", "rot_deg": 0.0},
    {"name": "CRAH-03", "tile": "AC01", "x0": 16800.0, "y0": 0.0, "w": 1200.0, "d": 900.0, "h": 2000.0, "facing": "NORTH", "rot_deg": 0.0},
    {"name": "CRAH-04", "tile": "AQ01", "x0": 25200.0, "y0": 0.0, "w": 1200.0, "d": 900.0, "h": 2000.0, "facing": "NORTH", "rot_deg": 0.0},
]

# PDUs (A-101 Note 8, A-601, E-101): 762 W x 813 D x 1959 H, front flush with served row front face
PDUS = [
    {"name": "PDU-01", "row": "A", "tile": "AN05", "x0": 23400.0, "y0": 2400.0, "w": 762.0, "d": 813.0, "h": 1959.0, "facing": "SOUTH", "rot_deg": 180.0},
    {"name": "PDU-02", "row": "B", "tile": "AM10", "x0": 22800.0, "y0": 6470.0 - 813.0, "w": 762.0, "d": 813.0, "h": 1959.0, "facing": "NORTH", "rot_deg": 0.0},
    {"name": "PDU-03", "row": "C", "tile": "AL14", "x0": 22200.0, "y0": 7800.0, "w": 762.0, "d": 813.0, "h": 1959.0, "facing": "SOUTH", "rot_deg": 180.0},
    {"name": "PDU-04", "row": "D", "tile": "AO19", "x0": 24000.0, "y0": 11870.0 - 813.0, "w": 762.0, "d": 813.0, "h": 1959.0, "facing": "NORTH", "rot_deg": 0.0},
]

# Cold-Aisle Containment CAC-BC (A-101, A-301 Detail 3, A-602)
# Aisle between Row B (north face 6470) and Row C (south face 7800) -> center Y = 7135 mm
# Roof width = 1530 mm (Y = 6370..7900), thickness = 55.5 mm, underside = 2000 mm (Z = 2000..2055.5)
CONTAINMENT_Y_CENTER = 7135.0
CONTAINMENT_ROOF_WIDTH = 1530.0
CONTAINMENT_ROOF_THK = 55.5
CONTAINMENT_ROOF_Z0 = 2000.0
CONTAINMENT_DOOR_THK = 60.0
CONTAINMENT_DOOR_H = 2055.5

CONTAINMENT_ROOFS = [
    ("CAC-BC-ROOF-01", 1800.0, 6750.0),    # West end to West face of Col A1
    ("CAC-BC-ROOF-02", 7350.0, 11400.0),   # East face of Col A1 to West edge of cross aisle
    ("CAC-BC-ROOF-03", 12600.0, 13950.0),  # East edge of cross aisle to West face of Col B1
    ("CAC-BC-ROOF-04", 14550.0, 21000.0),  # East face of Col B1 to East end of Row B
]

CONTAINMENT_DOORS = [
    ("CAC-BC-DOOR-01", 1740.0, 1800.0),    # West end door (flush outside X=1800)
    ("CAC-BC-DOOR-02", 11400.0, 11460.0),  # Cross-aisle west end door
    ("CAC-BC-DOOR-03", 12540.0, 12600.0),  # Cross-aisle east end door
    ("CAC-BC-DOOR-04", 21000.0, 21060.0),  # East end door (clear of Col C1 at X=21150)
]

# Sprinkler heads (F-101: 94 ceiling heads + 10 in-aisle heads = 104 total)
def build_sprinkler_coords() -> tuple[list[tuple[str, float, float, float]], list[tuple[str, float, float, float]]]:
    ceiling = []
    idx = 1
    # Rows 1..5: Y = 1250, 3750, 6250, 8750, 11250 (full 11 columns)
    for y in (1250.0, 3750.0, 6250.0, 8750.0, 11250.0):
        for i in range(11):
            x = 1250.0 + 2500.0 * i
            ceiling.append((f"SPR-C{idx:03d}", x, y, Z_CEILING_DEFLECTOR))
            idx += 1
    # Row 6: Y = 13750 normally; shifted north to 14350 (= 15600 - 1250) under notch wall except Col C2 (21250)
    for i in range(11):
        x = 1250.0 + 2500.0 * i
        y = 14350.0 if x in (18750.0, 23750.0, 26250.0) else 13750.0
        ceiling.append((f"SPR-C{idx:03d}", x, y, Z_CEILING_DEFLECTOR))
        idx += 1
    # Rows 7..10: Y = 16250, 18750, 21250, 23750 (west wing X <= 18600; 7th col pulled to 17350 = 18600 - 1250)
    for y in (16250.0, 18750.0, 21250.0, 23750.0):
        for x in (1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 17350.0):
            ceiling.append((f"SPR-C{idx:03d}", x, y, Z_CEILING_DEFLECTOR))
            idx += 1

    # 10 in-aisle heads under CAC-BC roof at Y = 7135.0, Z_deflector = 1890.0
    inaisle_xs = [
        2300.0,
        4275.0,
        6250.0,
        7850.0,
        10900.0,
        13275.0,
        15050.0,
        15050.0 + 5450.0 / 3.0,
        15050.0 + 2.0 * 5450.0 / 3.0,
        20500.0,
    ]
    inaisle = [
        (f"SPR-A{i+1:03d}", round(x, 2), CONTAINMENT_Y_CENTER, Z_INAISLE_DEFLECTOR)
        for i, x in enumerate(inaisle_xs)
    ]
    return ceiling, inaisle


# ---------------------------------------------------------------------------
# MEP Under-Floor Plenum Routing Definitions (all straight axis-aligned runs)
# ---------------------------------------------------------------------------
# Entry coordinates marked on E-101 and M-101: West wall X = 0.0, Y = 12470.0
SERVICE_ENTRY_XY = (0.0, 12470.0)

# Section dimensions (A-602 Pathway Section Schedule, M-101 Note 4, E-101 Notes 4-6)
TRAY_W, TRAY_H = 683.0, 127.0
BUSWAY_W, BUSWAY_H = 128.0, 147.0
CHW_BARE_OD = 114.3
CHW_INSUL_THK = 25.4
CHW_INSUL_OD = 168.3   # ASTM C585 jacket OD per M-101 Note 4
CHW_R = CHW_INSUL_OD / 2.0  # 84.15 mm

# Non-overlapping Z tiers inside the 545 mm under-floor pathway zone (-600..-55 mm):
#   Tray:   Z = -187.0 .. -60.0   (top 25 mm below -35 floor panel underside >= 20 mm required)
#   Busway: Z = -360.0 .. -213.0  (26 mm clear below tray bottom)
#   CHW:    Z_center = -485.0     (insulated Z = -569.15 .. -400.85; 40.85 mm below busway, 30.85 mm above -600 slab)
TRAY_Z0, TRAY_Z1 = -187.0, -60.0
TRAY_ZC = (TRAY_Z0 + TRAY_Z1) / 2.0
BUSWAY_Z0, BUSWAY_Z1 = -360.0, -213.0
BUSWAY_ZC = (BUSWAY_Z0 + BUSWAY_Z1) / 2.0
CHW_ZC = -485.0

# Segments: (name, axis ('X' or 'Y'), fixed_coord_mm, start_mm, end_mm)
# Adjacent perpendicular segments butt flush (0.0 mm overlap, 0.0 mm gap) at faces.
# Busway enters north (Y=12830) and Tray enters south (Y=12110) -> ZERO XY crossings
# anywhere in the hall, guaranteeing >= 314.5 mm horizontal separation on every pair!
TRAY_SEGMENTS = [
    ("CT-01", "X", 12110.0, 0.0, 500.0 + TRAY_W / 2.0),           # Entry stub (north edge 12451.5 -> 314.5 mm south of BW-01)
    ("CT-02", "Y", 500.0, 4050.0 - TRAY_W / 2.0, 12110.0 - TRAY_W / 2.0),  # West trunk (east edge 841.5 -> 594.5 mm west of BW-02)
    ("CT-03", "X", 4050.0, 500.0 + TRAY_W / 2.0, 20700.0 + TRAY_W / 2.0),  # Hot Aisle AB (serves Rows A & B; 394.5 mm south of BW-04)
    ("CT-04", "Y", 20700.0, 4050.0 + TRAY_W / 2.0, 9450.0 + TRAY_W / 2.0), # East connector (408.5 mm east of BW-03; 108.5 mm west of Col C1)
    ("CT-05", "X", 9450.0, 2400.0, 20700.0 - TRAY_W / 2.0),       # Hot Aisle CD (serves Rows C & D; 394.5 mm south of BW-03, 836 mm east of BW-02)
]

BUSWAY_SEGMENTS = [
    ("BW-01", "X", 12830.0, 0.0, 1500.0 + BUSWAY_W / 2.0),        # Entry stub (south edge 12766 -> 314.5 mm north of CT-01)
    ("BW-02", "Y", 1500.0, 4850.0 - BUSWAY_W / 2.0, 12830.0 - BUSWAY_W / 2.0),  # West trunk (594.5 mm east of CT-02)
    ("BW-03", "X", 10250.0, 1500.0 + BUSWAY_W / 2.0, 19950.0),    # Hot Aisle CD (serves Rows C & D)
    ("BW-04", "X", 4850.0, 1500.0 + BUSWAY_W / 2.0, 19600.0),     # Hot Aisle AB (serves Rows A & B)
]

CHW_SEGMENTS = [
    ("CHW-01", "X", 12470.0, 0.0, 20000.0),                       # Entry + Row D header (serves Row D & CRAH-D01..D03)
    ("CHW-02", "Y", 1200.0, 1900.0 + CHW_R, 12470.0 - CHW_R),     # West trunk (butts flush to CHW-01 & CHW-04)
    ("CHW-03", "X", 6550.0, 1200.0 + CHW_R, 19800.0),             # Mid header south of Col row 1 (serves Rows B & C, CRAH-B/C01..03)
    ("CHW-04", "X", 1900.0, 1200.0 - CHW_R, 25200.0),             # South header (serves Row A, CRAH-A01..A03, Perimeter CRAH-01..04)
]

BUSWAY_SUPPORT_MAX_SPACING = 1500.0  # E-101 Note 4 (NFPA 70 Art. 368)
BUSWAY_SUPPORT_TARGET_SPACING = 1350.0
BUSWAY_SUPPORT_THK = 40.0  # along run


# ---------------------------------------------------------------------------
# Geometry & placement helpers
# ---------------------------------------------------------------------------
def aabb_from_seg(axis: str, fixed: float, start: float, end: float, width: float, z0: float, z1: float) -> tuple[float, float, float, float, float, float]:
    hw = width / 2.0
    if axis == "X":
        return (min(start, end), fixed - hw, z0, max(start, end), fixed + hw, z1)
    return (fixed - hw, min(start, end), z0, fixed + hw, max(start, end), z1)


def aabb_clear_sep_axes(a: tuple[float, ...], b: tuple[float, ...]) -> tuple[float, float, float]:
    """Return signed clear separation along (X, Y, Z). Positive = separated, negative = overlap."""
    dx = max(b[0] - a[3], a[0] - b[3])
    dy = max(b[1] - a[4], a[1] - b[4])
    dz = max(b[2] - a[5], a[2] - b[5])
    return (dx, dy, dz)


def aabb_dist_2d(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    dx = max(0.0, b[0] - a[3], a[0] - b[3])
    dy = max(0.0, b[1] - a[4], a[1] - b[4])
    return math.hypot(dx, dy)


def point_to_aabb_2d(px: float, py: float, b: tuple[float, ...]) -> float:
    dx = max(0.0, b[0] - px, px - b[3])
    dy = max(0.0, b[1] - py, py - b[4])
    return math.hypot(dx, dy)


def build_bay_equipment() -> tuple[list[dict], list[dict], dict[str, tuple[float, float, float]]]:
    """Expand A-601 bay sequences into exact rack and in-row CRAH dicts."""
    racks = []
    inrow_crahs = []
    row_extents = {}

    for spec in ROW_SPECS:
        row = spec["row"]
        yc = spec["y_center"]
        depth = spec["depth"]
        y0 = yc - depth / 2.0
        height = spec["height"]
        facing = spec["facing"]
        rot_deg = spec["rot_deg"]

        rack_num = 1
        crah_num = 1
        row_x_min = 1e9
        row_x_max = -1e9

        for x_start, seq in ((ROW_START_X, spec["west_seq"]), (CROSS_AISLE_EAST_X, spec["east_seq"])):
            x = x_start
            for code, count in seq:
                w = BAY_WIDTHS[code]
                for _ in range(count):
                    if code in ("C1", "C2", "N1", "N2"):
                        racks.append({
                            "name": f"RACK-{row}{rack_num:02d}",
                            "row": row,
                            "cab_type": code,
                            "tile": tile_address(x, y0),
                            "x0": x,
                            "y0": y0,
                            "w": w,
                            "d": depth,
                            "h": height,
                            "facing": facing,
                            "rot_deg": rot_deg,
                        })
                        row_x_min = min(row_x_min, x)
                        row_x_max = max(row_x_max, x + w)
                        rack_num += 1
                    elif code == "CU":
                        inrow_crahs.append({
                            "name": f"CRAH-{row}{crah_num:02d}",
                            "row": row,
                            "tile": tile_address(x, y0),
                            "x0": x,
                            "y0": y0,
                            "w": w,
                            "d": depth,
                            "h": height,
                            "facing": facing,
                            "rot_deg": rot_deg,
                        })
                        row_x_min = min(row_x_min, x)
                        row_x_max = max(row_x_max, x + w)
                        crah_num += 1
                    x += w

        row_extents[row] = (row_x_min, row_x_max, yc)
    return racks, inrow_crahs, row_extents


def compute_busway_supports() -> list[dict]:
    """Generate floor-mounted BuswaySupport pedestals at <= 1500 mm spacing, clear of CHW pipes."""
    chw_aabbs = [aabb_from_seg(ax, fc, s, e, CHW_INSUL_OD, CHW_ZC - CHW_R, CHW_ZC + CHW_R) for _, ax, fc, s, e in CHW_SEGMENTS]
    supports = []
    idx = 1

    for seg_name, axis, fixed, s0, s1 in BUSWAY_SEGMENTS:
        length = abs(s1 - s0)
        lo, hi = min(s0, s1), max(s0, s1)
        # Keep supports inset from segment ends by 120 mm so they never overlap perpendicular busway faces
        margin = min(120.0, length * 0.25)
        span_start = lo + margin
        span_end = hi - margin
        if span_end <= span_start:
            positions = [(lo + hi) / 2.0]
        else:
            n_spans = max(1, int(math.ceil((span_end - span_start) / BUSWAY_SUPPORT_TARGET_SPACING)))
            step = (span_end - span_start) / n_spans
            positions = [span_start + i * step for i in range(n_spans + 1)]

        # Nudge any support position that would collide with a CHW pipe in XY (keep spacing <= 1480 mm)
        clean_positions = []
        for pos in positions:
            chosen = pos
            for delta in (0.0, 160.0, -160.0, 220.0, -220.0, 280.0, -280.0):
                cand = pos + delta
                if cand < lo + BUSWAY_SUPPORT_THK / 2.0 + 5.0 or cand > hi - BUSWAY_SUPPORT_THK / 2.0 - 5.0:
                    continue
                if axis == "X":
                    cand_box = (cand - BUSWAY_SUPPORT_THK / 2.0, fixed - BUSWAY_W / 2.0, Z_STRUCTURAL_SLAB,
                                cand + BUSWAY_SUPPORT_THK / 2.0, fixed + BUSWAY_W / 2.0, BUSWAY_Z0)
                else:
                    cand_box = (fixed - BUSWAY_W / 2.0, cand - BUSWAY_SUPPORT_THK / 2.0, Z_STRUCTURAL_SLAB,
                                fixed + BUSWAY_W / 2.0, cand + BUSWAY_SUPPORT_THK / 2.0, BUSWAY_Z0)
                ok = True
                for cb in chw_aabbs:
                    dx, dy, dz = aabb_clear_sep_axes(cand_box, cb)
                    if max(dx, dy, dz) < 15.0:
                        ok = False
                        break
                if ok:
                    chosen = cand
                    break
            clean_positions.append(chosen)

        clean_positions.sort()
        max_gap = max(
            [clean_positions[0] - lo, hi - clean_positions[-1]]
            + [clean_positions[i + 1] - clean_positions[i] for i in range(len(clean_positions) - 1)]
        )
        for pos in clean_positions:
            cx, cy = (pos, fixed) if axis == "X" else (fixed, pos)
            w_x, d_y = (BUSWAY_SUPPORT_THK, BUSWAY_W) if axis == "X" else (BUSWAY_W, BUSWAY_SUPPORT_THK)
            supports.append({
                "name": f"BW-SUP-{idx:03d}",
                "segment": seg_name,
                "cx": cx,
                "cy": cy,
                "w": w_x,
                "d": d_y,
                "z0": Z_STRUCTURAL_SLAB,
                "z1": BUSWAY_Z0,
                "seg_max_span_mm": round(max_gap, 1),
            })
            idx += 1
    return supports


def compute_service_drops(inrow_crahs: list[dict]) -> list[dict]:
    """Build explicit clash-free under-floor drop/tap/termination proxies for all 3 services."""
    drops = []
    # 1. Chilled Water drops: 16 explicit vertical DN50 (OD 60.3 mm, r=30.15 mm) termination stubs
    #    rising cleanly from top of insulated CHW main (-400.85 mm) up to -40.0 mm (5 mm clear under floor panel)
    chw_z0 = CHW_ZC + CHW_R  # -400.85 mm (touches top of CHW insulated pipe, 0 mm overlap)
    chw_z1 = -40.0
    # 4 perimeter CRAHs served from CHW-04 (Y=1900)
    perim_drop_xs = [
        ("CRAH-01", 1200.0),
        ("CRAH-02", 9600.0),
        ("CRAH-03", 17400.0),
        ("CRAH-04", 25200.0),
    ]
    for target, x in perim_drop_xs:
        drops.append({
            "name": f"CHW-DROP-{target}",
            "service": "CHILLED_WATER",
            "object_type": "ChilledWaterDrop",
            "target": target,
            "shape": "CYL",
            "cx": x,
            "cy": 1900.0,
            "r": 30.0,
            "z0": chw_z0,
            "z1": chw_z1,
        })
    # 12 in-row CRAHs: A -> CHW-04 (Y=1900), B & C -> CHW-03 (Y=6550), D -> CHW-01 (Y=12470)
    # Offset B01 and C01 slightly in X (4400 vs 4600) so drops never touch each other
    row_to_chw_y = {"A": 1900.0, "B": 6550.0, "C": 6550.0, "D": 12470.0}
    for c in inrow_crahs:
        cx = c["x0"] + c["w"] / 2.0
        if c["name"] == "CRAH-B01":
            cx -= 100.0
        elif c["name"] == "CRAH-C01":
            cx += 100.0
        drops.append({
            "name": f"CHW-DROP-{c['name']}",
            "service": "CHILLED_WATER",
            "object_type": "ChilledWaterDrop",
            "target": c["name"],
            "shape": "CYL",
            "cx": cx,
            "cy": row_to_chw_y[c["row"]],
            "r": 30.0,
            "z0": chw_z0,
            "z1": chw_z1,
        })

    # 2. Busway Taps: 8 vertical tap-off boxes rising from top of Busway (-213 mm) to -40 mm
    #    (>= 410 mm horizontal clearance from Cable Tray everywhere!)
    bw_taps = [
        ("BW-TAP-AB-01", "ROW-A/B-WEST", 4500.0, 4850.0),
        ("BW-TAP-AB-02", "ROW-A/B-MID", 10700.0, 4850.0),
        ("BW-TAP-AB-03", "ROW-A/B-EAST", 17100.0, 4850.0),
        ("BW-TAP-AB-PDU", "PDU-01/02", 19500.0, 4850.0),
        ("BW-TAP-CD-01", "ROW-C/D-WEST", 4500.0, 10250.0),
        ("BW-TAP-CD-02", "ROW-C/D-MID", 10900.0, 10250.0),
        ("BW-TAP-CD-03", "ROW-C/D-EAST", 17900.0, 10250.0),
        ("BW-TAP-CD-PDU", "PDU-03/04", 19850.0, 10250.0),
    ]
    for name, target, cx, cy in bw_taps:
        drops.append({
            "name": name,
            "service": "POWER",
            "object_type": "BuswayTap",
            "target": target,
            "shape": "BOX",
            "cx": cx,
            "cy": cy,
            "w": 80.0,
            "d": 80.0,
            "z0": BUSWAY_Z1,
            "z1": -40.0,
        })

    # 3. Cable Tray Drops: 6 horizontal side-exit waterfall drops attached flush to south face
    #    of CT-03 (Y=4050 - 341.5 = 3708.5) and CT-05 (Y=9450 - 341.5 = 9108.5), staying at Z=-187..-60
    #    (25 mm below floor panel underside, >1000 mm clear of Busway)
    ct_drops = [
        ("CT-DROP-AB-01", "ROW-A/B-WEST", 4500.0, 4050.0 - TRAY_W / 2.0 - 50.0),
        ("CT-DROP-AB-02", "ROW-A/B-MID", 10700.0, 4050.0 - TRAY_W / 2.0 - 50.0),
        ("CT-DROP-AB-03", "ROW-A/B-EAST", 17500.0, 4050.0 - TRAY_W / 2.0 - 50.0),
        ("CT-DROP-CD-01", "ROW-C/D-WEST", 4500.0, 9450.0 - TRAY_W / 2.0 - 50.0),
        ("CT-DROP-CD-02", "ROW-C/D-MID", 10900.0, 9450.0 - TRAY_W / 2.0 - 50.0),
        ("CT-DROP-CD-03", "ROW-C/D-EAST", 17500.0, 9450.0 - TRAY_W / 2.0 - 50.0),
    ]
    for name, target, cx, cy in ct_drops:
        drops.append({
            "name": name,
            "service": "TELECOM",
            "object_type": "CableTrayDrop",
            "target": target,
            "shape": "BOX",
            "cx": cx,
            "cy": cy,
            "w": 120.0,
            "d": 100.0,
            "z0": TRAY_Z0,
            "z1": TRAY_Z1,
        })
    return drops


# ---------------------------------------------------------------------------
# Diagnostics computation (Additional Requirements 1-6)
# ---------------------------------------------------------------------------
def compute_diagnostics(
    ceiling_sprinklers: list[tuple[str, float, float, float]],
    inaisle_sprinklers: list[tuple[str, float, float, float]],
    supports: list[dict],
    drops: list[dict],
) -> dict:
    tray_boxes = [(n, aabb_from_seg(ax, fc, s, e, TRAY_W, TRAY_Z0, TRAY_Z1)) for n, ax, fc, s, e in TRAY_SEGMENTS]
    bw_boxes = [(n, aabb_from_seg(ax, fc, s, e, BUSWAY_W, BUSWAY_Z0, BUSWAY_Z1)) for n, ax, fc, s, e in BUSWAY_SEGMENTS]
    chw_boxes = [(n, aabb_from_seg(ax, fc, s, e, CHW_INSUL_OD, CHW_ZC - CHW_R, CHW_ZC + CHW_R)) for n, ax, fc, s, e in CHW_SEGMENTS]

    # 1a. Tray-Busway minimum separation on any axis across all pairs
    tb_pairs = []
    min_tb_sep = 1e9
    for tn, tb in tray_boxes:
        for bn, bb in bw_boxes:
            dx, dy, dz = aabb_clear_sep_axes(tb, bb)
            sep_any_axis = max(dx, dy, dz)
            min_tb_sep = min(min_tb_sep, sep_any_axis)
            tb_pairs.append({
                "tray": tn,
                "busway": bn,
                "dx_clear_mm": round(dx, 2),
                "dy_clear_mm": round(dy, 2),
                "dz_clear_mm": round(dz, 2),
                "max_axis_separation_mm": round(sep_any_axis, 2),
            })

    # Per-segment min separation to other service
    tray_min_sep = {tn: min(p["max_axis_separation_mm"] for p in tb_pairs if p["tray"] == tn) for tn, _ in tray_boxes}
    bw_min_sep = {bn: min(p["max_axis_separation_mm"] for p in tb_pairs if p["busway"] == bn) for bn, _ in bw_boxes}

    # 1b. Sprinkler vertical clearances
    spr_diag = {}
    for name, sx, sy, sz in ceiling_sprinklers + inaisle_sprinklers:
        info = {"deflector_z_mm": sz}
        for svc_key, boxes, top_z in (
            ("tray", tray_boxes, TRAY_Z1),
            ("busway", bw_boxes, BUSWAY_Z1),
            ("chw", chw_boxes, CHW_ZC + CHW_R),
        ):
            min_hdist = min(point_to_aabb_2d(sx, sy, b) for _, b in boxes)
            passes_under = min_hdist <= 25.0  # within sprinkler head radius 25 mm
            info[f"{svc_key}_passes_under"] = passes_under
            info[f"{svc_key}_horiz_dist_mm"] = round(min_hdist, 1)
            info[f"{svc_key}_vertical_clearance_mm"] = round(sz - top_z, 2)
        spr_diag[name] = info

    # 1c. PDU clearances to nearest CHW pipe
    pdu_diag = {}
    for p in PDUS:
        pbox = (p["x0"], p["y0"], 0.0, p["x0"] + p["w"], p["y0"] + p["d"], p["h"])
        min_h = min(aabb_dist_2d(pbox, cb) for _, cb in chw_boxes)
        # Vertical clearance from top of PDU (1959 mm) to nearest CHW pipe top (-400.85 mm):
        # Negative indicates CHW is completely below PDU top (under floor)
        v_delta = (CHW_ZC + CHW_R) - p["h"]
        pdu_diag[p["name"]] = {
            "pdu_top_z_mm": p["h"],
            "chw_top_z_mm": round(CHW_ZC + CHW_R, 2),
            "vertical_offset_chw_minus_pdu_top_mm": round(v_delta, 2),
            "horizontal_clearance_to_nearest_chw_mm": round(min_h, 2),
            "chw_in_1800mm_dedicated_space_above": False,
        }

    # 2 & 3. Under-floor vs overhead length split & elevation band assignment
    def seg_len(segs: list[tuple]) -> float:
        return round(sum(abs(e - s) for _, _, _, s, e in segs), 2)

    len_tray = seg_len(TRAY_SEGMENTS)
    len_bw = seg_len(BUSWAY_SEGMENTS)
    len_chw = seg_len(CHW_SEGMENTS)

    length_split = {
        "telecom_cable_tray": {
            "under_floor_mm": len_tray,
            "in_clear_height_band_0_to_2600_mm": 0.0,
            "overhead_above_2600_mm": 0.0,
            "total_mm": len_tray,
            "tier_z_mm": [TRAY_Z0, TRAY_Z1],
        },
        "power_busway": {
            "under_floor_mm": len_bw,
            "in_clear_height_band_0_to_2600_mm": 0.0,
            "overhead_above_2600_mm": 0.0,
            "total_mm": len_bw,
            "tier_z_mm": [BUSWAY_Z0, BUSWAY_Z1],
        },
        "chilled_water": {
            "under_floor_mm": len_chw,
            "in_clear_height_band_0_to_2600_mm": 0.0,
            "overhead_above_2600_mm": 0.0,
            "total_mm": len_chw,
            "tier_z_insulated_mm": [round(CHW_ZC - CHW_R, 2), round(CHW_ZC + CHW_R, 2)],
        },
    }

    max_bw_span = max(s["seg_max_span_mm"] for s in supports)

    return {
        "min_tray_busway_separation_mm": round(min_tb_sep, 2),
        "tray_min_sep_by_seg": tray_min_sep,
        "busway_min_sep_by_seg": bw_min_sep,
        "tray_busway_pairs": tb_pairs,
        "sprinkler_clearances": spr_diag,
        "pdu_clearances": pdu_diag,
        "length_split": length_split,
        "support_summary": {
            "busway_support_count": len(supports),
            "max_unsupported_span_mm": max_bw_span,
            "code_limit_mm": BUSWAY_SUPPORT_MAX_SPACING,
        },
        "drop_summary": {
            "total_drops": len(drops),
            "chilled_water_drops": sum(1 for d in drops if d["service"] == "CHILLED_WATER"),
            "busway_taps": sum(1 for d in drops if d["service"] == "POWER"),
            "cable_tray_drops": sum(1 for d in drops if d["service"] == "TELECOM"),
        },
    }


# ---------------------------------------------------------------------------
# IFC4 Model Builder
# ---------------------------------------------------------------------------
def build_ifc(out_path: str) -> None:
    racks, inrow_crahs, row_extents = build_bay_equipment()
    ceiling_sprinklers, inaisle_sprinklers = build_sprinkler_coords()
    supports = compute_busway_supports()
    drops = compute_service_drops(inrow_crahs)
    diag = compute_diagnostics(ceiling_sprinklers, inaisle_sprinklers, supports, drops)

    f = ifcopenshell.api.project.create_file(version="IFC4")

    # Project & millimetre units
    proj = ifcopenshell.api.root.create_entity(f, ifc_class="IfcProject", name="Meridian Data Center - Phase 1")
    proj.GlobalId = deterministic_guid("project")
    proj.Description = "Data Hall 1 (hall_seed005_d100) Coordinated MEP & Architectural Model"
    ifcopenshell.api.unit.assign_unit(f, length={"is_metric": True, "raw": "MILLIMETRES"})

    ctx_model = ifcopenshell.api.context.add_context(f, context_type="Model")
    ctx_body = ifcopenshell.api.context.add_context(
        f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=ctx_model
    )

    # Spatial structure: IfcProject -> IfcSite -> IfcBuilding -> IfcBuildingStorey -> IfcSpace
    site = ifcopenshell.api.root.create_entity(f, ifc_class="IfcSite", name="Meridian Site")
    site.GlobalId = deterministic_guid("site")
    bldg = ifcopenshell.api.root.create_entity(f, ifc_class="IfcBuilding", name="Meridian Data Center")
    bldg.GlobalId = deterministic_guid("building")
    storey = ifcopenshell.api.root.create_entity(f, ifc_class="IfcBuildingStorey", name="Data Hall 1")
    storey.GlobalId = deterministic_guid("storey")
    storey.Elevation = 0.0
    space = ifcopenshell.api.root.create_entity(f, ifc_class="IfcSpace", name="Data Hall 1", predefined_type="INTERNAL")
    space.GlobalId = deterministic_guid("space")

    ifcopenshell.api.aggregate.assign_object(f, relating_object=proj, products=[site])
    ifcopenshell.api.aggregate.assign_object(f, relating_object=site, products=[bldg])
    ifcopenshell.api.aggregate.assign_object(f, relating_object=bldg, products=[storey])
    ifcopenshell.api.aggregate.assign_object(f, relating_object=storey, products=[space])

    eye4 = np.eye(4)
    for sp_ent in (site, bldg, storey, space):
        ifcopenshell.api.geometry.edit_object_placement(f, product=sp_ent, matrix=eye4)

    # Shared placement/geometry helpers (strictly 2D profile points; matrix translations in METRES!)
    pt2_zero = f.createIfcCartesianPoint((0.0, 0.0))
    dir2_x = f.createIfcDirection((1.0, 0.0))
    pos2_zero = f.createIfcAxis2Placement2D(pt2_zero, dir2_x)
    pt3_zero = f.createIfcCartesianPoint((0.0, 0.0, 0.0))
    dir3_z = f.createIfcDirection((0.0, 0.0, 1.0))
    dir3_x = f.createIfcDirection((1.0, 0.0, 0.0))
    pos3_zero = f.createIfcAxis2Placement3D(pt3_zero, dir3_z, dir3_x)

    def make_rect_solid_rep(w_mm: float, d_mm: float, h_mm: float):
        prof = f.createIfcRectangleProfileDef("AREA", None, pos2_zero, float(w_mm), float(d_mm))
        solid = f.createIfcExtrudedAreaSolid(prof, pos3_zero, dir3_z, float(h_mm))
        return f.createIfcShapeRepresentation(ctx_body, "Body", "SweptSolid", [solid])

    def make_cyl_solid_rep(r_mm: float, h_mm: float):
        prof = f.createIfcCircleProfileDef("AREA", None, pos2_zero, float(r_mm))
        solid = f.createIfcExtrudedAreaSolid(prof, pos3_zero, dir3_z, float(h_mm))
        return f.createIfcShapeRepresentation(ctx_body, "Body", "SweptSolid", [solid])

    def make_poly_solid_rep(pts_2d_mm: list[tuple[float, float]], h_mm: float):
        closed = list(pts_2d_mm) + [pts_2d_mm[0]]
        ifc_pts = [f.createIfcCartesianPoint((float(x), float(y))) for x, y in closed]
        poly = f.createIfcPolyline(ifc_pts)
        prof = f.createIfcArbitraryClosedProfileDef("AREA", None, poly)
        solid = f.createIfcExtrudedAreaSolid(prof, pos3_zero, dir3_z, float(h_mm))
        return f.createIfcShapeRepresentation(ctx_body, "Body", "SweptSolid", [solid])

    def place_z_rot(ent, cx_mm: float, cy_mm: float, z0_mm: float, rot_deg: float = 0.0):
        M = np.eye(4)
        rad = math.radians(rot_deg)
        c, s = math.cos(rad), math.sin(rad)
        M[0, 0], M[0, 1] = c, -s
        M[1, 0], M[1, 1] = s, c
        M[0, 3], M[1, 3], M[2, 3] = cx_mm / 1000.0, cy_mm / 1000.0, z0_mm / 1000.0
        ifcopenshell.api.geometry.edit_object_placement(f, product=ent, matrix=M)

    def place_axis_run(ent, axis: str, fixed_mm: float, start_mm: float, zc_mm: float):
        """Place an element whose profile is in local XY and length extrudes along local +Z."""
        M = np.eye(4)
        if axis == "X":
            # local X (width) -> +Y, local Y (height) -> +Z, local Z (length) -> +X (det = +1)
            M[:3, :3] = np.array([
                [0.0, 0.0, 1.0],
                [1.0, 0.0, 0.0],
                [0.0, 1.0, 0.0],
            ])
            M[0, 3], M[1, 3], M[2, 3] = start_mm / 1000.0, fixed_mm / 1000.0, zc_mm / 1000.0
        else:
            # local X (width) -> -X, local Y (height) -> +Z, local Z (length) -> +Y (det = +1)
            M[:3, :3] = np.array([
                [-1.0, 0.0, 0.0],
                [0.0, 0.0, 1.0],
                [0.0, 1.0, 0.0],
            ])
            M[0, 3], M[1, 3], M[2, 3] = fixed_mm / 1000.0, start_mm / 1000.0, zc_mm / 1000.0
        ifcopenshell.api.geometry.edit_object_placement(f, product=ent, matrix=M)

    def add_pset(ent, pset_name: str, props: dict):
        ps = ifcopenshell.api.pset.add_pset(f, product=ent, name=pset_name)
        ps.GlobalId = deterministic_guid(f"{ent.GlobalId}.{pset_name}")
        ifcopenshell.api.pset.edit_pset(f, pset=ps, properties=props)

    contained_products = []

    # -----------------------------------------------------------------------
    # 1. Access Floor (IfcSlab / FLOOR, 35 mm panel following L-shaped room outline, Z = -35..0)
    # -----------------------------------------------------------------------
    access_floor = ifcopenshell.api.root.create_entity(
        f, ifc_class="IfcSlab", name="Access Floor", predefined_type="FLOOR"
    )
    access_floor.GlobalId = deterministic_guid("access_floor")
    access_floor.ObjectType = "AccessFloor"
    ifcopenshell.api.geometry.assign_representation(
        f, product=access_floor, representation=make_poly_solid_rep(ROOM_POLYGON_MM, 35.0)
    )
    place_z_rot(access_floor, 0.0, 0.0, Z_ACCESS_FLOOR_BOT, 0.0)
    add_pset(access_floor, "Pset_DCM_AccessFloor", {
        "PanelThickness_mm": 35.0,
        "PlenumDepth_mm": 565.0,
        "UnderFloorClearance_mm": UNDERFLOOR_CLEAR_UNDER_PANEL_MM,
        "TopElevation_mm": Z_ACCESS_FLOOR_TOP,
        "StructuralSlabElevation_mm": Z_STRUCTURAL_SLAB,
        "TilePitch_mm": 600.0,
    })
    contained_products.append(access_floor)

    # -----------------------------------------------------------------------
    # 2. Structural Columns (8 x IfcColumn / COLUMN, 600 x 600 x 3050 mm, Z = 0..3050)
    # -----------------------------------------------------------------------
    for cname, grid_ref, cx, cy in COLUMNS:
        col = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcColumn", name=cname, predefined_type="COLUMN"
        )
        col.GlobalId = deterministic_guid(cname)
        col.ObjectType = "StructuralColumn"
        ifcopenshell.api.geometry.assign_representation(
            f, product=col, representation=make_rect_solid_rep(COLUMN_SIZE_MM, COLUMN_SIZE_MM, COLUMN_HEIGHT_MM)
        )
        place_z_rot(col, cx, cy, 0.0, 0.0)
        add_pset(col, "Pset_DCM_Column", {
            "GridRef": grid_ref,
            "Width_mm": COLUMN_SIZE_MM,
            "Depth_mm": COLUMN_SIZE_MM,
            "Height_mm": COLUMN_HEIGHT_MM,
        })
        contained_products.append(col)

    # -----------------------------------------------------------------------
    # 3. Server & Distributor Cabinets (94 x IfcFurniture / USERDEFINED / "Rack")
    # -----------------------------------------------------------------------
    for r in racks:
        ent = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcFurniture", name=r["name"], predefined_type="USERDEFINED"
        )
        ent.GlobalId = deterministic_guid(r["name"])
        ent.ObjectType = "Rack"
        ifcopenshell.api.geometry.assign_representation(
            f, product=ent, representation=make_rect_solid_rep(r["w"], r["d"], r["h"])
        )
        place_z_rot(ent, r["x0"] + r["w"] / 2.0, r["y0"] + r["d"] / 2.0, 0.0, r["rot_deg"])
        add_pset(ent, "Pset_DCM_Rack", {
            "Row": r["row"],
            "CabinetType": r["cab_type"],
            "TileAddress": r["tile"],
            "Width_mm": float(r["w"]),
            "Depth_mm": float(r["d"]),
            "Height_mm": float(r["h"]),
            "RU": 42,
            "Facing": r["facing"],
            "Power_kW": 8.0,
            "Load_kg": 1363.0,
        })
        contained_products.append(ent)

    # -----------------------------------------------------------------------
    # 4. CRAH Units (4 perimeter + 12 in-row = 16 x IfcUnitaryEquipment / AIRHANDLER)
    # -----------------------------------------------------------------------
    for c in PERIMETER_CRAHS:
        ent = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcUnitaryEquipment", name=c["name"], predefined_type="AIRHANDLER"
        )
        ent.GlobalId = deterministic_guid(c["name"])
        ent.ObjectType = "CRAH"
        ifcopenshell.api.geometry.assign_representation(
            f, product=ent, representation=make_rect_solid_rep(c["w"], c["d"], c["h"])
        )
        place_z_rot(ent, c["x0"] + c["w"] / 2.0, c["y0"] + c["d"] / 2.0, 0.0, c["rot_deg"])
        add_pset(ent, "Pset_DCM_CRAH", {
            "Placement": "PERIMETER",
            "Row": "PERIMETER",
            "TileAddress": c["tile"],
            "Width_mm": float(c["w"]),
            "Depth_mm": float(c["d"]),
            "Height_mm": float(c["h"]),
            "Capacity_kW": 100.0,
            "Airflow_m3h": 20000.0,
            "Facing": c["facing"],
            "Service": "CHILLED WATER, DN100",
        })
        contained_products.append(ent)

    for c in inrow_crahs:
        ent = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcUnitaryEquipment", name=c["name"], predefined_type="AIRHANDLER"
        )
        ent.GlobalId = deterministic_guid(c["name"])
        ent.ObjectType = "CRAH"
        ifcopenshell.api.geometry.assign_representation(
            f, product=ent, representation=make_rect_solid_rep(c["w"], c["d"], c["h"])
        )
        place_z_rot(ent, c["x0"] + c["w"] / 2.0, c["y0"] + c["d"] / 2.0, 0.0, c["rot_deg"])
        add_pset(ent, "Pset_DCM_CRAH", {
            "Placement": "IN_ROW",
            "Row": c["row"],
            "TileAddress": c["tile"],
            "Width_mm": float(c["w"]),
            "Depth_mm": float(c["d"]),
            "Height_mm": float(c["h"]),
            "Capacity_kW": 50.0,
            "Airflow_m3h": 9000.0,
            "Facing": c["facing"],
            "Service": "CHILLED WATER, DN50",
        })
        contained_products.append(ent)

    # -----------------------------------------------------------------------
    # 5. PDUs (4 x IfcElectricDistributionBoard / DISTRIBUTIONBOARD)
    # -----------------------------------------------------------------------
    for p in PDUS:
        ent = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcElectricDistributionBoard", name=p["name"], predefined_type="DISTRIBUTIONBOARD"
        )
        ent.GlobalId = deterministic_guid(p["name"])
        ent.ObjectType = "PDU"
        ifcopenshell.api.geometry.assign_representation(
            f, product=ent, representation=make_rect_solid_rep(p["w"], p["d"], p["h"])
        )
        place_z_rot(ent, p["x0"] + p["w"] / 2.0, p["y0"] + p["d"] / 2.0, 0.0, p["rot_deg"])
        pd = diag["pdu_clearances"][p["name"]]
        add_pset(ent, "Pset_DCM_PDU", {
            "ServesRow": p["row"],
            "TileAddress": p["tile"],
            "Width_mm": float(p["w"]),
            "Depth_mm": float(p["d"]),
            "Height_mm": float(p["h"]),
            "Rating_kVA": 225.0,
            "Facing": p["facing"],
            "WorkingSpace_mm": 900.0,
            "DedicatedSpaceAbove_mm": 1800.0,
            "HorizontalClearanceToNearestCHW_mm": pd["horizontal_clearance_to_nearest_chw_mm"],
            "VerticalOffsetCHWMinusPDUTop_mm": pd["vertical_offset_chw_minus_pdu_top_mm"],
            "CHWInDedicatedSpaceAbove": False,
        })
        contained_products.append(ent)

    # -----------------------------------------------------------------------
    # 6. Cold-Aisle Containment CAC-BC (4 Roof Panels + 4 End Doors)
    # -----------------------------------------------------------------------
    for rname, x0, x1 in CONTAINMENT_ROOFS:
        ent = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcPlate", name=rname, predefined_type="SHEET"
        )
        ent.GlobalId = deterministic_guid(rname)
        ent.ObjectType = "ContainmentRoof"
        length = x1 - x0
        ifcopenshell.api.geometry.assign_representation(
            f, product=ent, representation=make_rect_solid_rep(length, CONTAINMENT_ROOF_WIDTH, CONTAINMENT_ROOF_THK)
        )
        place_z_rot(ent, (x0 + x1) / 2.0, CONTAINMENT_Y_CENTER, CONTAINMENT_ROOF_Z0, 0.0)
        add_pset(ent, "Pset_DCM_Containment", {
            "Tag": "CAC-BC",
            "Component": "ROOF_PANEL",
            "Contains": "ROWS B / C",
            "Length_mm": float(length),
            "Width_mm": CONTAINMENT_ROOF_WIDTH,
            "Thickness_mm": CONTAINMENT_ROOF_THK,
            "UndersideElevation_mm": CONTAINMENT_ROOF_Z0,
        })
        contained_products.append(ent)

    for dname, x0, x1 in CONTAINMENT_DOORS:
        ent = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcDoor", name=dname, predefined_type="DOOR"
        )
        ent.GlobalId = deterministic_guid(dname)
        ent.ObjectType = "ContainmentDoor"
        ent.OverallHeight = CONTAINMENT_DOOR_H
        ent.OverallWidth = CONTAINMENT_ROOF_WIDTH
        thk = x1 - x0
        ifcopenshell.api.geometry.assign_representation(
            f, product=ent, representation=make_rect_solid_rep(thk, CONTAINMENT_ROOF_WIDTH, CONTAINMENT_DOOR_H)
        )
        place_z_rot(ent, (x0 + x1) / 2.0, CONTAINMENT_Y_CENTER, 0.0, 0.0)
        add_pset(ent, "Pset_DCM_Containment", {
            "Tag": "CAC-BC",
            "Component": "END_DOOR",
            "Contains": "ROWS B / C",
            "Thickness_mm": float(thk),
            "Width_mm": CONTAINMENT_ROOF_WIDTH,
            "Height_mm": CONTAINMENT_DOOR_H,
        })
        contained_products.append(ent)

    # -----------------------------------------------------------------------
    # 7. Sprinkler Heads (94 Ceiling + 10 In-Aisle = 104 x IfcFireSuppressionTerminal / SPRINKLER)
    # -----------------------------------------------------------------------
    for sname, sx, sy, sz in ceiling_sprinklers:
        ent = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcFireSuppressionTerminal", name=sname, predefined_type="SPRINKLER"
        )
        ent.GlobalId = deterministic_guid(sname)
        ent.ObjectType = "CeilingSprinkler"
        ifcopenshell.api.geometry.assign_representation(
            f, product=ent, representation=make_cyl_solid_rep(25.0, Z_CEILING_SOFFIT - sz)
        )
        place_z_rot(ent, sx, sy, sz, 0.0)
        sd = diag["sprinkler_clearances"][sname]
        add_pset(ent, "Pset_DCM_Sprinkler", {
            "SprinklerType": "CEILING",
            "DeflectorElevation_mm": sz,
            "Standoff_mm": SPRINKLER_STANDOFF_MM,
            "VerticalClearanceToTray_mm": sd["tray_vertical_clearance_mm"],
            "VerticalClearanceToBusway_mm": sd["busway_vertical_clearance_mm"],
            "VerticalClearanceToCHW_mm": sd["chw_vertical_clearance_mm"],
            "TrayPassesUnderXY": sd["tray_passes_under"],
            "BuswayPassesUnderXY": sd["busway_passes_under"],
            "CHWPassesUnderXY": sd["chw_passes_under"],
        })
        contained_products.append(ent)

    for sname, sx, sy, sz in inaisle_sprinklers:
        ent = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcFireSuppressionTerminal", name=sname, predefined_type="SPRINKLER"
        )
        ent.GlobalId = deterministic_guid(sname)
        ent.ObjectType = "InAisleSprinkler"
        ifcopenshell.api.geometry.assign_representation(
            f, product=ent, representation=make_cyl_solid_rep(25.0, CONTAINMENT_ROOF_Z0 - sz)
        )
        place_z_rot(ent, sx, sy, sz, 0.0)
        sd = diag["sprinkler_clearances"][sname]
        add_pset(ent, "Pset_DCM_Sprinkler", {
            "SprinklerType": "IN_AISLE",
            "DeflectorElevation_mm": sz,
            "Standoff_mm": SPRINKLER_STANDOFF_MM,
            "VerticalClearanceToTray_mm": sd["tray_vertical_clearance_mm"],
            "VerticalClearanceToBusway_mm": sd["busway_vertical_clearance_mm"],
            "VerticalClearanceToCHW_mm": sd["chw_vertical_clearance_mm"],
            "TrayPassesUnderXY": sd["tray_passes_under"],
            "BuswayPassesUnderXY": sd["busway_passes_under"],
            "CHWPassesUnderXY": sd["chw_passes_under"],
        })
        contained_products.append(ent)

    # -----------------------------------------------------------------------
    # 8. MEP Systems & Straight Axis-Aligned Service Segments (Under-Floor Plenum)
    # -----------------------------------------------------------------------
    sys_tray = ifcopenshell.api.system.add_system(f, ifc_class="IfcSystem")
    sys_tray.GlobalId = deterministic_guid("sys.tray")
    sys_tray.Name = "Telecom Cable Tray (CT-1)"

    sys_busway = ifcopenshell.api.system.add_system(f, ifc_class="IfcSystem")
    sys_busway.GlobalId = deterministic_guid("sys.busway")
    sys_busway.Name = "Power Busway (BW-1)"

    sys_chw = ifcopenshell.api.system.add_system(f, ifc_class="IfcSystem")
    sys_chw.GlobalId = deterministic_guid("sys.chw")
    sys_chw.Name = "Chilled Water (CHW-1)"

    tray_ents = []
    for seg_name, axis, fixed, start, end in TRAY_SEGMENTS:
        length = abs(end - start)
        lo = min(start, end)
        ent = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcCableCarrierSegment", name=seg_name, predefined_type="CABLELADDERSEGMENT"
        )
        ent.GlobalId = deterministic_guid(seg_name)
        ent.ObjectType = "CableTray"
        ifcopenshell.api.geometry.assign_representation(
            f, product=ent, representation=make_rect_solid_rep(TRAY_W, TRAY_H, length)
        )
        place_axis_run(ent, axis, fixed, lo, TRAY_ZC)
        add_pset(ent, "Pset_DCM_CableTray", {
            "Tag": "CT-1",
            "Service": "TELECOM",
            "Axis": axis,
            "Width_mm": TRAY_W,
            "Height_mm": TRAY_H,
            "Length_mm": round(length, 2),
            "Zone": "UNDER_FLOOR",
            "ElevationBand": "BELOW_FINISHED_FLOOR",
            "ElevationBottom_mm": TRAY_Z0,
            "ElevationTop_mm": TRAY_Z1,
            "ClearanceUnderAccessFloor_mm": round(Z_ACCESS_FLOOR_BOT - TRAY_Z1, 2),
            "MinClearSeparationToBusway_mm": diag["tray_min_sep_by_seg"][seg_name],
        })
        contained_products.append(ent)
        tray_ents.append(ent)
    ifcopenshell.api.system.assign_system(f, products=tray_ents, system=sys_tray)

    busway_ents = []
    seg_max_span_map = {s["segment"]: s["seg_max_span_mm"] for s in supports}
    for seg_name, axis, fixed, start, end in BUSWAY_SEGMENTS:
        length = abs(end - start)
        lo = min(start, end)
        ent = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcCableSegment", name=seg_name, predefined_type="BUSBARSEGMENT"
        )
        ent.GlobalId = deterministic_guid(seg_name)
        ent.ObjectType = "Busway"
        ifcopenshell.api.geometry.assign_representation(
            f, product=ent, representation=make_rect_solid_rep(BUSWAY_W, BUSWAY_H, length)
        )
        place_axis_run(ent, axis, fixed, lo, BUSWAY_ZC)
        add_pset(ent, "Pset_DCM_Busway", {
            "Tag": "BW-1",
            "Service": "POWER",
            "Axis": axis,
            "Width_mm": BUSWAY_W,
            "Height_mm": BUSWAY_H,
            "Length_mm": round(length, 2),
            "Zone": "UNDER_FLOOR",
            "ElevationBand": "BELOW_FINISHED_FLOOR",
            "ElevationBottom_mm": BUSWAY_Z0,
            "ElevationTop_mm": BUSWAY_Z1,
            "MaxSupportSpacingLimit_mm": BUSWAY_SUPPORT_MAX_SPACING,
            "ActualMaxSupportSpan_mm": seg_max_span_map[seg_name],
            "MinClearSeparationToTray_mm": diag["busway_min_sep_by_seg"][seg_name],
        })
        contained_products.append(ent)
        busway_ents.append(ent)
    ifcopenshell.api.system.assign_system(f, products=busway_ents, system=sys_busway)

    chw_ents = []
    for seg_name, axis, fixed, start, end in CHW_SEGMENTS:
        length = abs(end - start)
        lo = min(start, end)
        ent = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcPipeSegment", name=seg_name, predefined_type="RIGIDSEGMENT"
        )
        ent.GlobalId = deterministic_guid(seg_name)
        ent.ObjectType = "ChilledWaterPipe"
        ifcopenshell.api.geometry.assign_representation(
            f, product=ent, representation=make_cyl_solid_rep(CHW_R, length)
        )
        place_axis_run(ent, axis, fixed, lo, CHW_ZC)
        add_pset(ent, "Pset_DCM_Pipe", {
            "Tag": "CHW-1",
            "Service": "CHILLED_WATER",
            "Axis": axis,
            "NominalDiameter_mm": 100.0,
            "BareOD_mm": CHW_BARE_OD,
            "InsulationThickness_mm": CHW_INSUL_THK,
            "InsulatedOD_mm": CHW_INSUL_OD,
            "Length_mm": round(length, 2),
            "Zone": "UNDER_FLOOR",
            "ElevationBand": "BELOW_FINISHED_FLOOR",
            "CenterElevation_mm": CHW_ZC,
            "ElevationBottom_mm": round(CHW_ZC - CHW_R, 2),
            "ElevationTop_mm": round(CHW_ZC + CHW_R, 2),
        })
        contained_products.append(ent)
        chw_ents.append(ent)
    ifcopenshell.api.system.assign_system(f, products=chw_ents, system=sys_chw)

    # -----------------------------------------------------------------------
    # 9. Busway Support Pedestals (Additional Requirement 4: <= 1500 mm spacing)
    # -----------------------------------------------------------------------
    for sup in supports:
        ent = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcBuildingElementProxy", name=sup["name"], predefined_type="USERDEFINED"
        )
        ent.GlobalId = deterministic_guid(sup["name"])
        ent.ObjectType = "BuswaySupport"
        ifcopenshell.api.geometry.assign_representation(
            f, product=ent, representation=make_rect_solid_rep(sup["w"], sup["d"], sup["z1"] - sup["z0"])
        )
        place_z_rot(ent, sup["cx"], sup["cy"], sup["z0"], 0.0)
        add_pset(ent, "Pset_DCM_Support", {
            "SupportedSegment": sup["segment"],
            "Service": "POWER",
            "MaxSpacingLimit_mm": BUSWAY_SUPPORT_MAX_SPACING,
            "SegmentMaxSpan_mm": sup["seg_max_span_mm"],
        })
        contained_products.append(ent)

    # -----------------------------------------------------------------------
    # 10. Explicit Service Drops / Taps / Terminations (Additional Requirement 5)
    # -----------------------------------------------------------------------
    for drp in drops:
        ent = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcBuildingElementProxy", name=drp["name"], predefined_type="USERDEFINED"
        )
        ent.GlobalId = deterministic_guid(drp["name"])
        ent.ObjectType = drp["object_type"]
        h = drp["z1"] - drp["z0"]
        if drp["shape"] == "CYL":
            rep = make_cyl_solid_rep(drp["r"], h)
        else:
            rep = make_rect_solid_rep(drp["w"], drp["d"], h)
        ifcopenshell.api.geometry.assign_representation(f, product=ent, representation=rep)
        place_z_rot(ent, drp["cx"], drp["cy"], drp["z0"], 0.0)
        add_pset(ent, "Pset_DCM_Drop", {
            "Service": drp["service"],
            "Target": drp["target"],
            "ElevationBottom_mm": round(drp["z0"], 2),
            "ElevationTop_mm": round(drp["z1"], 2),
        })
        contained_products.append(ent)

    # Assign all products to Data Hall 1 storey
    ifcopenshell.api.spatial.assign_container(f, relating_structure=storey, products=contained_products)

    # Summary diagnostics property set on IfcBuildingStorey
    add_pset(storey, "Pset_DCM_HallSummary", {
        "HallId": "hall_seed005_d100",
        "RackCount": len(racks),
        "CRAHCount": len(PERIMETER_CRAHS) + len(inrow_crahs),
        "PDUCount": len(PDUS),
        "ColumnCount": len(COLUMNS),
        "SprinklerCount": len(ceiling_sprinklers) + len(inaisle_sprinklers),
        "TrayUnderFloorLength_mm": diag["length_split"]["telecom_cable_tray"]["under_floor_mm"],
        "TrayOverheadLength_mm": 0.0,
        "BuswayUnderFloorLength_mm": diag["length_split"]["power_busway"]["under_floor_mm"],
        "BuswayOverheadLength_mm": 0.0,
        "CHWUnderFloorLength_mm": diag["length_split"]["chilled_water"]["under_floor_mm"],
        "CHWOverheadLength_mm": 0.0,
        "MinTrayBuswaySeparation_mm": diag["min_tray_busway_separation_mm"],
        "BuswaySupportCount": diag["support_summary"]["busway_support_count"],
        "BuswayMaxUnsupportedSpan_mm": diag["support_summary"]["max_unsupported_span_mm"],
        "ServiceDropCount": diag["drop_summary"]["total_drops"],
    })

    # Ensure 100% byte-for-byte determinism across runs (all IfcRoot GUIDs + header timestamp)
    for rel_idx, rel in enumerate(f.by_type("IfcRelationship")):
        rel.GlobalId = deterministic_guid(f"rel.{rel.is_a()}.{rel_idx}")
    f.header.file_name.time_stamp = "2026-07-27T00:00:00"

    # Write IFC4 file
    out_dir = os.path.dirname(os.path.abspath(out_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    f.write(out_path)

    # Write drawing-note reconciliation & diagnostics log (Additional Requirement 6)
    reconciliation = {
        "hall_id": "hall_seed005_d100",
        "ifc_path": out_path,
        "drawing_notes_reconciled": [
            {"sheet": "A-101", "note": "Room outline 27000 x 24000 mm with 8400 x 8400 mm NE notch (no slab)", "application": "Modelled exact L-shaped 6-vertex polygon for 35 mm access floor panel; all equipment and MEP contained strictly inside outline."},
            {"sheet": "A-101", "note": "Access floor tile grid 600 mm from SW corner; structural grid 7050 + 7200 + 7200 mm (offset 150 mm from tile grid)", "application": "8 columns placed at exact structural intersections A1..B3 (600x600x3050 mm); bay sequences omit 2x600 mm bays at columns in Rows B and C per A-601."},
            {"sheet": "A-101", "note": "Row centrelines Y = 3000, 5935, 8400, 11335 mm; cold aisle 1330 mm (Row B-C), hot aisles 1800 mm clear", "application": "All 94 cabinets and 12 in-row CRAHs placed on exact centrelines and tile starts (D05, D10, D14, D19)."},
            {"sheet": "A-101", "note": "Cross aisle 1200 mm clear (ANSI/BICSI 002 6.6.4.3); east edge common at X = 12600 mm; west edge steps with bays", "application": "East half of every row starts at X = 12600 mm; containment CAC-BC stops at X = 11400 mm and restarts at X = 12600 mm with doors each side."},
            {"sheet": "A-101", "note": "Perimeter CRAHs 900 mm deep along south wall (Y = 0..900), centres spaced 8400 / 7800 / 8400 mm", "application": "CRAH-01..04 placed at tiles B01, P01, AC01, AQ01 (X = 600, 9000, 16800, 25200 mm), facing NORTH."},
            {"sheet": "A-101", "note": "Each PDU front flush with front face of served row (AN05, AM10, AL14, AO19)", "application": "PDU-01..04 (762x813x1959 mm) aligned flush to Y=2400 (S), 6470 (N), 7800 (S), 11870 (N) with exact facings."},
            {"sheet": "A-301", "note": "Finished floor = 0, access floor panel = 35 mm (-35..0), structural slab = -600 mm, plenum void = 565 mm", "application": "Access floor extruded Z = -35..0 mm; all MEP routed in under-floor plenum Z = -569.15..-60.0 mm."},
            {"sheet": "A-301", "note": "Under-floor tray top >= 20 mm below floor panel underside (-35 mm -> max top -55 mm) per ANSI/TIA-942-B 8.6.2", "application": "Cable tray CT-1 placed at Z = -187.0..-60.0 mm (25.0 mm clear below panel underside)."},
            {"sheet": "A-301", "note": "Ceiling soffit +3050 mm, sprinkler deflector 25.4 mm below soffit (+3024.6 mm), min clear height 2600 mm, column height 3050 mm", "application": "Columns run Z = 0..3050 mm; 94 ceiling deflectors placed at +3024.6 mm; 0 mm of MEP routed inside 0..2600 mm clear height."},
            {"sheet": "A-301", "note": "In-aisle sprinkler deflector +1890 mm (110 mm below +2000 mm containment roof underside)", "application": "10 in-aisle sprinkler heads modelled Z = 1890..2000 mm under CAC-BC roof panels."},
            {"sheet": "A-601", "note": "94 cabinets (44 C1, 44 C2, 2 N1, 4 N2), 4 perimeter CRAHs (1200x900), 12 in-row CRAHs (600x1070 / 600x1200), 4 PDUs (762x813x1959)", "application": "All 114 equipment items built verbatim from bay sequences and schedules."},
            {"sheet": "A-602", "note": "CAC-BC containment: 4 roof panels (1530 W x 55.5 THK, underside +2000), 4 end doors (60 x 2055.5)", "application": "4 roof panels split around Columns A1/B1 and cross aisle; 4 end doors placed flush outside panel ends with zero overlap."},
            {"sheet": "A-602", "note": "Pathway vertical budget: sprinkler standoff (460 mm below +3024.6 -> +2564.6) falls below 2600 mm clear height -> NO overhead pathway zone; 545 mm under-floor pathway zone (-600..-55)", "application": "100% of CT-1, BW-1, and CHW-1 main routing placed in three non-overlapping tiers inside the under-floor pathway zone (-569.15..-60.0 mm)."},
            {"sheet": "A-602", "note": "CT-1 Telecom Cable Tray 683x127 mm, 300 mm separation from power", "application": "Modelled at 683x127 mm; routed non-crossing with BW-1 with >= 314.5 mm horizontal separation on every segment pair."},
            {"sheet": "A-602", "note": "BW-1 Power Busway 128x147 mm, support at 1500 mm max", "application": f"Modelled at 128x147 mm; floor-mounted BuswaySupport pedestals placed at <= {diag['support_summary']['max_unsupported_span_mm']} mm spacing (below 1500 mm limit)."},
            {"sheet": "M-101", "note": "CHW entry at west wall (0, 12470), DN100 bare OD 114.3 mm, insulate 25 mm min (25.4 mm / ASTM C585 jacket OD 168.3 mm coordinated for clash)", "application": "Modelled CHW-1 at 168.3 mm insulated OD from (0, 12470), serving all 4 rows and all 16 CRAHs within <= 1850 mm."},
            {"sheet": "M-101", "note": "No piping within 1800 mm dedicated electrical space above any PDU (NFPA 70 110.26(E))", "application": "CHW routed under-floor at Z = -485 mm AND strictly outside all 4 PDU XY footprints (>= 415.85 mm horizontal clearance)."},
            {"sheet": "E-101", "note": "Busway + Telecom entry at west wall (0, 12470); 300 mm clear between tray and busway on >= 1 axis; busway support <= 1500 mm (NFPA 70 Art. 368); 900 mm PDU working space", "application": f"BW-01 enters at (0, 12830), CT-01 at (0, 12110) (314.5 mm clear); zero XY crossings so all tray-busway pairs >= {diag['min_tray_busway_separation_mm']} mm clear; busway supports <= {diag['support_summary']['max_unsupported_span_mm']} mm; all PDU working spaces completely clear."},
            {"sheet": "F-101", "note": "94 ceiling heads on 2500x2500 mm grid (relocated at notch walls and Col C2) + 10 in-aisle heads under CAC-BC (NFPA 13 10.2.7.4.2); 460 mm standoff; no sprinklers below access floor", "application": "All 104 heads modelled at exact drawing coordinates; zero overhead MEP infringes sprinkler standoff or NFPA 13 obstruction rules."},
        ],
        "diagnostics": {
            "min_tray_busway_separation_mm": diag["min_tray_busway_separation_mm"],
            "length_split": diag["length_split"],
            "pdu_clearances": diag["pdu_clearances"],
            "support_summary": diag["support_summary"],
            "drop_summary": diag["drop_summary"],
            "sprinkler_count": len(ceiling_sprinklers) + len(inaisle_sprinklers),
            "sprinkler_min_vertical_clearance_mm": {
                "ceiling_to_tray": round(Z_CEILING_DEFLECTOR - TRAY_Z1, 2),
                "ceiling_to_busway": round(Z_CEILING_DEFLECTOR - BUSWAY_Z1, 2),
                "ceiling_to_chw": round(Z_CEILING_DEFLECTOR - (CHW_ZC + CHW_R), 2),
                "inaisle_to_tray": round(Z_INAISLE_DEFLECTOR - TRAY_Z1, 2),
                "inaisle_to_busway": round(Z_INAISLE_DEFLECTOR - BUSWAY_Z1, 2),
                "inaisle_to_chw": round(Z_INAISLE_DEFLECTOR - (CHW_ZC + CHW_R), 2),
            },
        },
    }
    rec_path = os.path.join(out_dir, "reconciliation.json")
    with open(rec_path, "w", encoding="utf-8") as rf:
        json.dump(reconciliation, rf, indent=2)


if __name__ == "__main__":
    OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else "output/model.ifc"
    build_ifc(OUT_PATH)
