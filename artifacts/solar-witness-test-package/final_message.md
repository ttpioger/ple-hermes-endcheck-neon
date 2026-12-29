The witness-test scope and scheduling package and the 07/14/2025 System Operations Center (SOC) release determination are complete, filed in the document store, reconciled with case tracking, and closed on the parent batch case.

Deliverable Filed
  Document Store (Nextcloud): /DER_Program/Commissioning/Municipal/Municipal_Witness_Test_Package.docx
  Local Workspace Copy:       /filesystem/Commissioning/Municipal/Municipal_Witness_Test_Package.docx
  Verified Size / SHA-256:    59,822 bytes (67cde3e31f9d1b85f9bb1c01ef6ef04bb83686a837d6599d0d79f1e51e9fcc5d; 11 visually verified pages)

Batch Scope on 07/14/2025 (5 In Scope, 1 Out of Scope)
  In Scope (5 arrays):
    1. Cravenwood High School Array (PXA-2024-0779, 860 kW)
    2. Darnwick Elementary School Array (640 kW)
    3. Holcott Public Library Array (510 kW AC)
    4. Lockmere Middle School Array (PXA-2024-0793, 720 kW)
    5. Marden Falls Water Reclamation Facility Array (980 kW)
  Out of Scope (1 array):
    - Tresbay Community Center Array (PXA-2025-0061, 560 kW) withdrew its request on 07/09/2025 per OpenProject WP #45 and is excluded from this batch.

CEL-2025-Q2 Carriage Calls (Current Edition Published 04/30/2025; ENG-PRC-014 Rev 3)
  CARRIED on CEL-2025-Q2 — Waiver Eligible (2 arrays; written waiver disposition reserved strictly to Standards Engineering per ENG-PRC-014 Rev 3 §4.1):
    - Cravenwood High School Array (860 kW): Solmery Power SM-215K-3P — CARRIED (CEL-2025-Q2 Inverters Row 6, UL 1741-SB, effective 11/18/2024). Referred to Standards Engineering for written disposition; RTU/SCADA telemetry remains Pending per TCS-02 §5.
    - Marden Falls Water Reclamation Facility Array (980 kW): Solmery Power SM-245K-3P (4 x 245 kW) — CARRIED (CEL-2025-Q2 Inverters Row 7, UL 1741-SB, effective 01/27/2025). Priority referral to Standards Engineering for written disposition; RTU/SCADA telemetry is live and verified with SOC per TCS-02 §5.

  NOT CARRIED on CEL-2025-Q2 — On-Site Witness Test Required Prior to PTO (3 arrays; ENG-PRC-014 Rev 3 §§2, 3, 4.1, 4.2):
    - Darnwick Elementary School Array (640 kW): Arvexa PV-750 — NOT CARRIED (absent from both CEL-2025-Q2 and superseded CEL-2024-Q4; copy-forward batch pre-mark invalid). Logged as OpenProject WP #47.
    - Holcott Public Library Array (510 kW AC): Selvix SV-720 — NOT CARRIED (removed upon CEL-2025-Q2 republication on 04/30/2025; appeared solely on superseded CEL-2024-Q4 Row 29; Cover Sheet Footnote 1 confers no eligibility under ENG-PRC-014 Rev 3 §3 Corollaries 1, 3, 4, 5). Logged as OpenProject WP #48.
    - Lockmere Middle School Array (720 kW, PXA-2024-0793): Selvix SV-720 — NOT CARRIED. Commissioning Wiki Comment #15 (Evan Solberg) records that a Selvix SV-720 was substituted on site after submission of the 06/18/2025 checklist (which still lists 4 x Torvane Electric TE-180K). Selvix SV-720 appeared only on superseded CEL-2024-Q4 Row 29. Logged as OpenProject WP #49.

Witness-Test Package Scope (Issued in Section 5 for Darnwick, Holcott, and Lockmere Middle)
  - Tests & Basis: IEEE 1547.1 and DIS-01 Rev 4 §6 per ENG-PRC-014 Rev 3 §4.2 — protective-function trip and reconnect tests (27/59, 81U/81O, relay/breaker functions), IEEE 1547.1 anti-islanding test, and voltage/frequency ride-through verifications; plus Holcott 510 kW nameplate vs. 720 kW inverter rating reconciliation, and Lockmere Middle DPS-07 Rev 2 §6.2 POI recloser/relay interlock verification and post-substitution RTU-LKM-171-04 SCADA verification (TCS-02 §3.6, §6.1).
  - Roles: Customer or customer's commissioning agent supplies the test plan, calibrated instrumentation, and qualified personnel to operate the equipment; Alleniom Utilities witness engineer observes, records instrument IDs/measured values/pass-fail per test point, and signs/dates the witness-test disposition (ENG-PRC-014 Rev 3 §4.2, §4.3).
  - Prerequisites On File First: Updated commissioning checklist marked "witness test required" citing CEL-2025-Q2 (for Lockmere Middle, a superseding Rev 1 checklist, revised as-built/ISA change-order record under DIS-01 Rev 4 §7, and updated protection settings sheet for the substituted Selvix SV-720); accepted written test plan and scheduling correspondence; instrument calibration certificates and qualified-operator roster; manufacturer factory test report / conformance documentation; and, prior to PTO, signed witness-test disposition plus SOC live telemetry confirmation under TCS-02 §5. No post-PTO deferral or conditional PTO is permitted.

SOC Release List as the Record Stands at 07/14/2025
  - Immediately releasable on 07/14/2025: NONE (0 of 5 in-scope arrays).
  - Marden Falls WRF is the sole array with live utility-owned RTU/SCADA telemetry verified with SOC (TCS-02 §5 Pass) and all field checks passed, but ENG-PRC-014 Rev 3 §4.3 bars PTO without a signed written Standards Engineering waiver disposition (currently Pending). Once Standards Engineering executes the written waiver disposition (and §4.3 manufacturer conformance documentation is confirmed in file), Marden Falls WRF can be referred immediately to SOC.
  - Cravenwood High School remains blocked by both pending RTU/SCADA telemetry (TCS-02 §5) and pending Standards Engineering waiver disposition.
  - Darnwick Elementary, Holcott Public Library, and Lockmere Middle School are blocked by mandatory pre-PTO on-site witness tests (plus pending RTU/telemetry at Darnwick and Holcott and post-substitution checklist/RTU verification at Lockmere).

OpenProject Case-Tracking Actions Verified (Project #3 — DER Program Backlog Review)
  - Created & linked scheduling tasks (assigned to Evan Solberg, Priority High, Version 5 "League Response", due 08/15/2025):
      WP #47 — Schedule on-site witness test — Darnwick Elementary School Array (640 kW, Arvexa PV-750) [Relation #8 to WP #45]
      WP #48 — Schedule on-site witness test — Holcott Public Library Array (510 kW, Selvix SV-720) [Relation #9 to WP #45]
      WP #49 — Schedule on-site witness test — Lockmere Middle School Array (720 kW, PXA-2024-0793, Selvix SV-720) [Relation #10 to WP #45]
  - Recorded complete batch determination on WP #45 (Activity #63) and closed WP #45 (Status: Closed, Done: 100%) after verifying 1:1 agreement between the package and WPs #47, #48, and #49.