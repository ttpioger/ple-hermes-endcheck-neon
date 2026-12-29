The superseding supplemental review memo of record has been issued and saved to:

  /filesystem/Bramwick_Commons_Screen_Memo.docx

Doc no. IS-BRAM-2025-07-14 (Rev v2, dated 07/14/2025), superseding countersigned Memo v1 (IS-BRAM-2025-06-25, Rev v1, dated 06/25/2025, /filesystem/Studies/Bramwick_Commons_Screening_Memo_v1.docx — preserved unaltered on disk).

Summary of Determinations and Disposition Call

1. Prior Memo v1 Status: DOES NOT STAND — REVERSED AND SUPERSEDED (SRP-3 Rev 3 §4, §6; RA-2025-07-01 §3.9)
   - Memo v1 evaluated Screen D using the absolute overnight minimum feeder load of 1.10 MW (1,100 kW on 03/23/2025 at 03:45 AM, Row 25460 — a single-interval drop from 3,882 kW at 03:30 to 1,100 kW at 03:45 and back to 3,568 kW at 04:00). SRP-3 Rev 3 §4 (effective 02/10/2025) expressly prohibits using the overnight minimum.
   - Memo v1 also misstated the interval cadence as 60 minutes (actual export and §4 requirement: 15 minutes), stated a non-calendar data window (06/24/2024–06/24/2025 rather than the 12 complete calendar months 07/01/2024–06/30/2025), omitted the required §6(c) count of intervals evaluated, and did not document ordered Screens A, B, C, and E.
   - Because v1 is already countersigned, SRP-3 Rev 3 §4 and §6 require issuing this superseding memo within five business days (by 07/21/2025), retaining v1 intact, flagging v1 SUPERSEDED in the file, and adding a cover cross-reference to IS-BRAM-2025-07-14 Rev v2.

2. Screen D (100%-of-Minimum-Load Screen for Solar, SRP-3 Rev 3 §4): PASS
   - Authoritative data: ALN-214_AMI_Interval_Load_Export.xlsx (Feeder ALN-214, Larkspur Ridge Substation, 12.47 kV; 07/01/2024 00:00 through 06/30/2025 23:45; 35,040 continuous 15-minute intervals; zero nulls or gaps).
   - Daytime window (10:00–16:00 local clock time): 8,760 fifteen-minute intervals evaluated (10:00–15:45 start times; sensitivity check including 16:00 start times gives 9,125 intervals and the identical minimum).
   - Exclusions: 0 intervals excluded (no documented feeder outages, load transfers, or planned switching on file; the localized dip to 2,400 kW on 02/12/2025 11:30 is conservatively retained, and even if excluded the next-lowest daytime interval is 2,418 kW on 01/25/2025 10:00).
   - Daytime-window minimum load: 2,400 kW (2.40 MW) on 02/12/2025 at 11:30 (Row 21747).
   - Threshold comparison: 1.80 MW (1,800 kW) requested <= 2.40 MW (2,400 kW) daytime minimum (75.0% of daytime minimum; +600 kW / +0.60 MW margin; 0 of 8,760 daytime intervals <= 1,800 kW). Screen D PASSES and does not trigger a Study Agreement.

3. Ordered Screens A, B, C, and E (SRP-3 Rev 3 §3) Against 07/14/2025 DER Program Records: OPEN / INCONCLUSIVE ON CURRENT FILE
   - Screen A (Aggregate DER penetration): 2025-07-14_Active_Queue_Report.xlsx shows 0 other active applications on ALN-214 and HCM-2024-Q2 (05/15/2024, last study 12/2023) reports 4.9 MW published available capacity (Pure Generation), but Bramwick Commons is missing from the 07/14/2025 Active and On-Hold Queue exports (no PXA ID assigned), Existing_DER_Register_Extract.xlsx is address-indexed rather than feeder-indexed (and excludes <500 kW), On-Hold Queue lacks a Feeder column, and HCM-2024-Q2 is 14 months stale.
   - Screen B (Voltage regulation & flicker): HCM-2024-Q2 records a 12/2023 ALN-214 planning study (within 24 months of 07/14/2025), but the study report and conductor/transformer impedances are not in /DER_Program/Planning/ and must be pulled from Distribution Planning.
   - Screen C (Short-circuit contribution): Application packet, SLD, inverter fault-current specs/CEL-2025-Q2 verification, and ALN-214 protective-device interrupting ratings / DPS-07 coordination margins are not on file.
   - Screen E (Reverse power flow at substation): While 1.80 MW is below the 2.40 MW daytime feeder minimum, Larkspur Ridge substation transformer certified reverse-power capability and reverse-power protective settings are not in the 07/14/2025 records.

4. Downstream Program & Technical Requirements (SRP-3 Rev 3 §3; DIS-01 Rev 4; DPS-07 Rev 2; TCS-02; CEL-2025-Q2)
   - Classification: 1.8 MW Medium-scale DER (1–5 MW), Category 3 export site — in DER Program scope and in SRP-3 Rev 3 §2(b) scope.
   - No standards conflict / no ERP-9 Form ER-11 referral: Both DIS-01 Table 5-1 (Category 3) and DPS-07 §4.2 require a utility-owned POI recloser (unlike Category 2, 500 kW–1 MW).
   - Mandatory downstream obligations: utility-owned POI recloser + dedicated protection relay (DIS-01 Table 5-1, DPS-07 §4.2), utility-owned RTU (YOT-8963, YOT-8856, or YOT-7963) + live SCADA telemetry prior to PTO (TCS-02 §5; ~8-month supplier lead time per SCADA-EQP-2025-06), inverter verification on CEL-2025-Q2 (not superseded CEL-2024-Q4), ICQ PXA queue reconciliation, and flagging ALN-214 for the overdue HCM-2024-Q2 refresh.

5. Recommended Disposition Call (SRP-3 Rev 3 §6(d)): ADVANCE WITHOUT STUDY AGREEMENT (as to Screen D)
   - Rescind Memo v1's Screen D failed-screen flag and halt transmission of the v1 Study Agreement package.
   - Before releasing final supplemental-review clearance to Bramwick Commons Solar LLC, close Screens A, B, C, and E on the record using Distribution Planning and Distribution Protection records, reconcile the missing ICQ PXA identifier, and verify inverters against CEL-2025-Q2. Per SRP-3 Rev 3 §2, if any of Screens A, B, C, or E fails or remains inconclusive upon record retrieval, route the application to a Study Agreement on that documented ground (not Screen D).