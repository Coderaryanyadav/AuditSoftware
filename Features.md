 
 
 
 
 
 
 
THE BLUEPRINT FOR MODERN
SFB RBIA AUDIT SOFTWARE

COMPLETE 7-PART MASTER EDITION (v2.1)

 
 
 
 
 
 
 
 
 
 
 
 
Dedicated to Internal Auditors, Risk Leaders, and Software Architects
building transparent, zero-subjectivity assurance systems
for Indian Banking.

ENTERPRISE BANKING ARCHITECTURE & DEVELOPER BLUEPRINT

THE BLUEPRINT FOR MODERN
SFB RBIA AUDIT SOFTWARE

A Zero-Subjectivity, Lifecycle-Driven Engineering Manual Aligned with
RBI (Small Finance Banks – Internal Audit Function) Directions, 2026
 

COMPLETE 7-PART MASTER EDITION (42 CHAPTERS • EDITION v2.1)
31 PostgreSQL Tables  •  26 Universal 18-Char IDs  •  175 Formal QA/UAT Cases
5-Role Zero-Dependency Accountability  •  Zero-Stall Deemed Auto-Fallback

 
 
 
 
AUTHORED BY
JAGDEEP YADAV, CISA
Vice President — IT / IS Audit & Regulatory Assurance

7" × 10" Paperback Print Edition  •  Mumbai, India  •  December 2026

COPYRIGHT, INTELLECTUAL PROPERTY & REGULATORY NOTICE

The Blueprint for Modern SFB RBIA Audit Software — Complete 7-Part Master Edition (Edition v2.1)

Copyright © 2026 by Jagdeep Yadav, CISA. All rights reserved.

No part of this publication—including its 31-table relational database schemas, universal 18-character identifier specifications, scoring rubrics, dual-matrix calculation engines, 5-role kickoff nomination, zero-stall deemed auto-fallback & blocker-shift accountability models, workflow state machines, and UI blueprints—may be reproduced, distributed, or transmitted in any form or by any means without the prior written permission of the author, except in the case of brief quotations embodied in critical reviews or internal engineering implementation by licensed teams.

Paperback ISBN-13 (7" × 10" Trim Edition): [ISBN-13 ASSIGNED VIA AMAZON KDP]

Edition: Complete Master Developer & Print Edition v2.1 (December 2026)

Trim & Production Specification: 7.0" × 10.0" (177.8 mm × 254.0 mm) Amazon KDP Paperback Interior with 0.75" mirrored spine gutter, 0.60" outside margin, alternating verso/recto running headers, and odd-page Part dividers.

Regulatory Alignment Disclaimer: This technical manual is architected to operationalize the principles of the Reserve Bank of India (Small Finance Banks – Internal Audit Function) Directions, 2026 (specifically Paragraphs 18(3), 22, 51J, and 51K), alongside international risk and audit standards including ISO 31000:2018, COSO ERM (2017), the IIA Global Internal Audit Standards, and the Basel Committee on Banking Supervision (BCBS OPE10). While every effort has been made to ensure exact regulatory fidelity, each bank must have its specific parameter weightages, cutoff thresholds, 30/60/90 SLAs, HR KRA consequence bands, and audit frequency cycles formally reviewed and approved by its Audit Committee of the Board (ACB) prior to production deployment.

Trademark Notice: All product names, database engines (PostgreSQL), and standards references (ISO, COSO, IIA, RBI) cited herein are the property of their respective owners and are used strictly for architectural and compliance reference.


Preface: How to Use This Complete Master Blueprint (Edition v2.1)
Most enterprise audit software fails banking teams for three predictable reasons: first, it hands auditors subjective 'High / Medium / Low' dropdowns that trigger endless opinion wars with business heads; second, it ignores real-world ownership friction—leaving auditors chasing the wrong SPOC or penalizing managers for delays caused by another department; and third, it allows uncooperative auditees to stall fieldwork simply by ignoring email approvals.
This Complete 7-Part Master Edition (42 Chapters, Edition v2.1) solves all three pathologies at the engineering level. Every chapter is authored from the vantage point of a practicing Vice President of IT/IS Audit and translated directly into developer-ready specifications—complete with 31 PostgreSQL DDL tables, database triggers, REST API contracts, and 175 formal QA/UAT acceptance test cases. Every screen, formula, and database constraint enforces three ironclad principles: Zero Subjectivity in Risk Scoring, Zero Unfair Blame in Accountability (Universal Blocker-Shift), and Zero Stalled Audits (Deemed Acceptance & Auto-Fallback).
Part
Chapters
Audit Lifecycle Stage & Core Engineering Deliverables (Edition v2.1)
Part I
Ch 1–6
Foundations, Taxonomy & Security: RBI 2026 Mandate, Bow-Tie Model, 18-Char ID Engine (26 prefixes incl. KNF/BLK/KRA), Zero-AD Email-OTP & Magic Link Auth, Chinese Wall RBAC, Partitioned WORM LOG.
Part II
Ch 7–12
Day-1 Setup & Governance Locks: Master Audit Universe (ENT), Activity Granularity, ACB Methodology Locks (MTH), 100% Weights, Strict 30/60/90 SLA & HR KRA Penalty Lookup Locks, No-Code Custom Fields (CFD).
Part III
Ch 13–18
Macro Audit Planning: 9 RBI Para 22 Scoring Rubrics, Day-1 Unaudited Defaults, Risk Exposure Matrix (A–I), Dynamic Trends (B/F→C), 12/24/36-Month Annual Plan (PLN).
Part IV
Ch 19–24
Reusable Universes & AI Ingestion: 5 Reusable CRCIC Master Libraries (CAU, RSK, CTR, IND, CHK), Standards Crosswalk (STD/CSM), 5-Step AI Regulatory Ingestion Engine (ING) with pgvector deduplication.
Part V
Ch 25–30
Micro Execution & AI Co-Pilot: Launching AUD, Dept Head Kickoff Nomination (KNF) + Hour-73 Deemed Auto-Fallback, 48-Hr Wrong-Tag Revert, 5-Role Ownership & Primary/Co-SPOC, P1–S4 Matrix, SPOC Safe-Harbor & 4 AI Co-Pilot Assistants.
Part VI
Ch 31–36
Findings, Closure & Consequence: Residual Risk Lock, Strict 30/60/90 SLA OBS/ACT, 5-Day Deemed OBS Acceptance & Fallback ACT-001, 100% Roll-Up Lock, Dual Workpapers, Universal Blocker-Shift (BLK), 5-Role HR KRA Scorecard, 100-Pt Rating & Unified AUD Reports.
Part VII
Ch 37–42
ACB Portal, Master 31-Table ERD & UAT: Drag-and-Drop 5-Tab ACB Governance Portal (D1–D5), Reconciled SQL Views, Master 31-Table ERD, 4-Hourly Zero-Stall Cron Runbook, 10-Stage Golden Thread (175 UATs) & Master Glossary.
 

Master Table of Contents
In Microsoft Word, right-click the automatic Table of Contents below and select 'Update Field' (or press Ctrl+A then F9) before exporting your final KDP Print PDF so all print page numbers populate accurately across the 7" × 10" layout.
Preface: How to Use This Complete Master Blueprint (Edition v2.1)​v
Master Table of Contents​vi
Chapter 1: Regulatory Mandate & Zero-Subjectivity Philosophy​14
1.1 The Evolution of Internal Audit in Small Finance Banks​14
1.2 Complete Regulatory Mapping: RBI SFB Directions, 2026​14
1.3 The Six Zero-Subjectivity & Fair Accountability Laws​16
1.4 The 7-Stage Audit Lifecycle & Dual-Matrix Separation​17
1.5 Functional Independence & The Chinese Wall Principle​18
Chapter 2: Core Audit Taxonomy & The Bow-Tie Risk Model​19
2.1 Global Risk Definitions Alignment​19
2.2 Bow-Tie Decomposition: Cause, Risk Event, Consequence & Risk​19
2.3 Control Taxonomy (CTR): Objective, Category & Mechanism​20
2.4 Database Grammar & Auto-Concatenated Risk Statement Rules​21
2.5 Complete Module Registry & 4-Section Report Preview​21
Chapter 3: System Architecture & Universal 18-Character ID Engine​23
3.1 High-Level Technical Architecture & Recommended Stack​23
3.2 Universal 18-Character 100-Year ID Standard (XXX-YYYY-000000001)​24
3.3 Complete Enterprise Module Prefix Registry (26 Modules)​24
3.4 Relational Tagging Rule (Zero ID Concatenation)​26
3.5 Smart Search UX & Copy-ID Ergonomics​26
3.6 PostgreSQL DDL: Universal ID Sequence Generator & Trigger​26
Chapter 4: Standalone Passwordless Auth, RBAC & Chinese Wall Security​28
4.1 The Zero-AD / Zero-SSO Architectural Mandate​28
4.2 Dual-Tier Passwordless Access Model (5-Role, Kickoff & Blocker Links)​28
4.3 Security Guardrails, Bot Defense & Session Hygiene​29
4.4 Role-Based Access Control (RBAC) Matrix & Chinese Wall​30
4.5 Audit Staff Tenure (>= 3 Years) & Specialist Governance​31
4.6 REST API Contracts & JSON Payloads (Auth & Scoped Magic Links)​31
4.7 PostgreSQL DDL: Identity, OTP, Magic Link & Session Tables​32
Chapter 5: Full-Activity Immutable Audit Trail (LOG) & WORM Archival​35
5.1 Complete 12-Event Activity Coverage Matrix​35
5.2 Tamper-Proof Database Controls & SHA-256 Hash Chaining​36
5.3 Year/Month Partitioning & 100-Year WORM Cold Archival​37
5.4 Audit Trail Viewer UI & Tamper-Evident Export Specification​37
5.5 PostgreSQL DDL: Partitioned LOG Table & Append-Only Security​37
Chapter 6: Volume 1 QA & UAT Acceptance Test Suite​39
6.1 Test Preconditions & Verification Methodology​39
6.2 Formal QA/UAT Acceptance Test Matrix (25 Test Cases)​39
6.3 Volume 1 Engineering Sign-Off Checklist​41
Chapter 7: Day-1 Blank-Slate Onboarding & Master Audit Universe (ENT)​41
7.1 The Day-1 Blank-Slate Greenfield Philosophy​41
7.2 Entity Taxonomy & Activity-Level Granularity (RBI Para 51K(4)(f))​42
7.3 Governance Flags & 36-Month Regulatory Ceiling Tracking​43
7.4 ENT Screen UI Blueprint & Field-Level Validation Matrix​43
7.5 Bulk Onboarding (CSV/XLSX) & Branch Merger / Soft-Retire Rules​44
Chapter 8: RBIA Methodology Configuration & Weightage Engine (MTH & PRM)​46
8.1 Regulatory Mandate: Eliminating Hardcoded Risk Weights (Para 51K(2))​46
8.2 Blank Editable Editor vs. SFB Industry Benchmark Template​46
8.3 Hard 100.00% Validation Engine & Split-Axis Support​47
8.4 Configurable 1/2/3 Scoring Rubrics & Custom SFB Parameters​48
Chapter 9: ACB Approval Locks, 30/60/90 SLAs & HR KRA Penalty Bands (MTH & LKP)​49
9.1 Maker–Checker–ACB Approval State Machine​49
9.2 Mandatory ACB Lock Evidence & Multi-Year Version Control​49
9.3 Pure-Numeric Lookup Thresholds (LKP) & Board 12/24/36 Policy​50
9.4 Zero Silent Overrides & HIA Exception Escalation Protocol​51
9.5 Strict 30/60/90 SLA Policy & HR/ACB KRA Consequence Penalty Bands (v2.0)​51
Chapter 10: No-Code Custom Fields Builder (Future-Proofing Engine)​53
10.1 Architectural Purpose: Expanding Requirements Without Rewriting Code​53
10.2 Supported Field Types, Validation Rules & Scoped Modules​53
10.3 JSONB Storage, Indexing & Dynamic Report/Dashboard Exposure​54
10.4 Lifecycle Governance & Soft-Retire Protection​54
Chapter 11: Volume 2 PostgreSQL Database Schema & REST API Contracts​55
11.1 PostgreSQL DDL: ENT, MTH, PRM, LKP, KRA Penalty Rules & CFD Tables​55
11.2 PostgreSQL Trigger: Hard Immutability Lock on ACB-Approved MTH & KRA​57
11.3 REST API Endpoint Registry & JSON Payloads​58
Chapter 12: Volume 2 QA & UAT Acceptance Test Suite​60
12.1 Staging Preconditions & Test Data Setup​60
12.2 Formal QA/UAT Acceptance Test Matrix (25 Test Cases)​60
12.3 Volume 2 Engineering Sign-Off Checklist​62
Chapter 13: Objective Inherent Risk Assessment Engine (RBI Para 22)​62
13.1 Eliminating Debate: Hard Quantitative Bands & Binary Checklists​62
13.2 Complete 1/2/3 Rubrics for All 5 Inherent Risk Parameters​63
13.3 Mandatory MIS Evidence Attachment & Auditee Raw-Fact Verification​63
13.4 Worked Numeric Walkthrough: IT Change Management (ENT-2026-000000012)​64
Chapter 14: Objective Control Risk Assessment & Day-1 Unaudited Defaults​65
14.1 Control Risk Directionality & Closed-Loop Integration​65
14.2 Complete 1/2/3 Rubrics for All 4 Control Risk Parameters​65
14.3 Day-1 Unaudited Default Rule (Score 3 Guardrail)​66
14.4 Worked Numeric Walkthrough & Day-1 Baseline Comparison​66
Chapter 15: Risk Exposure Matrix (Cells A–I) & Dynamic Risk Trends​68
15.1 3x3 Risk Exposure Matrix Intersection & 5-Tier Composite Rating​68
15.2 Dynamic Risk Trend Engine & Cell B/F Escalation (Para 51K(4)(iii)(e))​68
15.3 Activity-Level Matrices & Bottom-Up Micro Roll-Up Indicator​69
15.4 Event-Driven Mid-Year Re-Assessment Triggers​69
Chapter 16: Risk-Driven Annual Audit Plan (PLN) & 12/24/36 Auto-Scheduler​70
16.1 12 / 24 / 36 Months Scheduling Algorithm & 36-Month Hard Ceiling​70
16.2 Tier 1 / Tier 2 / Tier 3 Sequencing & Tie-Breaker Rules​70
16.3 Mandatory Coverage Gates (Outsourced BCs, Cell C 100%, Surprise Checks)​71
16.4 Audit Resource Capacity Budgeting & Specialist Allocation (Para 51K(8))​71
16.5 Annual Audit Plan State Machine & Mid-Year Deferral Governance​71
Chapter 17: Volume 3 PostgreSQL Database Schema & REST API Contracts​72
17.1 PostgreSQL DDL: ERA, EPS, PLN & PLI Tables​72
17.2 PostgreSQL Function: Pure-Numeric Axis, Matrix Cell & Trend Engine​74
17.3 REST API Endpoint Registry & Sample JSON Payloads​75
Chapter 18: Volume 3 QA & UAT Acceptance Test Suite​77
18.1 Staging Preconditions & Worked Benchmark Seed Data​77
18.2 Formal QA/UAT Acceptance Test Matrix (25 Test Cases)​77
18.3 Volume 3 Engineering Sign-Off Checklist​79
Chapter 19: The 5 Reusable Master Universes (CRCIC Architecture)​79
19.1 Upgrading IND & CHK into Reusable Master Libraries​79
19.2 Relational Chaining Across the 5-Node CRCIC Graph​80
19.3 Day-1 Inline Walkthrough Builder & Auto-Promotion Rules​81
19.4 Version Control & Point-in-Time Snapshot Isolation​81
19.5 Master CRCIC Field-Level Validation Matrix​81
Chapter 20: Multi-Standard Crosswalk (STD & CSM) — 'Test Once, Comply Many'​83
20.1 Eliminating Regulatory Audit Fatigue in Small Finance Banks​83
20.2 Standards Library Hierarchy (STD-YYYY-000000001)​83
20.3 Many-to-Many Control-to-Standard Bridge (CSM) & Coverage Types​84
20.4 One-Click Framework Audit Program Generation (e.g., ISO/IEC 27001:2022)​84
20.5 Cross-Framework Compliance Roll-Up & Unmapped Design Gap Tracking​84
Chapter 21: AI Regulatory-to-CRCIC Ingestion Engine (ING) — 5-Step Pipeline​85
21.1 Turning New RBI Circulars into Structured CRCIC Chains​85
21.2 Steps 1 & 2: Clause Parsing (STD) & AI CRCIC Chain Synthesis​86
21.3 Step 3: Semantic Deduplication Against Existing Master Controls​86
21.4 Zero-Data-Retention / Private LLM Banking Security Guardrails​86
21.5 Deterministic AI Prompt Contract & Strict JSON Output Schema​87
Chapter 22: Human-in-the-Loop Staging Workbench & Maker-Checker Commit​88
22.1 Ingestion Job & Staging Row State Machine​88
22.2 Reviewer Workbench Actions: Approve, Edit, Link Existing, or N/A​88
22.3 Atomic Commit Engine: Minting 18-Char IDs & Logging to LOG​89
22.4 Managing Regulatory Amendments & Superseding Circulars​89
Chapter 23: Volume 4 PostgreSQL Database Schema & REST API Contracts​90
23.1 PostgreSQL DDL: 5 Master CRCIC Tables & Mapping Bridges​90
23.2 PostgreSQL DDL: STD, CSM & AI Regulatory Ingestion Staging (ING)​92
23.3 PostgreSQL View: 'Test Once, Comply Many' Framework Program Query​93
23.4 REST API Endpoint Registry & Sample JSON Payloads​94
Chapter 24: Volume 4 QA & UAT Acceptance Test Suite​95
24.1 Staging Preconditions & Reference Circular Test Pack​95
24.2 Formal QA/UAT Acceptance Test Matrix (25 Test Cases)​95
24.3 Volume 4 Engineering Sign-Off Checklist​97
Chapter 25: Launching an Audit Engagement (AUD) & Relational Tagging​97
25.1 Launching AUD-YYYY-000000001 from the Annual Audit Plan (PLI)​98
25.2 Audit Team Allocation (ATA) & RBI Competence / Tenure Tracking​98
25.3 Relational Tagging (ATC / ATR / ATCR) & Immutable Snapshots​98
25.4 Day-1 Inline Walkthrough Builder inside the Active Audit Workspace​98
Chapter 26: 5-Role Ownership, Kickoff Nomination (KNF) & Deemed Auto-Fallback​99
26.1 Eliminating Ownership Ping-Pong via Department Head Authority​99
26.2 Complete 5-Role Responsibility Matrix (SPOC, Risk, Control, Obs, Action)​99
26.3 Primary Internal SPOC + Technical / External Co-SPOC Architecture​100
26.4 Dept Head Kickoff Workflow (KNF), 72-Hr Deemed Fallback & 48-Hr Revert (v2.1)​100
Chapter 27: Per-Audit Risk Prioritisation Matrix (P1–P5 / S1–S4) & M x F Math​101
27.1 Inherent-First Scoring Before Fieldwork Begins​101
27.2 Debate-Proof 5-Parameter Impact (Magnitude M) & MAX Rule​101
27.3 Debate-Proof Frequency (F) Table & Score = 3 Tail-Risk Tie-Breaker​102
27.4 9-Cell Fieldwork Queue, Sample Size % & Reviewer Sign-Off Rules​102
27.5 Worked Numeric Example: IT Change Management (RSK-001 & RSK-002)​103
Chapter 28: Fieldwork Execution (IND → CHK), SPOC Safe-Harbor & AI Co-Pilot​104
28.1 Priority-Sorted Indents (IND), SPOC Safe-Harbor & Data Quality Gaps​104
28.2 Dual-Mode Checklists (CHK): ToD (Risk Owner), ToE (Control Owner) & Substantive​104
28.3 Maker–Checker Workpaper Review & Sign-Off State Machine​104
28.4 Embedded AI Audit Co-Pilot (4 Assistants + Banking Guardrails)​105
Chapter 29: Volume 5 PostgreSQL Database Schema & REST API Contracts (v2.1)​106
29.1 PostgreSQL DDL: AUD, KNF (Deemed Fallback), Co-SPOCs & 5-Role Bridges​106
29.2 PostgreSQL DDL: Audit Indents (Safe-Harbor & Rejections), CHK & Evidence​108
29.3 REST API Endpoint Registry & KNF / AI Co-Pilot JSON Payloads​110
Chapter 30: Volume 5 QA & UAT Acceptance Test Suite (v2.1)​111
30.1 Staging Preconditions & IT Change Management Fieldwork Seed​111
30.2 Formal QA/UAT Acceptance Test Matrix (25 Test Cases)​111
30.3 Volume 5 Engineering Sign-Off Checklist​113
Chapter 31: Post-Fieldwork Residual Risk Engine & Anti-Override Lock​113
31.1 Side-by-Side Inherent vs. Residual Risk Architecture​113
31.2 Automated Control Effectiveness Roll-Up & Residual Math​113
31.3 The Anti-Override Lock (Blocking Artificial Risk Reduction)​114
31.4 Worked Before-vs-After Benchmark (RSK-001 Failed vs. RSK-002 Passed)​114
Chapter 32: Parent Observations (OBS), 30/60/90 SLA, 5-Day Deemed Acceptance & Dual WPs​115
32.1 1:1 Equivalence: Observation Severity = Residual Risk Rating (Strict H/M/L)​115
32.2 Strict 30 / 60 / 90 SLA Lock & 5-Business-Day Deemed Acceptance (v2.1)​115
32.3 Mandatory Raising Workpaper & Closure Verification Workpaper​115
32.4 Live Aging, Overdue Buckets, Repeat Findings & Para 51K(6) Escalations​116
Chapter 33: Child Action Plans (ACT), Fallback ACT-001, 100% Roll-Up & RCA​117
33.1 Parent OBS → Child ACT Workflow & 5-Day Default Dept Head Fallback (v2.1)​117
33.2 100% Roll-Up Closure Lock, MAX Target Date & Cosmetic Closure Gaps​117
33.3 Worked 4-Action-Owner Example (OBS-001 → ACT-001 to ACT-004)​117
33.4 Root Cause Analysis (RCA-YYYY-000000001) & Cause Universe Promotion​118
Chapter 34: Universal Blocker-Shift (BLK), 5-Role HR Scorecard (KRA), 100-Pt Rating & Reports​119
34.1 Universal Blocker-Shift Engine (BLK) — Zero Unfair Dependency Penalties​119
34.2 Dual TAT + 4-Category Gap Tracking & 5-Role HR Consequence Scorecard (KRA)​119
34.3 Pure-Numeric 100-Point Audit Rating, Caps & Closed-Loop Param (1) Sync​120
34.4 4-Section Report Layout & Interactive View → PPTX / DOCX / PDF Export​120
Chapter 35: Volume 6 PostgreSQL Database Schema & REST API Contracts (v2.1)​121
35.1 PostgreSQL DDL: OBS (Deemed Accepted), ACT (Fallback), BLK, KRA & Exports​121
35.2 PostgreSQL Triggers: 30/60/90 SLA, 100% ACT Roll-Up & Dual Workpaper Lock​123
35.3 PostgreSQL Function & View: 100-Pt Rating & HR Consequence Scorecard​124
35.4 REST API Endpoint Registry & BLK / KRA JSON Payloads​125
Chapter 36: Volume 6 QA & UAT Acceptance Test Suite (v2.1)​127
36.1 Staging Preconditions & IT Change Management Closure Seed​127
36.2 Formal QA/UAT Acceptance Test Matrix (25 Test Cases)​127
36.3 Volume 6 Engineering Sign-Off Checklist​129
Chapter 37: Persistent App Shell, 12-Col Grid & Drag-and-Drop Dashboard Studio (DSH)​129
37.1 Persistent Dark-Navy App Shell (#0F294A) & Single-View Tab Switching​129
37.2 Metadata-Driven Zero-Hardcoding Engine (TAB, WGT, BKT, LYT)​129
37.3 Drag-and-Drop Editor: Official ACB Locked Template vs. Personal Views​130
37.4 Read-Only Data Integrity & Strict KPI-to-Table Reconciliation Rule​130
37.5 One-Click 'Export 5-Slide ACB Pack' (PDF & PPTX) Engine​130
Chapter 38: Complete Specification of the 5-Tab ACB Governance Portal (D1–D5)​131
38.1 Tab 1 (D1): Observations & Aging (30/60/90 SLAs, Deemed Accepted & BLK)​131
38.2 Tab 2 (D2): Audit Plan & 36-Month Regulatory Coverage​131
38.3 Tab 3 (D3): Bank-Wide Risk Posture (A–I Matrix & Closed Audit Ratings)​131
38.4 Tab 4 (D4): Systemic Root Cause (RCA/CAU), Repeats & SLA Exceptions​131
38.5 Tab 5 (D5): RBI Compliance, Non-Cooperation Flags, Resources & KRA Lock​132
Chapter 39: PostgreSQL Dashboard DDL, Reconciled SQL Views & REST APIs (v2.1)​133
39.1 PostgreSQL DDL: dashboard_tabs, widgets, custom_buckets & layouts​133
39.2 Reconciled SQL Views Powering Tabs 1–5 (Includes OPEN_DEEMED_ACCEPTED)​134
39.3 REST API Endpoint Registry & Sample JSON Payloads​134
Chapter 40: Master 31-Table Relational Database Index & Zero-Stall Runbook (v2.1)​136
40.1 Complete Enterprise 31-Table Schema Index Across All 7 Volumes​136
40.2 End-to-End Foreign-Key Lineage & v2.1 Accountability Spine​138
40.3 Production Runbook: Zero-Stall 4-Hourly Fallback Cron & 100-Yr WORM​138
Chapter 41: End-to-End Master UAT Benchmark (AUD-2026-000000001) & Go-Live Gate​139
41.1 10-Stage Golden Thread: IT Change Management End-to-End Walkthrough (v2.1)​139
41.2 Formal Volume 7 & Regression UAT Matrix (25 Test Cases)​140
41.3 Master Go-Live Sign-Off Gate (All 7 Volumes — 175 Total Test Cases)​141
Chapter 42: Book Back Matter — Master RBIA Glossary (v2.1) & About the Author​143
42.1 Master Glossary of SFB RBIA, Bow-Tie, 5-Role & Deemed Fallback Terms​143
42.2 About the Author — Jagdeep Yadav, CISA​144
Quick-Reference Master Index (All 7 Parts & 42 Chapters)
Part / Ch
Master Title (Click to Jump)
PART I
Foundations, Audit Taxonomy, Universal 18-Char IDs & Passwordless Security
Chapter 1
Regulatory Mandate & Zero-Subjectivity Philosophy
Chapter 2
Core Audit Taxonomy & The Bow-Tie Risk Model
Chapter 3
System Architecture & Universal 18-Character ID Engine
Chapter 4
Standalone Passwordless Auth, RBAC & Chinese Wall Security
Chapter 5
Full-Activity Immutable Audit Trail (LOG) & WORM Archival
Chapter 6
Volume 1 QA & UAT Acceptance Test Suite
PART II
Day-1 Setup: Master Audit Universe (ENT), ACB Locks (MTH), 30/60/90 SLAs & HR KRA Bands
Chapter 7
Day-1 Blank-Slate Onboarding & Master Audit Universe (ENT)
Chapter 8
RBIA Methodology Configuration & Weightage Engine (MTH & PRM)
Chapter 9
ACB Approval Locks, 30/60/90 SLAs & HR KRA Penalty Bands (MTH & LKP)
Chapter 10
No-Code Custom Fields Builder (Future-Proofing Engine)
Chapter 11
Volume 2 PostgreSQL Database Schema & REST API Contracts
Chapter 12
Volume 2 QA & UAT Acceptance Test Suite
PART III
Macro Audit Planning: RBI Paragraph 22 Scoring, Risk Exposure Matrix (A–I) & Annual Plan
Chapter 13
Objective Inherent Risk Assessment Engine (RBI Para 22)
Chapter 14
Objective Control Risk Assessment & Day-1 Unaudited Defaults
Chapter 15
Risk Exposure Matrix (Cells A–I) & Dynamic Risk Trends
Chapter 16
Risk-Driven Annual Audit Plan (PLN) & 12/24/36 Auto-Scheduler
Chapter 17
Volume 3 PostgreSQL Database Schema & REST API Contracts
Chapter 18
Volume 3 QA & UAT Acceptance Test Suite
PART IV
Reusable CRCIC Master Universes, Standards Crosswalk (STD/CSM) & AI Regulatory Ingestion
Chapter 19
The 5 Reusable Master Universes (CRCIC Architecture)
Chapter 20
Multi-Standard Crosswalk (STD & CSM) — 'Test Once, Comply Many'
Chapter 21
AI Regulatory-to-CRCIC Ingestion Engine (ING) — 5-Step Pipeline
Chapter 22
Human-in-the-Loop Staging Workbench & Maker-Checker Commit
Chapter 23
Volume 4 PostgreSQL Database Schema & REST API Contracts
Chapter 24
Volume 4 QA & UAT Acceptance Test Suite
PART V
Micro Execution (AUD), Dept Head Kickoff (KNF), 5-Role Ownership, Deemed Fallback & AI Co-Pilot
Chapter 25
Launching an Audit Engagement (AUD) & Relational Tagging
Chapter 26
5-Role Ownership, Kickoff Nomination (KNF) & Deemed Auto-Fallback
Chapter 27
Per-Audit Risk Prioritisation Matrix (P1–P5 / S1–S4) & M x F Math
Chapter 28
Fieldwork Execution (IND → CHK), SPOC Safe-Harbor & AI Co-Pilot
Chapter 29
Volume 5 PostgreSQL Database Schema & REST API Contracts (v2.1)
Chapter 30
Volume 5 QA & UAT Acceptance Test Suite (v2.1)
PART VI
Residual Lock, 30/60/90 OBS/ACT, 5-Day Deemed Acceptance, Blocker-Shift (BLK), HR KRA & Reports
Chapter 31
Post-Fieldwork Residual Risk Engine & Anti-Override Lock
Chapter 32
Parent Observations (OBS), 30/60/90 SLA, 5-Day Deemed Acceptance & Dual WPs
Chapter 33
Child Action Plans (ACT), Fallback ACT-001, 100% Roll-Up & RCA
Chapter 34
Universal Blocker-Shift (BLK), 5-Role HR Scorecard (KRA), 100-Pt Rating & Reports
Chapter 35
Volume 6 PostgreSQL Database Schema & REST API Contracts (v2.1)
Chapter 36
Volume 6 QA & UAT Acceptance Test Suite (v2.1)
PART VII
Drag-and-Drop 5-Tab ACB Governance Portal (D1–D5), Master 31-Table ERD, Runbook & Back Matter
Chapter 37
Persistent App Shell, 12-Col Grid & Drag-and-Drop Dashboard Studio (DSH)
Chapter 38
Complete Specification of the 5-Tab ACB Governance Portal (D1–D5)
Chapter 39
PostgreSQL Dashboard DDL, Reconciled SQL Views & REST APIs (v2.1)
Chapter 40
Master 31-Table Relational Database Index & Zero-Stall Runbook (v2.1)
Chapter 41
End-to-End Master UAT Benchmark (AUD-2026-000000001) & Go-Live Gate
Chapter 42
Book Back Matter — Master RBIA Glossary (v2.1) & About the Author

Jagdeep Yadav, CISA  |  Edition v2.1  |  xiii
 
 
 
 
 
PART I

Foundations, Audit Taxonomy, Universal 18-Char IDs & Passwordless Security

Chapters 1 – 6  •  RBI SFB Directions 2026, Bow-Tie Model, 26 ID Prefixes, Email-OTP & Magic Links, Chinese Wall RBAC & WORM Audit Trail


Jagdeep Yadav, CISA  |  Edition v2.1  |  144
 
 
 
 
 
PART II

Day-1 Setup: Master Audit Universe (ENT), ACB Locks (MTH), 30/60/90 SLAs & HR KRA Bands

Chapters 7 – 12  •  Activity Granularity, 100% Weightage Engine, ACB Immutability Locks, 30/60/90 SLAs, HR KRA Penalty Bands & Custom Fields


Jagdeep Yadav, CISA  |  Edition v2.1  |  144
 
 
 
 
 
PART III

Macro Audit Planning: RBI Paragraph 22 Scoring, Risk Exposure Matrix (A–I) & Annual Plan

Chapters 13 – 18  •  Quantitative Bands & Binary Checklists, Day-1 Unaudited Defaults, Dynamic Trends (B/F→C) & 12/24/36 Auto-Scheduler


Jagdeep Yadav, CISA  |  Edition v2.1  |  144
 
 
 
 
 
PART IV

Reusable CRCIC Master Universes, Standards Crosswalk (STD/CSM) & AI Regulatory Ingestion

Chapters 19 – 24  •  5 Reusable Master Libraries, 'Test Once, Comply Many' Crosswalk, 5-Step AI Ingestion Pipeline & pgvector Deduplication


Jagdeep Yadav, CISA  |  Edition v2.1  |  144
 
 
 
 
 
PART V

Micro Execution (AUD), Dept Head Kickoff (KNF), 5-Role Ownership, Deemed Fallback & AI Co-Pilot

Chapters 25 – 30  •  5-Role & Primary/Co-SPOC, Hour-73 Deemed Auto-Fallback, 48-Hr Wrong-Tag Revert, P1–S4 Matrix, SPOC Safe-Harbor & 4 AI Assistants


Jagdeep Yadav, CISA  |  Edition v2.1  |  144
 
 
 
 
 
PART VI

Residual Lock, 30/60/90 OBS/ACT, 5-Day Deemed Acceptance, Blocker-Shift (BLK), HR KRA & Reports

Chapters 31 – 36  •  Residual Anti-Override Lock, 5-Day Deemed OBS & Fallback ACT-001, 100% Roll-Up, Dual WPs, Blocker-Shift, 5-Role HR KRA & Reports


Jagdeep Yadav, CISA  |  Edition v2.1  |  144
 
 
 
 
 
PART VII

Drag-and-Drop 5-Tab ACB Governance Portal (D1–D5), Master 31-Table ERD, Runbook & Back Matter

Chapters 37 – 42  •  Persistent #0F294A Shell, Metadata Dashboard Studio, Reconciled Views, 31-Table ERD, Zero-Stall Cron, 175-Case UAT & Glossary

Chapter 1: Regulatory Mandate & Zero-Subjectivity Philosophy
CHAPTER 1 OBJECTIVES
Regulatory Grounding: Translate every binding paragraph of the RBI (Small Finance Banks – Internal Audit Function) Directions, 2026 into hard-coded software constraints.
Eliminating Opinion & Blame Wars: Establish the Six Zero-Subjectivity & Fair Accountability Laws—combining pure backend math with Department Head Kickoff Nominations and Universal Blocker-Shift fairness.
Architectural Clarity: Separate Macro Entity Risk Assessment (Cells A–I) from Micro Per-Audit Risk Prioritisation (Cells P1–P5 / S1–S4) and enforce the Functional Chinese Wall.
 
1.1 The Evolution of Internal Audit in Small Finance Banks
Small Finance Banks (SFBs) operate at a uniquely demanding intersection of Indian banking: high-volume granular micro-credit and MSME portfolios, distributed Business Correspondent (BC) networks, rapid digital payment scaling (UPI/IMPS/AEPS), and strict Reserve Bank of India (RBI) prudential supervision. Historically, internal audit teams relied on static, compliance-only checklists executed on fixed calendar rotations—treating a low-volume rural branch identically to a high-velocity Core Banking System (CBS) change pipeline.
Under the RBI (Small Finance Banks – Internal Audit Function) Directions, 2026, compliance-only auditing is explicitly insufficient. Internal audit must operate as an independent, risk-driven assurance engine aligned with the bank's enterprise risk management framework, strategic objectives, and Board-approved risk appetite. To achieve this at scale across dozens of branches, head office departments, IT systems, and outsourced BC networks, the audit software itself must enforce regulatory discipline by design—making non-compliance and ownership evasion structurally impossible.
1.2 Complete Regulatory Mapping: RBI SFB Directions, 2026
Every major module in this 7-volume platform traces directly to a specific paragraph of the RBI (Small Finance Banks – Internal Audit Function) Directions, 2026. Developers must treat the 'Mandatory Software Enforcement' column below as non-negotiable acceptance criteria.
RBI SFB 2026 Clause
Regulatory Requirement Summary
Mandatory Software Enforcement (Coder Rule)
Primary Modules
Para 51J(1)
Independent evaluation of internal control, risk management, and governance across the entire bank, explicitly including outsourced activities and Business Correspondents (BCs).
Enforce Functional Chinese Wall RBAC (is_audit_function = TRUE) blocking dual roles in Risk/Compliance/Ops. Mandate is_outsourced boolean flag in ENT to guarantee BC/vendor coverage in Annual Audit Plan (PLN).
USR, ENT, PLN
Para 51J(2)
Internal audit staff tenure must not be less than 3 years to ensure domain competence, continuity, and independence.
Store tenure_start_date on audit_team_allocations and users_and_roles. Compute active tenure in real time; trigger automated HIA alerts if rotation is attempted before 36 months. Surface 100% Tenure Compliance KPI on ACB Portal Tab 5.
USR, ATA, DSH
Para 51J(3)
Maximum audit interval ceiling of 36 months (3 years) across all significant auditable activities, including Low-Risk areas.
Auto-calculate next_audit_due_date = last_audit_date + policy_months (max 36). Trigger Amber watchlist alert at 30 months and Red regulatory breach alert at 36 months on ACB Portal Tab 2.
ENT, PLN, DSH
Para 51K(1)–(2)
Clear Board/ACB-approved RBIA Policy defining Risk Management vs. Internal Audit roles, transparent scoring methodology, and audit plan drivers.
Build versioned Methodology Lock module (MTH). Parameter weights must sum to 100.00%, lock strict 30/60/90 SLAs & HR KRA penalty bands, attach signed ACB Minutes PDF & Resolution Ref, and lock Read-Only.
MTH, PRM, LKP
Para 51K(3)(i)–(ii)
Comprehensive, proportionate RBIA scope covering Risk Management, Internal Controls, IT/Cyber, KYC/AML, Fraud-Prone areas, PSL, New Products, and remedial follow-up.
Enforce dual-mode checklists (ToD, ToE, Substantive), thematic tagging (observation_theme), 5-role ownership, and closed-loop Observation → Action Plan → Verification Workpaper tracking.
ENT, CHK, OBS, ACT
Para 51K(4)(i)–(iii)
Independent risk assessment combining Inherent Business Risk and Control Risk into the Risk Exposure Matrix (Cells A–I) with transparent audit trails.
Implement pure-numeric backend scoring for Inherent Risk (1.00–3.00) and Control Risk (1.00–3.00) mapped via ACB-locked lookup tables to Cells A–I. Log every score and evidence link in LOG.
ERA, EPS, LOG
Para 51K(4)(iii)(e)
Dynamic Risk Trends (Increasing, Stable, Decreasing) tracked alongside static ratings; Cell B or F with Increasing trend must be escalated to Cell C urgency.
Auto-compare current cycle numeric score vs. prior cycle to compute trend. Hard-code rule: IF cell IN ('B','F') AND trend = 'Increasing' THEN escalate_to_cell_c = TRUE (Tier 1 + prompt 100% testing).
ERA, PLN, DSH
Para 51K(4)(iii)(f)
Activity-level granularity: separate Risk Exposure Matrix per business activity rather than one blended branch/unit score.
Allow 1-to-Many decomposition of multi-activity units (e.g., Branch → Micro-credit, MSME, Deposits, BC Ops) inside ENT so each activity gets its own ERA and matrix cell.
ENT, ERA
Para 18(3)
Mandatory 100% transaction testing in Extremely High Risk areas (Cell C); selective testing and surprise checks in Low Risk areas (Cell G).
Auto-set testing_mandate = 'Mandatory_100_Pct' on Cell C engagements and enable surprise_check_flag for Cell G rotational audits. Track 100% Compliance KPI on ACB Portal Tab 2.
PLN, AUD, CHK
Para 51K(5)(i)–(ii)
Risk-driven Annual Audit Plan scaling frequency/resources by Risk Level & Trend; Risk Audit Prioritisation Matrix (Magnitude x Frequency) ensuring Low M x Low F is never excluded.
Implement per-audit P1–P5 (Pink) and S1–S4 (White) matrix. Auto-sort IND/CHK queues from P1 down to S4, pre-load sample sizes, and block exclusion of S4 risks.
PLN, ATR, IND, CHK
Para 51K(6)
Open communication and immediate escalation of serious deficiencies to Senior Management and the Board / ACB.
Auto-set immediate_acb_escalation = TRUE on High (H) findings breaching regulatory/CBS thresholds or audits scoring < 60/100; surface immediately on ACB Portal Tab 5.
OBS, AUD, DSH
Para 51K(7)–(8)
Periodic QAIP evaluation (Plan vs. Actual) and resource competence tracking (in-house, external IT/cyber specialists, retired bank staff).
Track budgeted vs. actual hours, Q1–Q4 Plan vs. Actual execution, and staff category caps (In-House, External Specialist, Retired Staff) in ATA and ACB Portal Tabs 2 & 5.
PLN, ATA, DSH
Para 22 (1)–(9)
Nine mandatory Risk Assessment parameters driving entity risk scoring.
Pre-load all 9 mandatory parameters in PRM with configurable axis mapping (Inherent / Control / Split), objective 1/2/3 rubrics, and ACB-locked weights summing to 100%.
PRM, ERA, EPS
 
1.3 The Six Zero-Subjectivity & Fair Accountability Laws
In traditional banking audits, two auditors reviewing the same process assign different ratings, and department heads stall fieldwork by disputing ownership or blaming other teams. This software eliminates both pathologies through six ironclad architectural laws:
• Law 1 — Pure Numeric Math in the Backend: No calculation engine ever operates on text strings like 'High' or 'Medium'. Every parameter, axis score, impact dimension, audit report score, and HR KRA consequence score is stored and calculated as exact decimal or integer numbers.
• Law 2 — ACB-Locked Lookup Tables Only: Conversion from numbers to display ratings (L, M, H, Cells A–I, Cells P1–S4) and HR bonus/appraisal consequence bands happens exclusively through database lookup tables locked by an Audit Committee of the Board (ACB) resolution. Zero hardcoded threshold numbers are permitted in code.
• Law 3 — Hard Data Bands & Binary Fact Checklists: Auditors never pick '1, 2, or 3' by intuition. Quantitative parameters require raw verifiable MIS numbers which the system auto-scores. Qualitative parameters use 3-question binary Yes/No fact checklists.
• Law 4 — Strictly 3-Level Ratings (H / M / L) with Strict 30 / 60 / 90 SLAs: Across both Observations (OBS) and Audit Report Ratings (AUD), the platform enforces strictly three severity levels—High (H: 30-Day SLA), Medium (M: 60-Day SLA), and Low (L: 90-Day SLA)—with zero ambiguous 'Critical' tier.
• Law 5 — Zero Silent Overrides: Auditors cannot manually downgrade a computed rating or reduce Residual Risk when a linked control failed. Any exceptional HIA override requires mandatory justification text, writes to LOG, and surfaces automatically in the next quarterly ACB pack.
• Law 6 — Department Head Authority & Zero Unfair Blame (Universal Blocker-Shift): Ownership is established at Audit Kickoff by the Department Head (via KNF Magic Link)—not guessed by Audit. Furthermore, every one of the 5 roles is penalized strictly for delays (TAT) and gaps (ToD vs. ToE vs. Data/Closure Rejections) inside their direct control; logging a verified Blocker Escalation (BLK) on time shifts the penalty onto the actual stalling party.
1.4 The 7-Stage Audit Lifecycle & Dual-Matrix Separation
A frequent point of confusion in banking GRC implementations is conflating the two RBI 3x3 risk matrices. In this platform, the two matrices operate at completely distinct tiers of the audit lifecycle and use distinct field names so neither developers nor auditors can ever confuse them.
Architectural Dimension
Matrix 1: Risk Exposure Matrix (Cells A–I)
Matrix 2: Risk Audit Prioritisation Matrix (P1–P5 / S1–S4)
RBI Regulatory Anchor
Para 51K(4)(iii) & Annex II (Risk Matrix)
Para 51K(5)(ii) (Risk Prioritisation Matrix)
Lifecycle Tier & Scope
Macro Level — Auditable Entity / Business Activity (ENT → PLN)
Micro Level — Individual Risk inside an Active Audit (AUD → RSK)
Vertical Axis (Y)
Inherent Business Risk (Low, Medium, High) — Weighted sum of 5 Para 22 parameters (1.00–3.00)
Magnitude of Risk (M: 1–3) — MAX across 5 objective SFB impact parameters
Horizontal Axis (X)
Control Risk (Low, Medium, High) — Weighted sum of 4 Para 22 parameters (1.00–3.00)
Frequency of Risk (F: 1–3) — Historical incident count or process cadence
Mathematical Formula
Axis Weighted Sum: SUM(Raw_Score x Weight%) → Lookup L/M/H → Intersect Y x X
Multiplication: Risk Score = M x F (Range: 1 to 9) → 3x3 Cell Lookup (with Score=3 Tail-Risk Tie-Breaker)
Official Output Field Name
Composite Risk Rating: L, M, H, VH, EH (Cells A through I)
Prioritisation Cell Label & Zone: 5 Pink Priority Cells (P1–P5) vs. 4 White Standard Cells (S1–S4)
Operational Decision Driven
Sets Board Audit Frequency (12 / 24 / 36 Months) in Annual Audit Plan and triggers Cell C 100% transaction testing.
Orders fieldwork queue (IND & CHK), sets recommended sample size %, assigns Manager sign-off, and computes Residual Risk.
 
1.5 Functional Independence & The Chinese Wall Principle
RBI Paragraph 51J(1) mandates strict independence of the Internal Audit Function. The software enforces a technical 'Chinese Wall' at the database and API authorization layers:
• Role Segregation Flag (is_audit_function): Every user record carries a boolean flag identifying whether they belong to the Internal Audit Function. Users with is_audit_function = TRUE are blocked from holding operational approval permissions, modifying auditee business records, or serving as Risk/Control/Observation/Action Owners for non-audit departments.
• Read-Only Board Oversight: Audit Committee of the Board (ACB) members hold the ACB_Board_ReadOnly role. They can drill down into every Audit (AUD), Observation (OBS), Workpaper, Root Cause (RCA), and HR Consequence Summary, and export the 5-Slide ACB Pack, but every write endpoint (POST/PUT/PATCH/DELETE) returns HTTP 403 Forbidden.
• Zero Silent Data Tampering: System Administrators (Sys_Admin) manage domain whitelists, custom fields, and technical health, but are blocked from editing finalized Audit Reports, altering ACB-locked Methodologies (MTH), or modifying/deleting any row in the immutable_audit_trail (LOG).

Chapter 2: Core Audit Taxonomy & The Bow-Tie Risk Model
CHAPTER 2 OBJECTIVES
Global Standards Alignment: Anchor the software's data dictionary to ISO 31000:2018, COSO ERM (2017), IIA Standards, BCBS OPE10, and RBI RBIA.
Strict Bow-Tie Separation: Prevent auditors from mixing up Causes (CAU), Risk Events, Consequences, and complete Risk Statements (RSK).
Structured Control & Report Lineage: Define the 3-dimensional Control taxonomy (Objective, Category, Mechanism) and show how fieldwork flows automatically into the 4-section Audit Report.
 
2.1 Global Risk Definitions Alignment
To ensure the platform speaks the exact language recognized by RBI inspectors, external statutory auditors, and global audit certification bodies, the core data model is anchored to five authoritative global definitions of Risk:
Global Standard
Verbatim Official Definition of Risk
How This Platform Operationalizes It
ISO 31000:2018
(Clause 3.1)
"Effect of uncertainty on objectives." (Note 1: An effect is a deviation from the expected. It can be positive, negative or both.)
Models Risk as the link between an uncertain Event and its Consequence on bank objectives.
The Institute of Internal Auditors (IIA)
(Standards Glossary)
"The possibility of an event occurring that will have an impact on the achievement of objectives. Risk is measured in terms of impact and likelihood."
Directly powers the micro-level RSK formula: Impact (Magnitude M) x Likelihood (Frequency F).
COSO ERM (2017)
"The possibility that an event will occur and adversely affect the achievement of strategy and business objectives."
Enforces dual-field RSK input: mandatory risk_event + mandatory potential_consequence.
Basel Committee (BCBS)
(Operational Risk OPE10)
"The risk of loss resulting from inadequate or failed internal processes, people and systems or from external events. Includes legal risk, excludes strategic and reputational risk."
Directly defines the 5 standardized Cause Universe (CAU) categories: People, Process, System_IT, External, Governance.
RBI RBIA Directions (2026)
(Para 51K(4)(iii)(a))
"Inherent business risks represent the intrinsic level of risk associated with a specific activity or area of a bank, independent of the quality of internal controls."
Enforces scoring Inherent Risk strictly BEFORE considering or testing controls (CTR).
 
2.2 Bow-Tie Decomposition: Cause, Risk Event, Consequence & Risk
A classic failure in manual audit workpapers is writing an incomplete phrase like 'Risk of CBS downtime' (which states only the Consequence) or 'Unauthorized CBS Emergency Deployment' (which states only the Risk Event). Under the Bow-Tie Risk Structure enforced by this software, every element has a single, unambiguous grammatical role:
Bow-Tie Element
Plain-English Question
Universal Analogy (Wet Floor)
SFB Example (IT Change Management)
Software Module & Field
1. Cause
Why could something go wrong? (The root vulnerability)
Wet floor in the branch lobby with no warning sign.
Shared production admin credentials and absence of an automated CI/CD ticket gate.
CAU Master Universe (cause_universe)
2. Risk Event
What specific incident happens when the Cause triggers?
A bank customer slips and falls on the floor.
Unauthorized CBS Emergency Deployment (unapproved code pushed directly to production).
RSK Field 1: risk_event (Short Title for matrices)
3. Consequence / Impact
So what? What is the resulting harm to the bank?
Broken leg, medical claim, and customer lawsuit.
Core Banking outage (>30 mins), corrupted customer balances, or RBI IT Governance penalty.
RSK Field 2: potential_consequence (Scored 1–3 on 5 params)
4. Risk Statement
What is the complete threat combining Event + Consequence + Likelihood?
Likelihood and severity of a customer suffering a broken leg and suing due to slipping on a wet floor.
"Risk of CBS downtime, ledger corruption, or RBI penalty due to Unauthorized CBS Emergency Deployment."
RSK Field 3: risk_statement (Auto-concatenated; scored M x F)
 
2.3 Control Taxonomy (CTR): Objective, Category & Mechanism
Inside the Master Control Library (CTR-YYYY-000000001), every control is classified along three orthogonal dimensions so auditors can evaluate whether controls address the upstream Cause (reducing Frequency) or the downstream Consequence (reducing Magnitude):
Control Dimension
Question Answered
Allowed System Enum Values
Impact on Residual Risk Math
Control Objective (WHY)
What is the control designed to achieve in the Bow-Tie chain?
Preventive | Detective | Corrective
Effective Preventive controls reduce Residual Frequency (F). Effective Detective controls reduce Residual Magnitude (M).
Control Category (WHAT)
What domain or nature does the control operate within?
Automated | Semi_Automated | Manual
Automated controls (e.g., CI/CD API gate) require smaller ToE sample sizes (1 test of logic + ITGCs) than Manual controls.
Control Mechanism (HOW)
How frequently and through what trigger does the control execute?
Real_Time | Daily | Weekly | Monthly | Quarterly | Event_Driven
Drives statistical sampling tables inside CHK (e.g., Daily = 25 samples; Monthly = 3–5 samples; Event-Driven = % of population).
 
2.4 Database Grammar & Auto-Concatenated Risk Statement Rules
To enforce Bow-Tie discipline on screen without slowing auditors down, the frontend and backend must reject free-text single-box risk descriptions. When creating or editing a record in risk_universe (RSK), the UI presents two mandatory structured inputs and generates the third field automatically:
DEVELOPER VALIDATION RULE: STRUCTURED RISK STATEMENT ASSEMBLY
Input Field A (risk_event — VARCHAR 200, NOT NULL, Min 10 chars): Captures the exact triggering incident (e.g., 'Unauthorized CBS Emergency Deployment'). Used as the compact label inside 3x3 matrices and dashboard charts.
Input Field B (potential_consequence — TEXT, NOT NULL, Min 15 chars): Captures the business, financial, or regulatory harm (e.g., 'Core Banking system downtime, customer ledger corruption, or breach of RBI IT Governance Directions').
Auto-Generated Field C (risk_statement — GENERATED / COMPUTED): Automatically formatted as: 'Risk of ' || potential_consequence || ' due to ' || risk_event || '.' Editable only if the auditor explicitly toggles 'Custom Grammar Override' (logged in LOG).
 
2.5 Complete Module Registry & 4-Section Report Preview
When fieldwork completes and a Checklist step (CHK) fails, the relational Bow-Tie chain auto-populates the bank's 4-section Audit Report layout with zero duplicate typing:
Audit Report Section
Content Rendered in Report
Automated Database Source
IT Change Management Preview (AUD-2026-000000001)
1. Observation
(Criteria + Condition)
Policy/RBI mandate vs. exact sample tested, exceptions found, and reference IDs.
OBS + failed CHK + IND + CTR
Out of 18 emergency CBS deployments tested, 3 releases (CR-884, CR-912, CR-940) bypassed CAB approval and UAT sign-off, violating CTR-2026-000000001.
2. Risk
(Full Residual Statement)
Complete Residual Risk Statement (Event + Impact) with Inherent vs. Residual comparison.
RSK (risk_statement) + ATR (Inherent vs. Residual)
Risk of CBS downtime, ledger corruption, or RBI IT Governance breach due to unauthorized emergency deployment (Inherent: 9/9 → Residual: 9/9, Cell P1).
3. Impact
(Quantified Breakdown)
Itemized severity across Financial, Regulatory, Operational/IT, Reputational & Customer dimensions.
RSK 5 Impact Params + CHK exception metrics
Regulatory: Direct breach of RBI IT Governance Directions; Operational: >30 min CBS outage exposure; Financial: Systems processing > Rs. 1 Cr/day.
4. RCA
(Confirmed Cause)
Confirmed 5-Whys root cause cross-validated against planned Cause Universe (CAU).
RCA + cross-link to CAU
Shared production deployment credentials and absence of an automated CI/CD API gate blocking unapproved ITSM tickets (Matches CAU-2026-000000001).
 

Chapter 3: System Architecture & Universal 18-Character ID Engine
CHAPTER 3 OBJECTIVES
Multi-Decade Scalability: Architect the database and identifier engine to support 10 to 100+ years of banking records without sequence exhaustion or schema rewrites.
Universal CHAR(18) Standard: Enforce one single display ID format (XXX-YYYY-000000001) across all 26 enterprise modules (including v2.0 KNF, BLK, and KRA modules).
Zero ID Concatenation: Bind all engagement artifacts relationally via foreign keys tagged to AUD-YYYY-000000001 with point-in-time wording snapshots.
 
3.1 High-Level Technical Architecture & Recommended Stack
The platform is designed as a modular, containerized 3-tier web application deployable on-premises inside a bank's data center or in an RBI-compliant Indian private cloud (e.g., AWS Mumbai / Azure Central India / GCP Mumbai) with zero external Active Directory dependencies.
Architecture Layer
Recommended Technology Stack
Core Engineering Responsibilities
Frontend Client (SPA)
React 18+ / Next.js (TypeScript), Tailwind CSS, ECharts / Recharts, React-Grid-Layout
Persistent #0F294A App Shell, 12-Col Symmetric Grid, Drag-and-Drop Dashboard Studio, Smart Search, Scoped Auditee & Dept Head Magic Link Portal.
Backend API Server
Node.js (NestJS) or Python (FastAPI) — REST + OpenAPI 3.1
Pure-numeric scoring engines, ACB methodology locks, OTP/Magic Link auth, 5-Role Kickoff Nomination & Blocker-Shift engines, HR KRA Scorecard & Report generators.
Primary Relational DB
PostgreSQL 16+ (Strict ACID, JSONB, pgvector, Native Range Partitioning)
31 normalized tables, 64-bit BIGINT/UUIDv7 PKs, Universal CHAR(18) ID generator, append-only partitioned LOG table, SQL views for Tabs 1–5 & HR Scorecard.
Evidence & WORM Vault
S3-Compatible Object Storage (MinIO On-Prem / AWS S3 Object Lock)
Stores uploaded Indent evidence, Raising/Closure Workpapers, Blocker Proof, ACB Minutes PDFs with SHA-256 hashing and 10+ year WORM cold log archival.
Private AI Co-Pilot Gateway
Enterprise Zero-Data-Retention LLM API or Bank-Hosted Private LLM (vLLM)
Powers Regulatory-to-CRCIC Ingestion (ING), Control-to-IND/CHK Suggester, Evidence Gap Analyzer, OBS/RCA Drafter, and Auditee MAP Rewriter.
Notification & OTP Engine
Bank Internal SMTP Relay / Transactional Email Gateway (TLS 1.3)
Delivers 6-digit OTPs (5–10 min TTL), Dept Head Kickoff Links, Nominee Notifications, Blocker Alerts, and automated 30/60/90 SLA & 36-month escalations.
 
3.2 Universal 18-Character 100-Year ID Standard (XXX-YYYY-000000001)
Early prototypes used 5-digit identifiers (e.g., LOG-00001), which hold only 99,999 records—exhausting audit logs within months in an active Small Finance Bank. To eliminate all sequence ceilings for 10 to 100+ years while keeping engineering simple, every module across the entire platform adopts one single, standardized 18-character display ID format:
UNIVERSAL DISPLAY ID SPECIFICATION — CHAR(18)
Exact Pattern: XXX-YYYY-000000001  (3 uppercase letters + hyphen + 4-digit year + hyphen + 9-digit zero-padded sequence = 18 characters total).
Validation Regex: ^[A-Z]{3}-\d{4}-\d{9}$
Annual Capacity: 999,999,999 (~1 Billion) records per module per calendar year, resetting cleanly to 000000001 on January 1 each year.
Internal Surrogate Primary Key: Every table uses an internal 64-bit BIGINT (or time-ordered UUIDv7) as its database primary key for high-speed joins and indexing, while display_id CHAR(18) carries a UNIQUE NOT NULL index for human, report, and API referencing.
Built-in Vintage Stamp: Even on evergreen master libraries (ENT, CAU, RSK, CTR), the YYYY segment permanently stamps the exact year that entity, risk, or control entered the bank's audit universe.
 
3.3 Complete Enterprise Module Prefix Registry (26 Modules)
All 26 enterprise modules (including the v2.0 Kickoff Nomination [KNF], Blocker Escalation [BLK], and HR Consequence Scorecard [KRA] modules) share the universal 18-character prefix registry below:
Prefix
Module / Table Name
Example 18-Char Display ID
Lifecycle Domain
Record Scope
MTH
rbia_methodology_versions
MTH-2026-000000001
Governance & Policy
Annual / Versioned ACB Lock
PRM
risk_assessment_parameters
PRM-2026-000000001
Governance & Policy
9 RBI Para 22 + Custom Params
LKP
lookup_thresholds
LKP-2026-000000001
Governance & Policy
Numeric-to-H/M/L & KRA Bands
CFD
custom_fields_config
CFD-2026-000000001
Governance & Policy
No-Code Custom Fields
ENT
auditable_entities
ENT-2026-000000001
Master Audit Universe
Evergreen (Branches, IT, BCs)
ERA
entity_risk_assessments
ERA-2026-000000001
Macro Planning
Annual / Event-Driven Scoring
EPS
entity_parameter_scores
EPS-2026-000000001
Macro Planning
Raw MIS Metrics & Evidence
PLN
annual_audit_plans
PLN-2026-000000001
Macro Planning
FY ACB-Approved Audit Plan
PLI
audit_plan_items
PLI-2026-000000001
Macro Planning
Scheduled Entity Plan Slots
CAU
cause_universe
CAU-2026-000000001
Reusable CRCIC Universe
Master Root Vulnerabilities
RSK
risk_universe
RSK-2026-000000001
Reusable CRCIC Universe
Master Risk Statements
CTR
control_universe
CTR-2026-000000001
Reusable CRCIC Universe
Master Control Library
STD
standards_library
STD-2026-000000001
Standards Crosswalk
RBI / ISO 27001 / DPDPA Clauses
CSM
control_standard_mapping
CSM-2026-000000001
Standards Crosswalk
Many-to-Many CTR-to-STD Bridge
ING
regulatory_ingestion_jobs
ING-2026-000000001
AI Ingestion Engine
Circular Upload & Staging Queue
AUD
audits
AUD-2026-000000001
Micro Execution & Report
Active Audit Tag & Report ID
KNF
audit_kickoff_nominations
KNF-2026-000000001
5-Role Ownership (v2.0)
Dept Head Kickoff Nominations
IND
indents (Master & Audit)
IND-2026-000000001
Fieldwork Execution
PBC Evidence Requests
CHK
checklists (Master & Audit)
CHK-2026-000000001
Fieldwork Execution
ToD / ToE / Substantive Steps
OBS
observations
OBS-2026-000000001
Findings & Closure
Parent Finding (1 Obs Owner)
ACT
action_plans
ACT-2026-000000001
Findings & Closure
Child Remediation Task (1 Owner)
BLK
blocker_escalations
BLK-2026-000000001
Consequence Fairness (v2.0)
Universal Blocker-Shift Logs
RCA
root_cause_analyses
RCA-2026-000000001
Findings & Closure
Confirmed 5-Whys Root Cause
KRA
hr_consequence_scorecards
KRA-2026-000000001
Consequence Mgmt (v2.0)
Quarterly 5-Role HR Scorecards
DSH
dashboard_configs (TAB/WGT)
DSH-2026-000000001
ACB Governance Portal
Metadata Dashboard Layouts
USR / LOG
users_and_roles / audit_trail
USR/LOG-2026-000000001
Security & Audit Trail
Portal Users & WORM Activity Log
 
3.4 Relational Tagging Rule (Zero ID Concatenation)
A strict engineering prohibition applies across the entire database: NEVER concatenate IDs (for example, never generate strings like AUD-2026-000000001-RSK-2026-000000005). Concatenated IDs break referential integrity, bloat reports, and prevent cross-audit trend analytics (such as detecting Repeat Observations on the same Control across FY 2026–27 and FY 2027–28).
Instead, every master object keeps its clean 18-character ID, and active engagements bind them via relational bridge tables (audit_tagged_causes, audit_tagged_risks, audit_tagged_controls) carrying audit_id as a foreign key. Crucially, each bridge row stores a snapshot_text column capturing the exact wording of the Cause, Risk, or Control on the day the audit was launched—guaranteeing that future edits to master libraries never alter closed historical audit reports.
3.5 Smart Search UX & Copy-ID Ergonomics
Because 18-character identifiers are long to read aloud in Audit Committee meetings or type manually into filters, the frontend must implement two mandatory ergonomic standards on every screen:
• Smart Search Resolver: Global search bars and table filters must parse shorthand queries. Typing 'OBS 14', 'KNF 3', or '14' inside a module view must automatically resolve and rank the matching 18-character ID (current year first, then prior years descending) using a normalized numeric-suffix index.
• One-Click Copy-ID & Monospace Styling: Every 18-character display ID rendered in tables, headers, or cards must use a crisp monospace font (JetBrains Mono / Consolas / Roboto Mono) paired with a hover-revealed one-click Copy icon that copies the full CHAR(18) string to the clipboard with a brief 'Copied!' toast notification.
3.6 PostgreSQL DDL: Universal ID Sequence Generator & Trigger
Listing 3.1 — PostgreSQL Concurrency-Safe 18-Character Display ID Generator
-- 1. Central Sequence Registry (Tracks current counter per Prefix + Year)
CREATE TABLE system_id_sequences (
   prefix          CHAR(3)     NOT NULL CHECK (prefix ~ '^[A-Z]{3}$'),
   seq_year        SMALLINT    NOT NULL CHECK (seq_year BETWEEN 2020 AND 2200),
   last_value      BIGINT      NOT NULL DEFAULT 0,
   updated_at_utc  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
   PRIMARY KEY (prefix, seq_year)
);

-- 2. Concurrency-Safe Function (Uses Atomic UPSERT Row-Lock; Zero Gaps/Collisions)
CREATE OR REPLACE FUNCTION generate_display_id(p_prefix CHAR(3))
RETURNS CHAR(18)
LANGUAGE plpgsql
AS $$
DECLARE
   v_year      SMALLINT := EXTRACT(YEAR FROM CURRENT_TIMESTAMP AT TIME ZONE 'UTC')::SMALLINT;
   v_next_val  BIGINT;
BEGIN
   IF p_prefix !~ '^[A-Z]{3}$' THEN
       RAISE EXCEPTION 'Invalid ID prefix: %. Must be 3 uppercase letters.', p_prefix;
   END IF;

   INSERT INTO system_id_sequences (prefix, seq_year, last_value, updated_at_utc)
   VALUES (p_prefix, v_year, 1, NOW())
   ON CONFLICT (prefix, seq_year)
   DO UPDATE SET
       last_value    = system_id_sequences.last_value + 1,
       updated_at_utc = NOW()
   RETURNING last_value INTO v_next_val;

   IF v_next_val > 999999999 THEN
       RAISE EXCEPTION 'Annual sequence capacity (999,999,999) exceeded for prefix % in year %.', p_prefix, v_year;
   END IF;

   RETURN p_prefix || '-' || v_year::TEXT || '-' || LPAD(v_next_val::TEXT, 9, '0');
END;
$$;

-- 3. Example Usage in Any Module Table Trigger
-- NEW.display_id := generate_display_id('KNF');  --> Outputs: 'KNF-2026-000000001'
 

Chapter 4: Standalone Passwordless Auth, RBAC & Chinese Wall Security
CHAPTER 4 OBJECTIVES
Day-1 Bank Deployability: Eliminate Active Directory (AD) and SSO integration bottlenecks using 100% Standalone Passwordless Email-OTP authentication.
Zero-Friction 5-Role & Kickoff Collaboration: Implement Scoped Magic Links + 6-Digit Email OTP for Department Head Kickoff Nominations (KNF), Primary/Co-SPOC Indents, Ownership Confirmations, and Universal Blocker Escalations (BLK).
Airtight Banking Security: Enforce Domain Whitelisting, Email Safe-Links Bot Defense, Chinese Wall RBAC, Staff 3-Year Tenure Tracking, and full non-repudiation.
 
4.1 The Zero-AD / Zero-SSO Architectural Mandate
Integrating an internal audit application with a bank's corporate Active Directory (AD) or Enterprise SSO typically introduces 3 to 6 months of infrastructure change requests, firewall exceptions, and IAM governance delays. Worse still, forcing busy Department Heads, Branch Managers, or outsourced BC coordinators to remember a separate password for an audit portal they visit twice a year is the single largest operational cause of delayed Kickoff Nominations, late Indent submissions, and overdue Observation closures.
This platform solves both problems simultaneously by operating 100% standalone with zero stored passwords anywhere in the database. Because no password hashes exist, credential-stuffing and password-database breach vectors are eliminated by design, while every authentication event remains cryptographically verifiable and logged in LOG.
4.2 Dual-Tier Passwordless Access Model (5-Role, Kickoff & Blocker Links)
Access Tier & User Group
Authentication Mechanism
Onboarding Process
Session Scope & Permitted Actions
Tier 1: Full Portal Users
(HIA_CAE, Audit_Manager, Auditor, ACB_Board_ReadOnly, Sys_Admin)
Whitelisted Email +
6-Digit OTP
Admin / HIA adds user email, employee ID, department, tenure start date, and assigns Role in users_and_roles.
Full role-based portal access. Session expires after 30 minutes of inactivity (absolute max 8 hours).
Tier 2: Line Auditees & Dept Heads
(Dept Head Nominator, Primary/Co-SPOC, Risk Owner, Control Owner, Obs Owner, Action Owner)
Scoped Magic Link +
6-Digit Email OTP
Zero account creation. Audit sends Kickoff Link to Dept Head (KNF) or tags bank email on IND, CTR, OBS, ACT, or BLK.
Strictly scoped to that single tagged workflow: nominate 5-role owners (KNF), upload evidence (IND), report wrong tagging, log a Verified Blocker Escalation (BLK), submit SMART MAP, or upload closure proof (ACT).
 
Step-by-Step Scoped Magic Link + OTP Sequence (Zero Friction, Full Non-Repudiation):
• Step 1 — Tag & Trigger: The Auditor dispatches a Department Head Kickoff Nomination Link (KNF), an Indent Evidence Request (IND), an Observation/Action Plan link (OBS/ACT), or a Blocker Escalation link (BLK) to the recipient's bank email.
• Step 2 — Cryptographic Token Issuance: The backend generates a 256-bit cryptographically random token, stores ONLY its SHA-256 hash in magic_link_tokens (bound to target_table, target_record_id, and recipient_email), and emails a direct URL valid for 7 days (or 72 hours for Kickoff Nominations).
• Step 3 — Safe-Links Bot Defense Screen: When the recipient clicks the link, the browser lands on a lightweight verification screen showing the Audit Title and Request Reference—NEVER auto-consuming the token on HTTP GET (preventing Microsoft Defender Safe Links or Mimecast email scanners from invalidating or triggering actions).
• Step 4 — 1-Tap 6-Digit Email OTP: The recipient clicks 'Send Verification Code' → receives a 6-digit OTP at the exact tagged email (valid 5–10 minutes, max 3 failed attempts) → enters the code. This stops unauthorized access if the original email was forwarded to a colleague.
• Step 5 — Scoped Action & Immutable Stamp: Upon OTP verification, the recipient executes ONLY their permitted actions (e.g., Dept Head nominates SPOC, Risk Owner & Control Owners on KNF; or SPOC/Action Owner logs a Blocker Escalation on BLK with proof). Every click stamps email, UTC timestamp, IP address, and user-agent into LOG-YYYY-000000001.
4.3 Security Guardrails, Bot Defense & Session Hygiene
Security Control
Mandatory Parameter / Limit
Developer Enforcement Rule
Domain Whitelisting
Default: Approved Bank Domains Only (e.g., @yourbank.com)
Reject OTP and Magic Link creation for non-whitelisted domains with HTTP 403 unless HIA explicitly enables external_vendor_override = TRUE on that specific ENT/IND record (e.g., External Vendor Co-SPOC).
OTP Entropy & Expiry
6 numeric digits; TTL = 5 to 10 mins (configurable, default 5 mins)
Generate using CSPRNG (crypto.randomInt / secrets). Store only salted SHA-256 hash of OTP. Never log plaintext OTPs in application logs.
Brute-Force Lockout
Max 3 wrong OTP attempts per challenge; Max 5 OTP requests / 15 mins per email
On 3rd failed attempt, invalidate challenge immediately, log AUTH_OTP_LOCKOUT in LOG, and enforce 15-minute cooldown.
Portal Session Timeout
30 minutes sliding inactivity timeout; 8-hour hard max
Issue HttpOnly, Secure, SameSite=Strict session cookie (or short-lived JWT + opaque DB refresh token). Revoke immediately on Logout or Role change.
Magic Link Expiry & Resend
7-day default TTL (72-hr SLA reminder for KNF); One-click 'Resend Link'
Clicking 'Resend Link' revokes all prior active tokens for that (target_record_id, target_email) pair and issues a fresh token.
Email Scanner Bot Defense
Zero state-changing actions on HTTP GET
All Magic Link verification, Kickoff Nomination submission, Wrong-Tagging reports, and Blocker Escalation endpoints strictly require HTTP POST with CSRF protection and verified OTP session.
 
4.4 Role-Based Access Control (RBAC) Matrix & Chinese Wall
Legend: C = Create | R = Read | U = Update | L = Lock/Approve | E = Export | S = Scoped Single-Item Access Only | — = No Access (HTTP 403).
System Module
HIA_CAE
Audit_Mgr
Auditor
ACB_Board
Sys_Admin
Line / Dept Head (Magic Link)
Methodology, SLAs & KRA Bands (MTH)
C, R, U, L
R
R
R, E
R
—
Audit Universe (ENT)
C, R, U, L
C, R, U
R, U (Draft)
R, E
R
—
Entity Risk Assessment (ERA)
C, R, U, L
C, R, U
C, R, U
R, E
—
S (Fact Verify)
Annual Audit Plan (PLN/PLI)
C, R, U, L
C, R, U
R
R, E
—
—
CRCIC Universes & STD/CSM
C, R, U, L
C, R, U, L
C, R, U (Draft)
R
—
—
AI Regulatory Ingestion (ING)
C, R, U, L
C, R, U, L
C, R (Draft)
—
—
—
Active Audit Workspace (AUD)
C, R, U, L, E
C, R, U, L, E
R, U (Assigned)
R, E
—
—
Dept Head Kickoff Nomination (KNF)
C, R, U, L
C, R, U
C, R
R
—
S (Nominate / Flag)
Indents (IND) & Evidence
R, U, E
C, R, U, L
C, R, U
R
—
S (Upload / Route)
Checklists (CHK) & Workpapers
R, L, E
C, R, U, L
C, R, U
R
—
—
Observations (OBS) & RCA
C, R, U, L, E
C, R, U, L, E
C, R, U (Draft)
R, E
—
S (Accept/MAP)
Child Action Plans (ACT)
R, L, E
C, R, U, L
C, R, U
R, E
—
S (Evidence/MAP)
Blocker Escalations (BLK)
R, L, E
R, L
R
R
—
S (Log Blocker)
HR Consequence Scorecard (KRA)
R, L, E
R (Scoped)
—
R, E
—
—
ACB Governance Portal (DSH)
R, U (Layout), L, E
R, U (Personal), E
R (Assigned)
R, E
R, U (Config)
—
Custom Fields & Domain Whitelist
C, R, U, L
R
—
—
C, R, U
—
User Mgmt & Tenure (USR/ATA)
C, R, U, L
R
—
R
C, R, U
—
Immutable Audit Trail (LOG)
R, E
R (Scoped)
—
R, E
R (No U/D)
—
 
4.5 Audit Staff Tenure (>= 3 Years) & Specialist Governance
To satisfy RBI Paragraph 51J(2) (minimum 3-year tenure for internal audit officers) and Paragraph 51K(8) (competent staff including external IT/cyber specialists and retired bank staff within Board caps), the users_and_roles table tracks:
• staff_category: Enum: In_House_Auditor | External_Specialist | Retired_Bank_Staff | Non_Audit_Admin | Board_Member.
• tenure_start_date & planned_rotation_date: For In_House_Auditor records, the system calculates active_tenure_months = MONTHS_BETWEEN(CURRENT_DATE, tenure_start_date). If an Admin attempts to deactivate or transfer an auditor before 36 months, the UI displays a hard regulatory warning requiring HIA written justification (logged in LOG and reported on ACB Portal Tab 5).
• Specialist & Retired Staff Caps: Tracks contract_expiry_date and active headcount against ACB-configured maximums, automatically surfacing utilization metrics on ACB Portal Tab 5.
4.6 REST API Contracts & JSON Payloads (Auth & Scoped Magic Links)
HTTP Method & Endpoint
Auth Tier
Purpose & Key Status Codes
POST /api/v1/auth/otp/request
Public (Rate-Limited)
Validates whitelisted email in users_and_roles; sends 6-digit OTP. Returns 200 OK (generic message to prevent email enumeration) or 429 Too Many Requests.
POST /api/v1/auth/otp/verify
Public
Verifies 6-digit OTP hash; creates session; logs AUTH_LOGIN_SUCCESS in LOG. Returns 200 OK + HttpOnly Cookie or 401/423 Locked.
POST /api/v1/auth/logout
Tier 1 Session
Revokes active session token in user_sessions; logs AUTH_LOGOUT. Returns 204 No Content.
POST /api/v1/magic-links/issue
Tier 1 (Auditor+)
Generates scoped Magic Link for KNF, IND, OBS, ACT, ERA, or BLK; checks domain whitelist (or external_vendor_override). Returns 201 Created.
POST /api/v1/magic-links/request-otp
Magic Token
Triggered by recipient clicking 'Send Verification Code' on landing page (Bot-safe POST). Emails 6-digit OTP to the tagged email.
POST /api/v1/magic-links/verify-otp
Magic Token
Verifies recipient OTP; issues 60-minute strictly scoped session bound solely to (target_table, target_record_id).
POST /api/v1/magic-links/{id}/resend
Tier 1 (Auditor+)
Revokes prior active token and issues fresh Magic Link; logs MAGIC_LINK_RESENT in LOG.
 
Listing 4.1 — Sample JSON Payloads: Issue Dept Head Kickoff Nomination Link & Verify OTP
// REQUEST: POST /api/v1/magic-links/issue
{
 "target_table": "audit_kickoff_nominations",
 "target_display_id": "KNF-2026-000000001",
 "audit_display_id": "AUD-2026-000000001",
 "recipient_email": "head.it@yourbank.com",
 "allowed_actions": ["VIEW_AUDIT_SCOPE", "CONFIRM_PRIOR_OWNERS", "SUBMIT_5ROLE_NOMINATIONS"],
 "expiry_days": 7
}

// RESPONSE: 201 Created
{
 "status": "ISSUED",
 "magic_link_ref": "MLK-2026-000000042",
 "recipient_email": "head.it@yourbank.com",
 "sla_reminder_hours": 72,
 "expires_at_utc": "2027-01-03T06:45:00Z",
 "audit_log_id": "LOG-2026-000001928"
}

// REQUEST: POST /api/v1/magic-links/verify-otp
{
 "token": "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
 "otp_code": "482917"
}

// RESPONSE: 200 OK (Scoped Session Cookie Set)
{
 "verified": true,
 "scoped_target": {
   "table": "audit_kickoff_nominations",
   "display_id": "KNF-2026-000000001",
   "allowed_actions": ["VIEW_AUDIT_SCOPE", "CONFIRM_PRIOR_OWNERS", "SUBMIT_5ROLE_NOMINATIONS"]
 },
 "session_expires_at_utc": "2026-12-27T07:50:00Z"
}
 
4.7 PostgreSQL DDL: Identity, OTP, Magic Link & Session Tables
Listing 4.2 — PostgreSQL DDL for Passwordless Auth, RBAC & Expanded Scoped Magic Links (v2.0)
CREATE TABLE domain_whitelist (
   id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   domain_name     VARCHAR(120) NOT NULL UNIQUE, -- e.g., 'yourbank.com'
   is_internal     BOOLEAN      NOT NULL DEFAULT TRUE,
   is_active       BOOLEAN      NOT NULL DEFAULT TRUE,
  approved_by_id  BIGINT       NULL,
   created_at_utc  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE users_and_roles (
   id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id          CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('USR'),
   employee_id         VARCHAR(40)  NOT NULL UNIQUE,
   full_name           VARCHAR(150) NOT NULL,
   email               VARCHAR(180) NOT NULL UNIQUE,
   department          VARCHAR(120) NOT NULL,
   system_role         VARCHAR(30)  NOT NULL CHECK (system_role IN (
                           'HIA_CAE', 'Audit_Manager', 'Auditor',
                           'ACB_Board_ReadOnly', 'Sys_Admin'
                       )),
   staff_category      VARCHAR(30)  NOT NULL CHECK (staff_category IN (
                           'In_House_Auditor', 'External_Specialist',
                           'Retired_Bank_Staff', 'Non_Audit_Admin', 'Board_Member'
                       )),
   is_audit_function   BOOLEAN      NOT NULL DEFAULT TRUE, -- Chinese Wall Flag
   tenure_start_date   DATE         NULL,                  -- RBI Para 51J(2)
   contract_expiry_dt  DATE         NULL,                  -- RBI Para 51K(8)
   is_active           BOOLEAN      NOT NULL DEFAULT TRUE,
   created_at_utc      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
   updated_at_utc      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- v2.0 Upgrade: Supports Kickoff Nominations (KNF) & Universal Blocker Escalations (BLK)
CREATE TABLE magic_link_tokens (
   id                 BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   token_hash_sha256   CHAR(64)     NOT NULL UNIQUE,
   target_table        VARCHAR(40)  NOT NULL CHECK (target_table IN (
                           'audit_kickoff_nominations', 'indents', 'observations',
                           'action_plans', 'entity_risk_assessments', 'blocker_escalations'
                       )),
   target_record_id    BIGINT       NOT NULL,
   target_display_id   CHAR(18)     NOT NULL,
   audit_display_id    CHAR(18)     NULL,
   recipient_email     VARCHAR(180) NOT NULL,
   allowed_actions     JSONB        NOT NULL,
   external_override   BOOLEAN      NOT NULL DEFAULT FALSE,
   issued_by_user_id   BIGINT       NOT NULL REFERENCES users_and_roles(id),
   expires_at_utc      TIMESTAMPTZ  NOT NULL,
   revoked_at_utc      TIMESTAMPTZ  NULL,
   last_verified_utc   TIMESTAMPTZ  NULL,
   created_at_utc      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE otp_challenges (
   id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   email               VARCHAR(180) NOT NULL,
   purpose             VARCHAR(20)  NOT NULL CHECK (purpose IN ('PORTAL_LOGIN', 'MAGIC_LINK')),
   magic_link_id       BIGINT       NULL REFERENCES magic_link_tokens(id),
   otp_hash_sha256     CHAR(64)     NOT NULL,
   salt_hex            CHAR(32)     NOT NULL,
   attempt_count       SMALLINT     NOT NULL DEFAULT 0,
   max_attempts        SMALLINT     NOT NULL DEFAULT 3,
   expires_at_utc      TIMESTAMPTZ  NOT NULL,
  consumed_at_utc     TIMESTAMPTZ  NULL,
   request_ip          INET         NOT NULL,
   created_at_utc      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE user_sessions (
   id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  session_token_hash  CHAR(64)     NOT NULL UNIQUE,
   session_type        VARCHAR(20)  NOT NULL CHECK (session_type IN ('FULL_PORTAL', 'SCOPED_AUDITEE')),
   user_id             BIGINT       NULL REFERENCES users_and_roles(id),
   magic_link_id       BIGINT       NULL REFERENCES magic_link_tokens(id),
   actor_email         VARCHAR(180) NOT NULL,
   ip_address          INET         NOT NULL,
   user_agent          TEXT         NULL,
   last_activity_utc   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
   expires_at_utc      TIMESTAMPTZ  NOT NULL,
   revoked_at_utc      TIMESTAMPTZ  NULL,
   created_at_utc      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_sessions_active ON user_sessions(session_token_hash) WHERE revoked_at_utc IS NULL;
 

Chapter 5: Full-Activity Immutable Audit Trail (LOG) & WORM Archival
CHAPTER 5 OBJECTIVES
Zero Blind Spots: Capture every CREATE, VIEW (sensitive files), UPDATE, SOFT_DELETE, STATUS_CHANGE, APPROVE, LOCK, OVERRIDE, EXPORT, AI_ACTION, AUTH, and MAGIC_LINK_ACTION event (including Kickoff Nominations & Blocker-Shifts).
Cryptographic Tamper Evidence: Enforce database-level append-only permissions (no UPDATE/DELETE even for Sys_Admin) combined with SHA-256 row hash chaining.
10-to-100-Year Retention: Partition the LOG table by Year/Month for instant queries and archive older partitions to immutable WORM cold storage.
 
5.1 Complete 12-Event Activity Coverage Matrix
Every backend service method must emit a structured event into immutable_audit_trail (LOG-YYYY-000000001) within the same database transaction as the business action (ensuring that if logging fails, the business action rolls back). The 12 mandatory event categories are:
#
Action Type Enum
Triggering Operations Covered
Required Payload Context
1
CREATE
Creation of any ENT, MTH, ERA, PLN, AUD, KNF, CAU, RSK, CTR, STD, ING, IND, CHK, OBS, ACT, BLK, RCA, KRA, USR, or Custom Field.
new_value_json (full record), actor_email, ip_address
2
VIEW_SENSITIVE
Viewing/downloading sensitive evidence files, Raising/Closure Workpapers, finalized Audit Reports, HR Scorecards, or ACB Portal views.
record_id, file_sha256_hash, audit_id_context
3
UPDATE
Modification of any editable draft field, score, weightage, or metadata.
old_value_json + new_value_json (field-level diff)
4
SOFT_DELETE
Deactivation/archival of any record (hard physical DELETE is forbidden across business tables).
old_value_json, deletion_reason
5
STATUS_CHANGE
Workflow state transitions (e.g., Draft → HIA_Reviewed, Open → Verified_Closed, IND Clarification Needed, ACT Returned Open).
from_status, to_status, record_id, rejection_reason
6
APPROVE
Maker-Checker sign-offs on CHK workpapers, OBS raising, ACT closure verification, Blocker verification, and ING staging commits.
approver_role, review_notes
7
LOCK
ACB Methodology Lock (MTH), Final Audit Report Lock (AUD), Quarterly HR Scorecard Lock (KRA), Official ACB Dashboard Lock (DSH).
acb_resolution_no, lock_timestamp
8
OVERRIDE
Any HIA Exception Override on computed H/M/L ratings, >30/60/90 SLA extensions, or external vendor domain whitelist override.
computed_value, overridden_value, mandatory_justification
9
EXPORT
Generation/download of AUD PPTX/DOCX/PDF reports, 5-Slide ACB Pack, HR Consequence Scorecard CSV/PDF, or Audit Trail extracts.
export_format, filter_criteria_json, file_sha256
10
AI_ACTION
AI Co-Pilot or Ingestion Engine suggestions Accepted, Edited, or Rejected by an Auditor or Auditee.
ai_module, suggestion_accepted_bool, edited_diff
11
AUTH_EVENT
OTP requested, OTP verified, OTP failed/locked out, Portal login, Session timeout, Manual logout.
email, auth_tier, failure_reason, ip_address
12
MAGIC_LINK_ACTION
Magic Link issued/resent/revoked; Dept Head Kickoff Nomination submitted (KNF); Nominee Wrong-Tagging flagged; Blocker Escalation logged (BLK); Evidence uploaded.
magic_link_id, target_display_id, decision_status
 
5.2 Tamper-Proof Database Controls & SHA-256 Hash Chaining
RBI IT Governance and Information Security auditors explicitly test whether a rogue DBA or System Administrator can silently alter audit logs. This platform implements three stacked layers of tamper defense:
• Layer 1 — Strict PostgreSQL Privilege Isolation: The application database user (app_rw_user) is granted ONLY INSERT and SELECT privileges on immutable_audit_trail. UPDATE, DELETE, and TRUNCATE are explicitly revoked from PUBLIC, app_rw_user, and Sys_Admin roles.
• Layer 2 — BEFORE UPDATE/DELETE Guard Trigger: Even if someone connects with elevated credentials, a database trigger raises an immediate exception ('IMMUTABLE_LOG_VIOLATION: Audit trail rows cannot be updated or deleted').
• Layer 3 — Cryptographic Hash Chaining: Each inserted row computes row_hash_sha256 = SHA256(prev_row_hash || display_id || timestamp_utc || actor_email || record_id || action_type || new_value_json). An automated nightly verification job (and an on-demand 'Verify Chain Integrity' button for RBI Inspectors) recomputes the chain to mathematically prove zero rows were altered or excised.
5.3 Year/Month Partitioning & 100-Year WORM Cold Archival
Because a busy Small Finance Bank generates millions of log rows per year, storing 10 to 100 years of logs in a single unpartitioned table would degrade database performance. The platform uses native PostgreSQL declarative range partitioning on timestamp_utc:
• Hot Tier (Years 1–3): Monthly PostgreSQL partitions (e.g., immutable_audit_trail_2026_12) remain live in fast SSD storage with B-tree indexes on (audit_id_context), (actor_email), (record_display_id), and (timestamp_utc) for sub-second filtering.
• Warm/Cold WORM Tier (Years 4–100): At the end of Year 3, an automated archival job exports each monthly partition to signed Apache Parquet + JSONL bundles, writes them to S3 Object Lock (Compliance Mode — Write Once, Read Many), verifies the partition's terminal SHA-256 chain hash, and detaches the old partition from hot PostgreSQL.
• On-Demand Regulatory Replay: When an RBI Inspector requests logs from 7 years ago (e.g., FY 2026–27 during a 2033 inspection), the HIA selects the date range in the Audit Trail Viewer, which queries the WORM archive directly via DuckDB/Athena or temporarily re-attaches the read-only partition without impacting live users.
5.4 Audit Trail Viewer UI & Tamper-Evident Export Specification
Accessible strictly to HIA_CAE, ACB_Board_ReadOnly, and Sys_Admin (plus scoped Audit_Manager access to their assigned audits), the Audit Trail Viewer provides:
• Multi-Faceted Filter Bar: Filter simultaneously by Date/Time Range (UTC & IST toggle), Actor Email, Action Type (1–12), Audit Context (AUD-YYYY-000000001), Target Record ID (Smart Search), and Module Name.
• Side-by-Side JSON Diff Drawer: Clicking any UPDATE or OVERRIDE row opens a clean visual diff highlighting old values in soft red and new values in soft green.
• Tamper-Evident Export: Exports filtered results to CSV or PDF with a footer certifying the export's UTC timestamp, exporting user email, Chain Verification Status ('INTACT — 0 Breaks'), and the SHA-256 hash of the exported file itself.
5.5 PostgreSQL DDL: Partitioned LOG Table & Append-Only Security
Listing 5.1 — PostgreSQL Partitioned Immutable Audit Trail with Append-Only Guard
CREATE TABLE immutable_audit_trail (
   id                  BIGINT GENERATED ALWAYS AS IDENTITY,
   display_id          CHAR(18)     NOT NULL DEFAULT generate_display_id('LOG'),
   timestamp_utc       TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
   actor_user_id       BIGINT       NULL,
   actor_email         VARCHAR(180) NOT NULL,
   actor_role         VARCHAR(40)  NOT NULL,
   audit_id_context    CHAR(18)     NULL,       -- e.g., 'AUD-2026-000000001'
   module_name         VARCHAR(50)  NOT NULL,
   record_display_id   CHAR(18)     NULL,       -- Target record's 18-char ID
   action_type         VARCHAR(30)  NOT NULL CHECK (action_type IN (
                           'CREATE', 'VIEW_SENSITIVE', 'UPDATE', 'SOFT_DELETE',
                           'STATUS_CHANGE', 'APPROVE', 'LOCK', 'OVERRIDE',
                           'EXPORT', 'AI_ACTION', 'AUTH_EVENT', 'MAGIC_LINK_ACTION'
                       )),
   old_value_json      JSONB        NULL,
   new_value_json      JSONB        NULL,
   ip_address          INET         NOT NULL,
   device_info         TEXT         NULL,
   prev_row_hash       CHAR(64)     NOT NULL,
   row_hash_sha256     CHAR(64)     NOT NULL,
   PRIMARY KEY (id, timestamp_utc)
) PARTITION BY RANGE (timestamp_utc);

-- Example Monthly Partition (Auto-created 3 months ahead by pg_partman / cron)
CREATE TABLE immutable_audit_trail_2026_12
   PARTITION OF immutable_audit_trail
   FOR VALUES FROM ('2026-12-01 00:00:00+00') TO ('2027-01-01 00:00:00+00');

-- High-Speed Lookup Indexes
CREATE INDEX idx_log_display_id   ON immutable_audit_trail (display_id);
CREATE INDEX idx_log_audit_ctx    ON immutable_audit_trail (audit_id_context, timestamp_utc DESC);
CREATE INDEX idx_log_record_id    ON immutable_audit_trail (record_display_id, timestamp_utc DESC);
CREATE INDEX idx_log_actor_email  ON immutable_audit_trail (actor_email, timestamp_utc DESC);

-- Append-Only Database Guard Trigger (Blocks UPDATE / DELETE unconditionally)
CREATE OR REPLACE FUNCTION prevent_log_mutation()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
   RAISE EXCEPTION 'IMMUTABLE_LOG_VIOLATION: Records in immutable_audit_trail cannot be modified or deleted.';
END;
$$;

CREATE TRIGGER trg_immutable_log_no_update
   BEFORE UPDATE OR DELETE ON immutable_audit_trail
   FOR EACH ROW EXECUTE FUNCTION prevent_log_mutation();

-- Privilege Hardening
REVOKE UPDATE, DELETE, TRUNCATE ON immutable_audit_trail FROM PUBLIC;
GRANT INSERT, SELECT ON immutable_audit_trail TO app_rw_user;
 

Chapter 6: Volume 1 QA & UAT Acceptance Test Suite
CHAPTER 6 OBJECTIVES
Sprint 1 Exit Gate: Provide 25 concrete, pass/fail acceptance test cases that QA Engineers and the Head of Internal Audit must execute before approving Volume 1 (v2.0) code.
Security & Compliance Verification: Explicitly test negative security paths—email forwarding, Safe-Links bot clicks, OTP brute force, Kickoff/Blocker token isolation, Chinese Wall violations, and SQL log tampering.
 
6.1 Test Preconditions & Verification Methodology
Before executing the Volume 1 UAT Suite, the staging environment must be seeded with: (a) one whitelisted bank domain (@testsfb.co.in), (b) one test user for each of the five Tier-1 roles (HIA_CAE, Audit_Manager, Auditor, ACB_Board_ReadOnly, Sys_Admin), (c) one test In-House Auditor with tenure_start_date = 18 months ago, and (d) an isolated SMTP capture inbox (e.g., Mailpit) for inspecting OTPs and Scoped Magic Links.
6.2 Formal QA/UAT Acceptance Test Matrix (25 Test Cases)
Test ID
Module / Area
Test Scenario & Input Action
Expected System Result (Pass Criteria)
UAT-V1-01
18-Char ID Engine
Create first KNF, BLK, KRA, and OBS records in calendar year 2026.
Generates KNF/BLK/KRA/OBS-2026-000000001; length = 18; matches ^[A-Z]{3}-\d{4}-\d{9}$.
UAT-V1-02
18-Char ID Engine
Simulate 50 concurrent API POST requests to generate IND IDs.
50 unique sequential IDs generated with zero collisions, zero deadlocks, and zero duplicate key errors.
UAT-V1-03
18-Char ID Engine
Simulate system clock rollover from 2026-12-31 to 2027-01-01 and create LOG.
display_id cleanly resets to 'LOG-2027-000000001' while preserving all 2026 records.
UAT-V1-04
Zero Concatenation
Inspect database rows when tagging RSK-2026-000000001 to AUD-2026-000000001.
Bridge row links via FK audit_id + risk_id; display_id remains clean 18-char RSK ID.
UAT-V1-05
Smart Search UX
Type 'OBS 14' or 'KNF 1' in Smart Search bar.
Instantly resolves full CHAR(18) ID; clicking Copy icon copies full 18-char ID.
UAT-V1-06
Bow-Tie Grammar
Attempt to save RSK with only risk_event and blank potential_consequence.
API returns HTTP 400 Validation Error; UI blocks save until both fields are populated.
UAT-V1-07
Bow-Tie Grammar
Enter risk_event + potential_consequence and save RSK.
System auto-generates risk_statement = 'Risk of [Consequence] due to [Risk Event].'
UAT-V1-08
Tier 1 Email-OTP
Whitelisted Auditor requests OTP and enters valid 6-digit code within 5 mins.
Login succeeds, HttpOnly Secure session cookie set, AUTH_EVENT logged in LOG.
UAT-V1-09
Zero-Password Rule
Inspect entire PostgreSQL schema for any password or password_hash column.
Zero password columns exist anywhere in database.
UAT-V1-10
OTP Expiry
Wait 6 minutes (past 5-min TTL) and submit previously valid OTP.
API returns HTTP 401 OTP_EXPIRED; login denied and logged in LOG.
UAT-V1-11
OTP Brute Force
Submit 3 consecutive wrong 6-digit OTPs for same email.
Challenge invalidated on 3rd failure; 15-min cooldown enforced (HTTP 423); AUTH_OTP_LOCKOUT logged.
UAT-V1-12
Session Timeout
Leave Tier 1 portal idle for 31 minutes, then click any API action.
API returns HTTP 401 SESSION_EXPIRED; UI redirects cleanly to Email-OTP login screen.
UAT-V1-13
Domain Whitelist
Auditor tries to send Magic Link to personal@gmail.com without HIA override.
API blocks with HTTP 403 DOMAIN_NOT_WHITELISTED; no email dispatched.
UAT-V1-14
External Co-SPOC
HIA enables external_vendor_override = TRUE on BC/Vendor Co-SPOC IND; send link.
Magic Link dispatches to vendor email; OVERRIDE event logged in LOG with HIA justification.
UAT-V1-15
Safe-Links Defense
Send automated HTTP GET to Kickoff Magic Link URL 5 times (email scanner test).
Token remains valid and unconsumed; zero state change occurs on GET.
UAT-V1-16
KNF & BLK Tokens
Issue Magic Links with target_table = 'audit_kickoff_nominations' and 'blocker_escalations'.
Both tokens issue cleanly, verify via 6-digit OTP, and log MAGIC_LINK_ACTION in LOG.
UAT-V1-17
Scoped Isolation
Authenticated Dept Head or Auditee edits URL to access /audits or another KNF/IND ID.
Backend returns HTTP 403 SCOPE_VIOLATION; zero unauthorized data leaked.
UAT-V1-18
Magic Link Resend
Auditor clicks 'Resend Link' on an active KNF/IND; user tries clicking OLD link.
Old link returns HTTP 410 TOKEN_REVOKED; new link works cleanly.
UAT-V1-19
Chinese Wall RBAC
Attempt to assign an In-House Auditor (is_audit_function=TRUE) as Ops Risk/Action Owner.
Backend blocks assignment with HTTP 403 CHINESE_WALL_VIOLATION.
UAT-V1-20
HR KRA RBAC Gate
Standard Auditor or Sys_Admin attempts GET /api/v1/consequence-scorecard/export.
API returns HTTP 403 FORBIDDEN (strictly HIA_CAE, ACB_Board, or scoped Audit_Mgr).
UAT-V1-21
Staff Tenure Alert
Admin attempts to rotate/deactivate Auditor with 18 months tenure (<36m).
UI blocks silent rotation, displays RBI Para 51J(2) alert, requires HIA justification logged in LOG.
UAT-V1-22
Immutable LOG
Execute CREATE, UPDATE, MAGIC_LINK_ACTION (KNF/BLK), EXPORT actions.
All 4 actions appear sequentially in immutable_audit_trail with valid IP, email, and JSON diffs.
UAT-V1-23
Append-Only Guard
Connect as app_rw_user and execute UPDATE/DELETE on immutable_audit_trail.
PostgreSQL rejects command with permission denied / IMMUTABLE_LOG_VIOLATION trigger error.
UAT-V1-24
Hash Chain Integrity
Run Chain Integrity Verification job across 100 consecutive LOG rows.
Verifier confirms 100/100 SHA-256 links match with 'INTACT — 0 Breaks' status.
UAT-V1-25
Tamper-Evident PDF
HIA exports filtered Audit Trail to PDF from Audit Trail Viewer.
Exported PDF displays UTC timestamp, HIA email, Chain Status 'INTACT', and file SHA-256 footer.
 
6.3 Volume 1 Engineering Sign-Off Checklist
Sign-Off Gate
Owner
Verification Criteria
Status
1. Regulatory & Taxonomy Sign-Off
Head of Internal Audit (HIA)
RBI SFB 2026 Para 51J/51K/18(3)/22 mapping, 6 Laws & Bow-Tie grammar verified.
[  ] Pending
2. Database & ID Scalability Gate
Lead Backend Architect
All Volume 1 v2.0 DDL scripts deployed; 26 prefixes (incl. KNF/BLK/KRA) concurrency tested.
[  ] Pending
3. InfoSec & Passwordless Auth Gate
CISO / AppSec Reviewer
Zero passwords stored; KNF/BLK Magic Links, Safe-Links defense & Chinese Wall RBAC verified.
[ ] Pending
4. Immutable LOG & WORM Gate
IS Audit / QA Lead
All 25 UAT-V1 test cases passed; append-only trigger & SHA-256 chain verified.
[  ] Pending
 
Chapter 7: Day-1 Blank-Slate Onboarding & Master Audit Universe (ENT)
CHAPTER 7 OBJECTIVES
Day-1 Blank-Slate Setup: Launch the platform with zero forced sample clutter so the bank builds an authentic, clean Audit Universe from Day 1.
Activity-Level Granularity: Operationalize RBI Paragraph 51K(4)(f) by decomposing multi-activity branches and departments into separate auditable activities.
Mandatory Regulatory Coverage: Enforce Para 51J(1) Outsourced/BC flags and Para 51J(3) 36-Month Ceiling auto-tracking on every ENT-YYYY-000000001 record.
 
7.1 The Day-1 Blank-Slate Greenfield Philosophy
Many commercial GRC tools ship pre-stuffed with hundreds of generic foreign-bank sample entities, risks, and controls that auditors must spend weeks deleting before they can run their first real audit. On initial production deployment, this platform strictly enforces a Day-1 Blank-Slate Architecture for all operational universes (ENT, CAU, RSK, CTR, IND, CHK).
The ONLY pre-seeded records permitted on Day 1 are: (1) the structural RBI Paragraph 22 parameter definitions (with blank weightage boxes + an optional one-click 'Load SFB Industry Benchmark' button), (2) the 9-cell Risk Exposure Matrix (A–I), Prioritisation Matrix (P1–S4), strict 30/60/90 SLA defaults, and HR KRA Penalty Band templates, and (3) the default 5-Tab ACB Dashboard template. Auditors can populate the Master Audit Universe (ENT-YYYY-000000001) upfront via the UI or Bulk CSV/XLSX import, OR create new entities inline while drafting an Annual Audit Plan.
7.2 Entity Taxonomy & Activity-Level Granularity (RBI Para 51K(4)(f))
RBI Paragraph 51K(4)(f) explicitly mandates activity-level granularity: an entity handling multiple distinct business lines must not be hidden under a single blended risk score. For example, a single Small Finance Bank branch often operates four very different risk profiles simultaneously—Micro-credit (JLG), MSME Secured Lending, Retail Deposits/Cash Vault, and Business Correspondent (BC) Supervision. A blended score would mask High-Risk Micro-credit lapses behind Low-Risk Deposit controls.
To enforce this cleanly in software, auditable_entities (ENT) implements a Parent-Unit → Child-Activity self-referencing hierarchy (parent_entity_id):
Entity Category (Enum)
Typical SFB Examples
Activity-Level Decomposition Rule (Para 51K(4)(f))
Outsourced Flag
HO_Department
IT & InfoSec, Treasury, Credit Underwriting, HR, Finance & Accounts
Decompose by core sub-function (e.g., IT Dept → IT Change Management, PAM/Access Mgmt, DR/BCP, CBS Ops).
Optional (Usually FALSE)
Branch
Mumbai Main Branch, Andheri East Branch, Rural Unbanked Outlet
Can be audited as whole branch OR decomposed into child activities: Micro-credit, MSME, Deposits/Cash, Gold Loan.
FALSE
Regional_Office
Ahmedabad Regional Hub, Pune Zonal Office
Tracks regional credit sanctioning, branch supervision, and regional cash/currency chest oversight.
FALSE
BC_Agent_Network
Central Region BC Network, Corporate BC Partner (e.g., PayNearby/Fino)
Separate ENT per Corporate BC or Regional BC cluster to track agent KYC, cash limits, and settlement controls.
MANDATORY TRUE (Para 51J(1))
IT_System
Core Banking System (CBS), UPI/IMPS Switch, Mobile Banking App, Loan Origination (LOS)
Each Tier-1 application receives its own ENT record so IT/Cyber audits track RTO, patching, and API security directly.
Optional (TRUE if SaaS/Hosted)
Loan_Deposit_Product
Digital Micro-Loan, Video-KYC Savings, Priority Sector Agri Loan
Product-level ENT enabling thematic end-to-end product audits across policy, IT, and branch execution.
FALSE
Outsourced_Vendor
ATM Managed Services Vendor, Cloud Data Center, Call Center / Recovery Agency
Mandatory inclusion of critical third-party material outsourcing partners per RBI IT Outsourcing & Para 51J(1).
MANDATORY TRUE (Para 51J(1))
 
7.3 Governance Flags & 36-Month Regulatory Ceiling Tracking
Every Auditable Entity carries live regulatory telemetry fields that feed directly into the Macro Annual Audit Plan (Volume 3) and the ACB Governance Portal (Volume 7):
• Outsourced Activity Flag (is_outsourced): Boolean flag (auto-locked TRUE when entity_type IN ('BC_Agent_Network', 'Outsourced_Vendor')). Guarantees visibility in the Para 51J(1) Outsourced & BC Coverage KPI on ACB Portal Tab 2 and Tab 5.
• Thematic Supervisory Flags (is_fraud_prone, is_aml_relevant, is_psl_relevant, is_it_cyber_critical): Boolean tags aligning each entity to the mandatory RBI Paragraph 51K(3)(ii) thematic scorecard on ACB Portal Tab 5.
• Automated 36-Month Regulatory Ceiling Engine (Para 51J(3)): Every ENT tracks last_closed_audit_id, last_audit_date, and auto-calculated next_audit_due_date. A nightly scheduled job computes months_elapsed = MONTHS_BETWEEN(CURRENT_DATE, COALESCE(last_audit_date, go_live_date)) and updates ceiling_status: GREEN (< 30 months), AMBER_WATCHLIST (30 to 35.9 months), or RED_BREACH (>= 36 months). Never-audited entities carry a 'NEVER_AUDITED' badge triggering Day-1 Control Risk Score 3 in Volume 3.
7.4 ENT Screen UI Blueprint & Field-Level Validation Matrix
UI Field Label
DB Column Name
Data Type & Constraint
Default / Validation Rule & Error Message
Entity ID
display_id
CHAR(18), Auto, Read-Only
Auto-generated on Save: ENT-YYYY-000000001. Monospace + Copy-ID icon.
Entity Name
entity_name
VARCHAR(180), Mandatory
Min 3 chars. Unique active combination of (entity_name, business_activity). Error: 'Duplicate active entity/activity.'
Entity Type
entity_type
Enum (7 values), Mandatory
Dropdown: HO_Department, Branch, Regional_Office, BC_Agent_Network, IT_System, Loan_Deposit_Product, Outsourced_Vendor.
Parent Unit (Optional)
parent_entity_id
BIGINT FK → ENT, Optional
Searchable dropdown to link child activities to a parent Branch or HO Dept. Prevents circular self-reference.
Business Activity
business_activity
VARCHAR(150), Mandatory
Specific activity per Para 51K(4)(f) (e.g., 'IT Change Management', 'Micro-credit JLG Lending').
Department / Vertical
department_name
VARCHAR(120), Mandatory
Standardized Bank Vertical (e.g., 'IT & InfoSec', 'Credit & Microfinance', 'Branch Operations').
Dept Head / Process Owner Email
process_owner_email
VARCHAR(180), Mandatory
Validated against domain_whitelist. Default recipient for Audit Kickoff Nomination Link (KNF) and ERA Fact Check.
Dept Head / Process Owner Name
process_owner_name
VARCHAR(150), Mandatory
Full name & designation (e.g., 'Head – IT & InfoSec'). Displayed on ACB Dashboard.
Outsourced / BC?
is_outsourced
BOOLEAN, Mandatory
Default FALSE; auto-forced TRUE & locked if entity_type is BC_Agent_Network or Outsourced_Vendor.
Supervisory Flags
is_fraud_prone, is_aml_relevant, is_psl_relevant, is_it_cyber
4x BOOLEAN Checkboxes
Default FALSE. Drives SFB Thematic Scorecard aggregation on ACB Portal Tab 5.
Last Audit Date
last_audit_date
DATE, System/Migration
Editable ONLY during Day-1 historical migration (by HIA); thereafter auto-updated exclusively upon AUD Final Lock.
Next Audit Due Date
next_audit_due_date
DATE, Auto-Computed
Auto-calculated = last_audit_date + Board Policy Months (12/24/36). Capped strictly at +36 months.
Custom Fields Block
custom_values (JSONB)
Dynamic Metadata
Auto-renders any active Custom Fields configured for target_module = 'ENT' (Chapter 10).
 
7.5 Bulk Onboarding (CSV/XLSX) & Branch Merger / Soft-Retire Rules
Small Finance Banks with 300+ branches and dozens of BC networks cannot key in every entity manually on Day 1. The ENT screen must include a governed Bulk Import Wizard:
• Template Download & Dry-Run Validator: Downloads a pre-formatted XLSX template with dropdown validations. Uploading a file runs an atomic dry-run validation displaying row-by-row errors (invalid email domain, missing business_activity, duplicate names) before committing any row.
• Zero Physical Deletion (Soft-Retire & Merger Lineage): Entities can never be hard-deleted because closed historical audits, observations, and 36-month compliance logs depend on them. If a branch closes or merges into another branch, the HIA sets status = 'RETIRED' or 'MERGED', records merged_into_entity_id, enters a mandatory reason, and the system logs SOFT_DELETE in LOG while automatically excluding the retired entity from future Annual Plans.

Chapter 8: RBIA Methodology Configuration & Weightage Engine (MTH & PRM)
CHAPTER 8 OBJECTIVES
Zero Hardcoded Weights: Ensure all 9 RBI Paragraph 22 parameter weightages start editable for the Head of Internal Audit (HIA) before ACB sign-off.
One-Click Industry Benchmarks: Provide an optional 'Load SFB Industry Benchmark' template (Inherent 35/25/15/15/10% and Control 35/30/20/15%).
Hard 100.00% Math Gate: Disable submission for ACB approval until both Inherent Risk and Control Risk parameter tables sum strictly to 100.00%.
 
8.1 Regulatory Mandate: Eliminating Hardcoded Risk Weights (Para 51K(2))
Under RBI (Small Finance Banks – Internal Audit Function) Directions, 2026, Paragraph 22 lists nine mandatory risk assessment parameters, while Paragraph 51K(2) states that the bank's Board/ACB-approved RBIA Policy—not the software vendor—must define how those parameters are mapped to Inherent Risk versus Control Risk and what weightage (%) each parameter carries.
Consequently, developers are strictly forbidden from hardcoding parameter weights or axis assignments in application code. Every weightage, axis assignment, 1/2/3 scoring rubric, remediation SLA, and HR consequence band must live inside database configuration tables governed by a versioned Methodology record (MTH-YYYY-000000001).
8.2 Blank Editable Editor vs. SFB Industry Benchmark Template
When the HIA initializes a new Methodology version (MTH-2026-000000001), the Weightage (%) column opens blank and editable so the HIA can input custom bank-specific percentages. At the top right of the screen, a single button—[ Load SFB Industry Benchmark ]—pre-fills the recommended Indian Small Finance Bank percentages below, which remain fully editable until ACB Lock:
Para 22 #
Mandatory RBI Parameter
Default Axis
SFB Industry Rationale
Benchmark Weight (%)
Param (8)
Volume of business & complexity of activities
Inherent Risk
Primary scale & transaction complexity driver across CBS, UPI, MSME, and Micro-credit.
35.00%
Param (2)
Proposed changes in business lines or change in focus
Inherent Risk
New loan schemes, digital lending APIs, BC tie-ups, and policy revisions create unseasoned risk.
25.00%
Param (6)
Industry trends and other environmental factors
Inherent Risk
Sector-wide fraud patterns, cyber advisories, regional microfinance stress, and RBI focus.
15.00%
Param (3)
Significant change in management / key personnel
Inherent Risk (or Split)
Attrition or rotation of branch heads, credit leads, or DevOps engineers weakens continuity.
15.00%
Param (9)
Substantial performance variations from budget
Inherent Risk
Abnormal portfolio spikes or capex/opex variances signal aggressive growth or weak oversight.
10.00%
TOTAL
INHERENT BUSINESS RISK AXIS (5 PARAMETERS)
Inherent Axis
Hard System Validation: Must equal 100.00% before Submit is enabled.
100.00%
Param (1)
Previous internal audit reports and compliance
Control Risk
Direct evidence of past control failures, open/repeat OBS, and prior AUD Control Health Score.
35.00%
Param (4)
Results of latest regulatory examination report
Control Risk
RBI AFI / RBS / SSM supervisory findings carry maximum compliance severity for SFBs.
30.00%
Param (5)
Reports of external auditors
Control Risk
Statutory, Concurrent (critical in SFB branches/treasury), and IS/Cyber audit observations.
20.00%
Param (7)
Time elapsed since last audit
Control Risk
Longer unaudited intervals increase the probability of undetected control drift.
15.00%
TOTAL
CONTROL RISK AXIS (4 PARAMETERS)
Control Axis
Hard System Validation: Must equal 100.00% before Submit is enabled.
100.00%
 
8.3 Hard 100.00% Validation Engine & Split-Axis Support
To guarantee mathematical integrity before the HIA presents the methodology to the Audit Committee of the Board:
• Live Dual-Axis Summation Bar: As the HIA edits percentages in the final Weightage (%) column, the UI displays live badges at the bottom of both tables: 'Inherent Total: 85.00% (Remaining: 15.00%)' in Amber until it hits exactly 100.00% (turning Emerald Green).
• Submit & Lock Gate: Both the frontend button [ Submit for ACB Approval ] AND the backend API endpoint POST /api/v1/methodologies/{id}/submit strictly reject any payload where SUM(inherent_weights) != 100.00 OR SUM(control_weights) != 100.00 (HTTP 422 UNPROCESSABLE_ENTITY).
• Split-Axis Support: If a bank's RBIA Policy assigns a parameter (such as Param 3: Management Change) to BOTH axes, the configuration allows splitting it (e.g., 10% in Inherent Axis + 5% in Control Axis), with each axis still validated independently to 100.00%.
8.4 Configurable 1/2/3 Scoring Rubrics & Custom SFB Parameters
Every parameter row in risk_assessment_parameters (PRM-YYYY-000000001) stores explicit, editable Score 1 (Low), Score 2 (Medium), and Score 3 (High) criteria definitions—tagged by metric_type:
• Quantitative_Band: Stores structured numeric threshold boundaries (e.g., Param 7: <= 12 months = 1; > 12 to 24 months = 2; > 24 months or Never Audited = 3) so Volume 3's assessment screen auto-scores raw MIS inputs with zero human dropdown selection.
• Binary_Checklist: Stores exactly 3 objective Yes/No fact questions in JSONB (0 Yes = Score 1; 1 Yes = Score 2; >= 2 Yes = Score 3) for qualitative parameters like Param (2) Proposed Business Changes or Param (6) Industry Trends.
• Custom SFB Parameters: While the 9 RBI Paragraph 22 parameters cannot be deleted (is_rbi_mandatory = TRUE), the HIA can click [ + Add Custom Parameter ] (e.g., 'BC Cash Handling Concentration' or 'Digital API Outage Frequency') and rebalance weights to 100.00% prior to ACB Lock.

Chapter 9: ACB Approval Locks, 30/60/90 SLAs & HR KRA Penalty Bands (MTH & LKP)
CHAPTER 9 OBJECTIVES
Formal Board Governance: Enforce the Draft → HIA_Reviewed → ACB_Locked workflow requiring signed ACB Minutes PDF upload and Resolution Reference.
Pure-Numeric Lookup Tables: Lock the 1.00–3.00 axis thresholds, 12/24/36-month Board audit cycles, and 0–100 Audit Report Rating cutoffs in LKP.
v2.0 Accountability Locks: Lock strict 30 / 60 / 90 Day Remediation SLAs (H / M / L) and ACB/HR-approved KRA Consequence Penalty Bands inside MTH so consequence management is 100% transparent and tamper-proof.
 
9.1 Maker–Checker–ACB Approval State Machine
State
Permitted Actor(s)
Editable Fields
Exit Transition & Mandatory Validation Gate
DRAFT
HIA_CAE (Maker)
All PRM weights, rubrics, LKP cutoffs, 12/24/36 cycles, 30/60/90 SLAs, and HR KRA penalty weights.
Transition to HIA_REVIEWED requires: Inherent SUM = 100.00%, Control SUM = 100.00%, all 9 RBI params active, zero overlapping LKP/KRA ranges.
HIA_REVIEWED
HIA_CAE
Read-only preview; exportable as 'ACB Agenda Note PDF' for Board meeting.
Can revert to DRAFT (logged) OR transition to ACB_LOCKED upon entering ACB Resolution No., Approval Date, and uploading signed Minutes PDF.
ACB_LOCKED
NONE (Strictly Read-Only)
ZERO editable fields. Enforced by PostgreSQL BEFORE UPDATE trigger across PRM, LKP, Matrix & KRA.
Active production methodology for the Financial Year. Transitions to ARCHIVED only when a newer version is ACB_LOCKED for a new FY.
ARCHIVED
NONE (Read-Only Historical)
ZERO editable fields. Retained permanently for RBI inspection replay.
Terminal state. All prior FY Entity Risk Assessments (ERA) and HR KRA Scorecards remain bound to their original methodology_id.
 
9.2 Mandatory ACB Lock Evidence & Multi-Year Version Control
Clicking [ Lock Methodology (ACB Approved) ] opens a formal Governance Lock Modal requiring three mandatory inputs: (1) acb_resolution_no (e.g., 'ACB/2026-27/Q1/RES-04'), (2) acb_approval_date (cannot be a future date), and (3) signed ACB Minutes / Agenda Note PDF (stored in the S3 Evidence Vault with an auto-computed SHA-256 hash). Once locked, the software writes a LOCK event to LOG-YYYY-000000001 and displays a green 'ACB LOCKED — FY 2026–27 v1.0' badge on ACB Portal Tab 5.
Multi-Year Version Control Rule: When the bank enters FY 2027–28 (or obtains mid-year ACB approval to revise weights or KRA penalty bands), the HIA clicks [ Clone to New Version ]. The software copies MTH-2026-000000001 (v1.0) into a fresh DRAFT record MTH-2027-000000001 (v2.0), preserving 100% of FY 2026–27's locked calculations intact for 10+ years of regulatory traceability.
9.3 Pure-Numeric Lookup Thresholds (LKP) & Board 12/24/36 Policy
Every numeric-to-rating conversion in the platform is driven by the ACB-locked lookup_thresholds (LKP-YYYY-000000001) and exposure_matrix_rules tables:
Lookup Category
Min Score (Inclusive)
Max Score (Inclusive)
Output Code / Rating
Downstream System Action
INHERENT_AXIS_HML
1.00
1.66
L (Low Inherent Risk)
Plots on Bottom Row of Risk Exposure Matrix (Cells G, H, I).
INHERENT_AXIS_HML
1.67
2.33
M (Medium Inherent Risk)
Plots on Middle Row of Risk Exposure Matrix (Cells D, E, F).
INHERENT_AXIS_HML
2.34
3.00
H (High Inherent Risk)
Plots on Top Row of Risk Exposure Matrix (Cells A, B, C).
CONTROL_AXIS_HML
1.00
1.66
L (Low Control Risk)
Plots on Left/Strong Column of Exposure Matrix (Cells A, D, G).
CONTROL_AXIS_HML
1.67
2.33
M (Medium Control Risk)
Plots on Middle Column of Exposure Matrix (Cells B, E, H).
CONTROL_AXIS_HML
2.34
3.00
H (High Control Risk)
Plots on Right/Weak Column of Exposure Matrix (Cells C, F, I).
AUDIT_REPORT_HML
80.00
100.00
L (Low Risk / Satisfactory)
Capped at M if >= 1 High OBS; feeds Control Risk Param (1) = 1.
AUDIT_REPORT_HML
60.00
79.99
M (Medium / Needs Improvement)
Capped at H if >= 3 High OBS; feeds Control Risk Param (1) = 2.
AUDIT_REPORT_HML
0.00
59.99
H (High Risk / Unsatisfactory)
Immediate MD/CEO & ACB Escalation; feeds Control Risk Param (1) = 3.
 
Board-Approved Audit Frequency Policy (Locked Inside exposure_matrix_rules):
Matrix Cell
Inherent x Control
Composite Rating
Board Frequency
Mandatory Testing & Escalation Rule
Cell C
High x High
EH (Extremely High)
Every 12 Months
Tier 1 (Q1–Q2); Mandatory 100% Transaction Testing (Para 18(3)).
Cell B / F
H x M  /  M x H
VH (Very High)
Every 12 Months
If Risk Trend = Increasing → Auto-escalate to Cell C urgency & 100% testing (Para 51K(4)(iii)(e)).
Cell A / E / I
H x L / M x M / L x H
H (High)
Every 12 Months
Tier 3 (Q3–Q4); Comprehensive statistical sample & control remediation focus.
Cell D / H
M x L  /  L x M
M (Medium)
Every 24 Months
Periodic sample testing across core controls.
Cell G
Low x Low
L (Low)
Every 36 Months
Hard 36-month regulatory ceiling (Para 51J(3)) + random Surprise Checks.
 
9.4 Zero Silent Overrides & HIA Exception Escalation Protocol
Once a methodology is ACB_LOCKED, no auditor can silently change a calculated H/M/L rating, extend a remediation SLA past 30/60/90 days, or alter an HR KRA penalty band. If an extraordinary supervisory event requires an HIA Exception Override, the software enforces: (1) HIA_CAE-only permission, (2) minimum 50-character written rationale, (3) side-by-side retention of both original computed and overridden values, and (4) an immutable OVERRIDE event logged in LOG and appended to the quarterly ACB pack.
9.5 Strict 30/60/90 SLA Policy & HR/ACB KRA Consequence Penalty Bands (v2.0)
To enforce consistent remediation discipline and fair, transparent consequence management across all 5 Auditee Roles (Audit SPOC, Control Owner, Risk Owner, Observation Owner, Action Owner), Edition v2.0 locks two additional governance tables under the ACB-approved Methodology (MTH):
ACB-LOCKED REMEDIATION SLA DEFAULTS (STRICT 30 / 60 / 90 DAYS)
High (H) Severity Observation / Child Action Plan: Maximum 30 Calendar Days from issuance date (default_sla_high_days = 30).
Medium (M) Severity Observation / Child Action Plan: Maximum 60 Calendar Days from issuance date (default_sla_med_days = 60).
Low (L) Severity Observation / Child Action Plan: Maximum 90 Calendar Days from issuance date (default_sla_low_days = 90).
Exception Gate: Any target_closure_date set beyond 30 / 60 / 90 days is blocked by default unless the HIA approves an explicit SLA Exception Override (logged in LOG and flagged on ACB Portal Tab 4).
 
ACB & HR-Approved Pure-Numeric KRA Consequence Penalty Bands (Locked in kra_penalty_bands — executed in Volume 6):
Final KRA Score Band (0–100)
Appraisal Rating Cap
Variable Pay / Bonus Deduction (%)
Governance Escalation Action
80.00 to 100.00
No Cap (Full Eligibility)
0.00%
None — Compliant Governance Posture
60.00 to 79.99
Capped at 'Meets Expectations'
-5.00%
Department Head Review
40.00 to 59.99
Capped at 'Needs Improvement'
-15.00%
Formal HR + HIA Escalation Memo
0.00 to 39.99
Formal Compliance / Performance Flag
-25.00% (Hold / Malus)
Named on ACB Portal + Board Explanation; Bonus Held Until Verified Closed
 
Default Per-Breach Deduction Weights (Locked in kra_deduction_weights under MTH; customizable by HIA/HR prior to ACB Lock):
Role
Controllable Breach Code
Default Deduction (Pts)
Safe-Harbor Blocker Rule (Volume 6)
1. Audit SPOC
SPOC_UNROUTED_OR_UNESCALATED_IND
-10.00 / Indent
0 deduction if Blocker Escalation (BLK) logged >= 48 hrs before due date.
2. Control Owner
CTRL_HIGH_TOE_OBS | CTRL_REPEAT_OBS | CTRL_LATE_IND
-20.00 | -15.00 | -10.00
Only penalized for Operating (ToE) failures & late/rejected IND data.
3. Risk Owner
RISK_HIGH_TOD_GAP | RISK_AUDIT_BELOW_60
-20.00 | -30.00
Owns Design (ToD) gaps, unmapped STD clauses & unit score < 60.
4. Observation Owner
OBS_LATE_ACT_ASSIGN | OBS_HIGH_SLA_BREACH | OBS_EXTENSION | OBS_UNESCALATED_EXT
-10.00 | -30.00 | -10.00 | -10.00
0 deduction for external dept slippage if escalated >= 7d before SLA.
5. Action Owner
ACT_OVERDUE_TARGET | ACT_AUDIT_REJECTION
-25.00 | -10.00 / Reject
SLA clock pauses & shifts if Verified Dependency Blocker (BLK) logged.
 

Chapter 10: No-Code Custom Fields Builder (Future-Proofing Engine)
CHAPTER 10 OBJECTIVES
Continuous Requirement Expansion: Allow the HIA or Sys_Admin to add new tracking fields to ENT, ERA, AUD, IND, OBS, or ACT anytime without code changes or database migrations.
High-Performance JSONB Storage: Store custom values in GIN-indexed PostgreSQL JSONB columns so custom fields are searchable, filterable, and reportable in real time.
Strict Historical Integrity: Prevent physical deletion of custom fields—enforcing soft-retirement so closed audit records never lose historical data.
 
10.1 Architectural Purpose: Expanding Requirements Without Rewriting Code
Banking regulation and internal audit requirements evolve continuously—a new RBI circular may suddenly require tracking 'DPDP Personal Data Impact (Yes/No)' on every Auditable Entity, 'CBS Patch Ticket Number' on every IT Observation, or 'Board Sub-Committee Reference' on every Action Plan. Waiting for a developer sprint to alter tables and redeploy screens slows down audit governance. The No-Code Custom Fields Builder (CFD-YYYY-000000001) lets the HIA or Sys_Admin define, validate, and publish new fields in under 60 seconds.
10.2 Supported Field Types, Validation Rules & Scoped Modules
Supported Field Type
UI Component Rendered
Admin-Configurable Validation Options
Example SFB Use Case
TEXT_SHORT
Single-line text input
Min/Max length (up to 250 chars), optional Regex pattern.
ITSM Change Ticket Ref (e.g., ^CR-\d{4,6}$).
TEXT_LONG
Multi-line textarea
Max length (up to 4,000 chars), mandatory toggle.
Additional Regulatory Commentary.
NUMBER_DECIMAL
Numeric input
Min/Max value, decimal places (0–4), currency prefix (INR).
Estimated Customer Exposure Amount (INR Lakhs).
DATE
Calendar date picker
Allow past/future dates, min/max date bounds.
RBI Supervisory Letter Date.
DROPDOWN_SINGLE
Select dropdown
Admin-defined option list (JSON array), default value.
Banking Zone (North / South / East / West).
MULTI_SELECT
Tag multi-select pills
Admin-defined option list, min/max selections.
Impacted Channels (UPI, IMPS, AEPS, Branch, Mobile).
BOOLEAN_TOGGLE
Yes / No switch
Default TRUE/FALSE.
DPDPA Personal Data Involved? (Yes / No).
EMAIL_ADDRESS
Validated email box
Auto-validated against domain_whitelist.
Secondary Escalation Officer Email.
FILE_ATTACHMENT
Evidence upload dropzone
Allowed MIME types (PDF/XLSX/PNG), max size (25 MB), auto SHA-256.
Supporting Regulatory Exemption Letter.
 
Scoped Target Modules: Custom fields can be attached to any of six core lifecycle screens: ENT (Audit Universe), ERA (Entity Risk Assessment), AUD (Audit Engagement), IND (Audit Indent), OBS (Observation), and ACT (Child Action Plan).
10.3 JSONB Storage, Indexing & Dynamic Report/Dashboard Exposure
Rather than executing risky ALTER TABLE statements at runtime or building slow Entity-Attribute-Value (EAV) joins, every target table (auditable_entities, audits, observations, action_plans) includes a dedicated custom_fields_data JSONB NOT NULL DEFAULT '{}' column indexed with a PostgreSQL GIN (jsonb_path_ops) index.
• Backend Schema Validation: On every POST/PATCH to a target record, the backend loads active custom_fields_config rows for that module and validates all mandatory custom fields, types, and dropdown options before saving.
• Automatic Exposure to Reports & Dashboards: Each custom field definition includes two boolean toggles: show_in_audit_report (automatically renders the field inside the AUD DOCX/PDF report table) and expose_to_dashboard_studio (makes the field immediately available as a filter or column inside Volume 7's ACB Dashboard Studio).
10.4 Lifecycle Governance & Soft-Retire Protection
Once a custom field has been populated on at least one record, the system blocks changing its field_type or deleting its definition. Admins may only toggle is_active = FALSE (Soft-Retire), which hides the field from new creation forms while preserving historical values on existing records and closed audit reports—logged automatically as SOFT_DELETE in LOG.

Chapter 11: Volume 2 PostgreSQL Database Schema & REST API Contracts
CHAPTER 11 OBJECTIVES
Production-Ready SQL DDL (v2.0): Deliver complete PostgreSQL 16+ DDL for ENT, MTH (with 30/60/90 SLA locks), PRM, LKP, exposure_matrix_rules, kra_penalty_bands, kra_deduction_weights, and CFD.
Database-Enforced ACB Lock: Extend the PostgreSQL immutability trigger so neither risk weights nor HR KRA penalty bands can be mutated once MTH is ACB_LOCKED.
Clean REST API Contracts: Specify exact endpoints and JSON payloads for Entity creation, Methodology 100% validation/lock, KRA Penalty configuration, and No-Code Custom Fields.
 
11.1 PostgreSQL DDL: ENT, MTH, PRM, LKP, KRA Penalty Rules & CFD Tables
Listing 11.1 — PostgreSQL DDL for ENT, ACB Methodology (30/60/90 SLA), PRM, LKP & HR KRA Rules (v2.0)
-- 1. Master Audit Universe (ENT-YYYY-000000001)
CREATE TABLE auditable_entities (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id              CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('ENT'),
   parent_entity_id        BIGINT       NULL REFERENCES auditable_entities(id),
   entity_name             VARCHAR(180) NOT NULL,
   entity_type             VARCHAR(30)  NOT NULL CHECK (entity_type IN (
                               'HO_Department', 'Branch', 'Regional_Office',
                              'BC_Agent_Network', 'IT_System',
                               'Loan_Deposit_Product', 'Outsourced_Vendor'
                           )),
   business_activity       VARCHAR(150) NOT NULL, -- RBI Para 51K(4)(f) granularity
  department_name         VARCHAR(120) NOT NULL,
   process_owner_name      VARCHAR(150) NOT NULL,
   process_owner_email     VARCHAR(180) NOT NULL, -- Default Dept Head for KNF Kickoff Link
   is_outsourced           BOOLEAN      NOT NULL DEFAULT FALSE,
   is_fraud_prone          BOOLEAN      NOT NULL DEFAULT FALSE,
   is_aml_relevant         BOOLEAN      NOT NULL DEFAULT FALSE,
   is_psl_relevant         BOOLEAN      NOT NULL DEFAULT FALSE,
   is_it_cyber_critical    BOOLEAN      NOT NULL DEFAULT FALSE,
   last_closed_audit_id    BIGINT       NULL,
   last_audit_date         DATE         NULL,
   next_audit_due_date     DATE         NULL,
   ceiling_status          VARCHAR(20)  NOT NULL DEFAULT 'NEVER_AUDITED' CHECK (ceiling_status IN (
                              'NEVER_AUDITED', 'GREEN', 'AMBER_WATCHLIST', 'RED_BREACH'
                           )),
   status                  VARCHAR(20)  NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','RETIRED','MERGED')),
   merged_into_entity_id   BIGINT       NULL REFERENCES auditable_entities(id),
   custom_fields_data      JSONB        NOT NULL DEFAULT '{}'::jsonb,
   created_by_user_id      BIGINT       NOT NULL REFERENCES users_and_roles(id),
   created_at_utc          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
   updated_at_utc          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
   CONSTRAINT chk_outsourced_types CHECK (
       entity_type NOT IN ('BC_Agent_Network', 'Outsourced_Vendor') OR is_outsourced = TRUE
   ),
   CONSTRAINT chk_no_self_parent CHECK (parent_entity_id IS NULL OR parent_entity_id <> id)
);
CREATE UNIQUE INDEX uq_ent_active_name_activity
   ON auditable_entities (LOWER(entity_name), LOWER(business_activity)) WHERE status = 'ACTIVE';
CREATE INDEX idx_ent_custom_gin ON auditable_entities USING GIN (custom_fields_data jsonb_path_ops);

-- 2. RBIA Methodology Versions & ACB Lock (MTH-YYYY-000000001) — Includes Strict 30/60/90 SLAs
CREATE TABLE rbia_methodology_versions (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id              CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('MTH'),
   version_number          VARCHAR(20)  NOT NULL,
   financial_year          VARCHAR(12)  NOT NULL,
   default_sla_high_days   SMALLINT     NOT NULL DEFAULT 30 CHECK (default_sla_high_days BETWEEN 7 AND 45),
   default_sla_med_days    SMALLINT     NOT NULL DEFAULT 60 CHECK (default_sla_med_days BETWEEN 30 AND 90),
   default_sla_low_days    SMALLINT     NOT NULL DEFAULT 90 CHECK (default_sla_low_days BETWEEN 45 AND 180),
   status                  VARCHAR(20)  NOT NULL DEFAULT 'DRAFT' CHECK (status IN (
                               'DRAFT', 'HIA_REVIEWED', 'ACB_LOCKED', 'ARCHIVED'
                           )),
   acb_resolution_no       VARCHAR(100) NULL,
   acb_approval_date       DATE         NULL,
   acb_minutes_file_url    TEXT         NULL,
   acb_minutes_sha256      CHAR(64)     NULL,
   locked_by_user_id       BIGINT       NULL REFERENCES users_and_roles(id),
   locked_at_utc           TIMESTAMPTZ  NULL,
   created_by_user_id      BIGINT       NOT NULL REFERENCES users_and_roles(id),
   created_at_utc          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
   CONSTRAINT chk_acb_lock_fields CHECK (
       status <> 'ACB_LOCKED' OR (
           acb_resolution_no IS NOT NULL AND acb_approval_date IS NOT NULL AND acb_minutes_sha256 IS NOT NULL
       )
   )
);

-- 3. Risk Assessment Parameters (PRM) & Pure-Numeric Lookup Thresholds (LKP)
CREATE TABLE risk_assessment_parameters (
   id                     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id              CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('PRM'),
   methodology_id          BIGINT       NOT NULL REFERENCES rbia_methodology_versions(id),
  rbi_param_no            SMALLINT     NULL CHECK (rbi_param_no BETWEEN 1 AND 9),
   is_rbi_mandatory        BOOLEAN      NOT NULL DEFAULT TRUE,
   parameter_name          VARCHAR(200) NOT NULL,
   axis_type               VARCHAR(15)  NOT NULL CHECK (axis_type IN ('INHERENT', 'CONTROL')),
   weightage_pct           NUMERIC(5,2) NULL CHECK (weightage_pct >= 0 AND weightage_pct <= 100),
   metric_type             VARCHAR(25)  NOT NULL CHECK (metric_type IN ('QUANTITATIVE_BAND', 'BINARY_CHECKLIST')),
  score_1_rule            TEXT         NOT NULL,
   score_2_rule            TEXT         NOT NULL,
   score_3_rule            TEXT         NOT NULL,
   binary_questions_json   JSONB        NULL,
   is_active               BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE lookup_thresholds (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id              CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('LKP'),
   methodology_id          BIGINT       NOT NULL REFERENCES rbia_methodology_versions(id),
   lookup_category         VARCHAR(30)  NOT NULL CHECK (lookup_category IN (
                               'INHERENT_AXIS_HML', 'CONTROL_AXIS_HML', 'AUDIT_REPORT_HML'
                           )),
   min_score               NUMERIC(6,2) NOT NULL,
   max_score               NUMERIC(6,2) NOT NULL,
   output_rating_code      CHAR(1)      NOT NULL CHECK (output_rating_code IN ('H', 'M', 'L')),
   output_label            VARCHAR(60)  NOT NULL,
   next_cycle_param1_score SMALLINT     NULL CHECK (next_cycle_param1_score IN (1, 2, 3)),
   CONSTRAINT chk_min_le_max CHECK (min_score <= max_score)
);

CREATE TABLE exposure_matrix_rules (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   methodology_id          BIGINT       NOT NULL REFERENCES rbia_methodology_versions(id),
   matrix_cell             CHAR(1)      NOT NULL CHECK (matrix_cell IN ('A','B','C','D','E','F','G','H','I')),
   inherent_rating         CHAR(1)      NOT NULL CHECK (inherent_rating IN ('H','M','L')),
   control_rating          CHAR(1)      NOT NULL CHECK (control_rating IN ('H','M','L')),
   composite_rating        VARCHAR(2)   NOT NULL CHECK (composite_rating IN ('EH','VH','H','M','L')),
   audit_frequency_months  SMALLINT     NOT NULL CHECK (audit_frequency_months IN (12, 24, 36)),
   testing_mandate         VARCHAR(30)  NOT NULL,
   UNIQUE (methodology_id, matrix_cell),
   UNIQUE (methodology_id, inherent_rating, control_rating)
);

-- 4. v2.0 HR / ACB KRA Consequence Penalty Bands & Per-Breach Deduction Weights
CREATE TABLE kra_penalty_bands (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   methodology_id          BIGINT       NOT NULL REFERENCES rbia_methodology_versions(id),
   min_kra_score           NUMERIC(5,2) NOT NULL CHECK (min_kra_score BETWEEN 0 AND 100),
   max_kra_score           NUMERIC(5,2) NOT NULL CHECK (max_kra_score BETWEEN 0 AND 100),
   appraisal_rating_cap    VARCHAR(80)  NOT NULL,
   bonus_deduction_pct     NUMERIC(5,2) NOT NULL CHECK (bonus_deduction_pct BETWEEN 0 AND 100),
   hold_malus_flag         BOOLEAN      NOT NULL DEFAULT FALSE,
   governance_escalation   VARCHAR(150) NOT NULL,
   CONSTRAINT chk_kra_band_order CHECK (min_kra_score <= max_kra_score)
);

CREATE TABLE kra_deduction_weights (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   methodology_id          BIGINT       NOT NULL REFERENCES rbia_methodology_versions(id),
   accountable_role        VARCHAR(25)  NOT NULL CHECK (accountable_role IN (
                               'AUDIT_SPOC', 'CONTROL_OWNER', 'RISK_OWNER',
                               'OBSERVATION_OWNER', 'ACTION_OWNER'
                           )),
   breach_code             VARCHAR(50)  NOT NULL,
   deduction_points        NUMERIC(5,2) NOT NULL CHECK (deduction_points > 0),
   safe_harbor_rule_desc   TEXT         NOT NULL,
   UNIQUE (methodology_id, accountable_role, breach_code)
);

-- 5. No-Code Custom Fields Configuration (CFD-YYYY-000000001)
CREATE TABLE custom_fields_config (
   id                          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id                  CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('CFD'),
   target_module              VARCHAR(10)  NOT NULL CHECK (target_module IN ('ENT','ERA','AUD','IND','OBS','ACT')),
   field_key                   VARCHAR(60)  NOT NULL,
   field_label                 VARCHAR(120) NOT NULL,
   field_type                  VARCHAR(25)  NOT NULL CHECK (field_type IN (
                                   'TEXT_SHORT', 'TEXT_LONG', 'NUMBER_DECIMAL', 'DATE',
                                   'DROPDOWN_SINGLE', 'MULTI_SELECT', 'BOOLEAN_TOGGLE',
                                   'EMAIL_ADDRESS', 'FILE_ATTACHMENT'
                               )),
   is_mandatory                BOOLEAN      NOT NULL DEFAULT FALSE,
   options_json                JSONB        NULL,
   validation_rules_json       JSONB        NULL,
   show_in_audit_report       BOOLEAN      NOT NULL DEFAULT FALSE,
   expose_to_dashboard_studio  BOOLEAN      NOT NULL DEFAULT FALSE,
   display_order               SMALLINT     NOT NULL DEFAULT 100,
   is_active                   BOOLEAN      NOT NULL DEFAULT TRUE,
   created_by_user_id          BIGINT       NOT NULL REFERENCES users_and_roles(id),
   created_at_utc              TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
   UNIQUE (target_module, field_key)
);
 
11.2 PostgreSQL Trigger: Hard Immutability Lock on ACB-Approved MTH & KRA
Listing 11.2 — Database Guard Preventing Silent Mutation of ACB-Locked Weights, SLAs & KRA Bands
CREATE OR REPLACE FUNCTION enforce_acb_methodology_lock()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
   v_status VARCHAR(20);
BEGIN
   SELECT status INTO v_status
   FROM rbia_methodology_versions
   WHERE id = COALESCE(NEW.methodology_id, OLD.methodology_id);

   IF v_status IN ('ACB_LOCKED', 'ARCHIVED') THEN
       RAISE EXCEPTION 'ACB_LOCK_VIOLATION: Cannot modify parameters, thresholds, SLAs, or HR KRA penalty rules on an ACB_LOCKED or ARCHIVED methodology. Clone to a new version instead.';
   END IF;
   RETURN NEW;
END;
$$;

CREATE TRIGGER trg_lock_prm_after_acb
   BEFORE INSERT OR UPDATE OR DELETE ON risk_assessment_parameters
   FOR EACH ROW EXECUTE FUNCTION enforce_acb_methodology_lock();

CREATE TRIGGER trg_lock_lkp_after_acb
   BEFORE INSERT OR UPDATE OR DELETE ON lookup_thresholds
   FOR EACH ROW EXECUTE FUNCTION enforce_acb_methodology_lock();

CREATE TRIGGER trg_lock_matrix_after_acb
   BEFORE INSERT OR UPDATE OR DELETE ON exposure_matrix_rules
   FOR EACH ROW EXECUTE FUNCTION enforce_acb_methodology_lock();

CREATE TRIGGER trg_lock_kra_bands_after_acb
   BEFORE INSERT OR UPDATE OR DELETE ON kra_penalty_bands
   FOR EACH ROW EXECUTE FUNCTION enforce_acb_methodology_lock();

CREATE TRIGGER trg_lock_kra_weights_after_acb
   BEFORE INSERT OR UPDATE OR DELETE ON kra_deduction_weights
   FOR EACH ROW EXECUTE FUNCTION enforce_acb_methodology_lock();
 
11.3 REST API Endpoint Registry & JSON Payloads
HTTP Method & Endpoint
Allowed Roles
Action & Validation Behavior
POST /api/v1/entities
HIA_CAE, Audit_Mgr
Creates ENT-YYYY-000000001; enforces domain whitelist on process_owner_email, outsourced auto-flag, and active custom_fields_config validation.
POST /api/v1/entities/bulk-import
HIA_CAE, Audit_Mgr
Dry-run validates XLSX/CSV rows; commits atomically only if 0 errors; logs bulk CREATE in LOG.
PATCH /api/v1/entities/{id}/retire
HIA_CAE
Soft-retires or merges ENT with mandatory reason; never physically deletes rows.
POST /api/v1/methodologies
HIA_CAE
Initializes new DRAFT MTH version (blank weights, default 30/60/90 SLAs & KRA bands) or clones a locked version.
POST /api/v1/methodologies/{id}/load-benchmark
HIA_CAE
Populates SFB Industry Benchmark weights (Inherent 35/25/15/15/10%, Control 35/30/20/15%) while status = DRAFT.
PUT /api/v1/methodologies/{id}/weights
HIA_CAE
Updates parameter weights; returns live Inherent/Control sums and remaining %.
PUT /api/v1/methodologies/{id}/sla-and-kra
HIA_CAE
Configures 30/60/90 SLA defaults, kra_penalty_bands, and 5-role kra_deduction_weights while DRAFT.
POST /api/v1/methodologies/{id}/acb-lock
HIA_CAE
Validates Both Axes = 100.00%, non-overlapping LKP/KRA bands, Resolution Ref & signed Minutes PDF SHA-256; permanently locks MTH.
POST /api/v1/custom-fields
HIA_CAE, Sys_Admin
Creates new CFD-YYYY-000000001 custom field for ENT/ERA/AUD/IND/OBS/ACT; immediately rendered by frontend.
 
Listing 11.3 — Sample JSON Payload: ACB Methodology Lock with 30/60/90 SLAs & KRA Bands
// REQUEST: POST /api/v1/methodologies/MTH-2026-000000001/acb-lock
{
 "acb_resolution_no": "ACB/2026-27/Q1/RES-04",
 "acb_approval_date": "2026-04-18",
 "acb_minutes_file_url": "s3://sfb-audit-vault/governance/ACB_Minutes_FY26_27.pdf",
 "acb_minutes_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
}

// RESPONSE: 200 OK
{
 "display_id": "MTH-2026-000000001",
 "version_number": "v1.0",
 "financial_year": "FY 2026-27",
 "status": "ACB_LOCKED",
 "inherent_weight_sum": 100.00,
 "control_weight_sum": 100.00,
 "locked_sla_days": { "H": 30, "M": 60, "L": 90 },
 "kra_penalty_bands_locked": 4,
 "locked_at_utc": "2026-04-18T11:30:00Z",
 "audit_log_id": "LOG-2026-000000412"
}
 

Chapter 12: Volume 2 QA & UAT Acceptance Test Suite
CHAPTER 12 OBJECTIVES
Sprint 2 Exit Gate (v2.0): Validate Day-1 Blank-Slate, Activity-Level ENT, 100% Weightage Validation, Strict 30/60/90 SLA Lock, HR KRA Penalty Band Immutability, and Custom Fields.
Zero-Defect Governance: Confirm that no user—including Sys_Admin or HIA—can silently alter ACB-locked weights, SLAs, or HR penalty bands once locked.
 
12.1 Staging Preconditions & Test Data Setup
Start with a clean Day-1 database containing Volume 1 (v2.0) and Volume 2 (v2.0) migrations deployed. Verify that auditable_entities (ENT) has 0 rows, rbia_methodology_versions (MTH) has 0 rows, and test accounts exist for HIA_CAE, Audit_Manager, Auditor, ACB_Board_ReadOnly, and Sys_Admin.
12.2 Formal QA/UAT Acceptance Test Matrix (25 Test Cases)
Test ID
Module
Test Scenario & Input Action
Expected System Result (Pass Criteria)
UAT-V2-01
Day-1 Blank Slate
Inspect ENT, CAU, RSK, CTR tables immediately after clean installation.
All four master tables contain exactly 0 sample rows (zero vendor clutter).
UAT-V2-02
ENT Creation
Create ENT 'IT Change Management' under HO_Department with Dept Head email.
Saves cleanly with display_id = 'ENT-2026-000000001'; CREATE logged in LOG.
UAT-V2-03
Activity Granularity
Create Parent Branch 'Andheri East' + 3 Child Activities (Micro-credit, MSME, Deposits).
All 3 child ENT records link via parent_entity_id and receive independent IDs.
UAT-V2-04
Self-Parent Guard
Attempt to set ENT.parent_entity_id = ENT.id via API.
PostgreSQL CHECK constraint rejects with HTTP 400.
UAT-V2-05
Outsourced Auto-Lock
Create ENT with entity_type = 'BC_Agent_Network' and is_outsourced = FALSE.
UI/Backend enforces is_outsourced = TRUE automatically per Para 51J(1).
UAT-V2-06
Duplicate Guard
Attempt to create second ACTIVE ENT with same name & business_activity.
Unique partial index blocks save with HTTP 409 Conflict.
UAT-V2-07
36-Month Ceiling
Seed ENT with last_audit_date = 31 months ago; run nightly ceiling job.
ceiling_status updates to 'AMBER_WATCHLIST' (30–35.9m).
UAT-V2-08
36-Month Breach
Seed ENT with last_audit_date = 37 months ago; run nightly ceiling job.
ceiling_status updates to 'RED_BREACH' and flags alert for ACB Portal Tab 2.
UAT-V2-09
Bulk XLSX Import
Upload 50-row ENT sheet with 2 invalid email domains.
Dry-run flags exact 2 invalid rows; commits 0 rows until corrected (atomic).
UAT-V2-10
Soft-Retire Only
Attempt HTTP DELETE on ENT-2026-000000001; then use /retire endpoint.
Hard DELETE returns HTTP 405; /retire sets status='RETIRED' and logs SOFT_DELETE.
UAT-V2-11
Blank Weights Start
HIA creates new MTH-2026-000000001 for FY 2026–27.
All 9 RBI Para 22 params load blank; SLAs default to 30/60/90 days.
UAT-V2-12
Benchmark Loader
HIA clicks [ Load SFB Industry Benchmark ] on DRAFT MTH.
Inherent loads 35/25/15/15/10% (=100%); Control loads 35/30/20/15% (=100%).
UAT-V2-13
100% Sum Gate
Edit Inherent weights to total 95.00% and attempt Submit for ACB Approval.
UI disables Submit; API rejects with HTTP 422 WEIGHT_SUM_NOT_100.
UAT-V2-14
RBI Mandatory Guard
Attempt to delete RBI Param (1) from PRM table.
Blocked: is_rbi_mandatory = TRUE parameters cannot be deleted.
UAT-V2-15
KRA Band Validation
Configure overlapping kra_penalty_bands (e.g., 60–80 and 75–100) and submit.
API rejects with HTTP 422 OVERLAPPING_KRA_BANDS until clean 0–39/40–59/60–79/80–100.
UAT-V2-16
ACB Lock Preconditions
Attempt to click ACB Lock without uploading signed ACB Minutes PDF.
Blocked with HTTP 400: Resolution No., Date, and Minutes SHA-256 are mandatory.
UAT-V2-17
ACB Lock Success
Provide Resolution No., Approval Date, and PDF; click ACB Lock.
MTH status becomes ACB_LOCKED; 30/60/90 SLAs & 4 KRA bands locked; LOCK logged.
UAT-V2-18
DB Immutability Lock
Attempt SQL UPDATE on PRM weightage_pct or kra_penalty_bands for locked MTH.
PostgreSQL trigger aborts with ACB_LOCK_VIOLATION exception.
UAT-V2-19
KRA Weights Lock
Attempt SQL UPDATE on kra_deduction_weights (e.g., changing -20 to -5) post-lock.
PostgreSQL trg_lock_kra_weights_after_acb aborts with ACB_LOCK_VIOLATION.
UAT-V2-20
Version Cloning
HIA clicks [ Clone to New Version ] for FY 2027–28.
Creates MTH-2027-000000001 (v2.0 DRAFT) copying weights, SLAs & KRA bands cleanly.
UAT-V2-21
RBAC Isolation
Auditor or Sys_Admin attempts POST /api/v1/methodologies/{id}/acb-lock.
API returns HTTP 403 FORBIDDEN (strictly HIA_CAE only).
UAT-V2-22
Custom Field Create
HIA adds DROPDOWN_SINGLE field 'banking_zone' (Mandatory) to ENT.
CFD-2026-000000001 created; ENT Create form immediately renders dropdown.
UAT-V2-23
Custom Validation
Attempt to save new ENT leaving mandatory 'banking_zone' blank.
Backend rejects with HTTP 400 mentioning missing custom field 'banking_zone'.
UAT-V2-24
Custom Field Retire
Soft-retire 'banking_zone' after 5 ENT records use it.
Hidden on new ENT forms; existing 5 ENT records retain historical 'West' value.
UAT-V2-25
HIA Override Audit
HIA triggers Exception Override with <50 char reason, then valid 60 char reason.
Short reason rejected (HTTP 400); valid reason succeeds and logs OVERRIDE in LOG.
 
12.3 Volume 2 Engineering Sign-Off Checklist
Sign-Off Gate
Owner
Verification Criteria
Status
1. Audit Universe & Granularity Gate
Head of Internal Audit (HIA)
Day-1 Blank Slate, Para 51K(4)(f) parent-child activities & Para 51J(1)/(3) flags verified.
[  ] Pending
2. ACB Lock, 30/60/90 & KRA Gate
HIA, HR & Lead Architect
100.00% dual-axis validation, 30/60/90 SLAs, KRA penalty bands & DB lock triggers verified.
[  ] Pending
3. No-Code Custom Fields Gate
Full-Stack Engineering Lead
All 9 field types, JSONB GIN indexing, validation & soft-retire verified.
[  ] Pending
4. Volume 2 UAT Gate
QA Lead
All 25 UAT-V2 test cases passed with zero Sev-1/Sev-2 defects.
[  ] Pending
 
Chapter 13: Objective Inherent Risk Assessment Engine (RBI Para 22)
CHAPTER 13 OBJECTIVES
Zero-Debate Raw Scoring: Replace subjective '1/2/3' dropdowns with hard MIS quantitative bands and 3-question binary Yes/No fact checklists.
Raw-Fact Verification: Allow Business/IT Heads to confirm raw input metrics via Scoped Magic Link while keeping the formula-driven rating strictly locked.
Mathematical Precision: Compute exact decimal Inherent Risk Scores (1.00–3.00) mapped through the ACB-locked Lookup Table to L, M, or H.
 
13.1 Eliminating Debate: Hard Quantitative Bands & Binary Checklists
When an Internal Audit team tells a Business Head or CIO that their department has 'High Inherent Risk', the immediate challenge is always: 'Why is our Volume & Complexity scored 3 instead of 2?' If the auditor selected '3' from a free dropdown based on intuition, the meeting degenerates into an argument over opinion.
This platform eliminates that debate completely by prohibiting manual 1/2/3 dropdown selection on Entity Risk Assessments (ERA-YYYY-000000001). Instead, every parameter in entity_parameter_scores (EPS-YYYY-000000001) operates in one of two objective input modes configured under the ACB-locked Methodology (MTH):
• Mode A — Quantitative Band Auto-Scoring: The auditor enters (or pulls via MIS extract) the raw verifiable number (e.g., 450 production changes/year, Rs. 82 Cr branch business, 18% budget variance). The backend evaluates the raw number against the ACB-locked bracket and outputs 1, 2, or 3 automatically.
• Mode B — Binary Yes/No Fact Checklist: For qualitative parameters (such as Proposed Business Changes or Industry Trends), the screen displays 3 objective Yes/No fact questions. The backend counts total 'Yes' answers: 0 Yes = Score 1 (Low), 1 Yes = Score 2 (Medium), and >= 2 Yes = Score 3 (High).
13.2 Complete 1/2/3 Rubrics for All 5 Inherent Risk Parameters
Developers must seed these exact debate-proof scoring rubrics into risk_assessment_parameters (PRM) as the default SFB Industry Benchmark template (fully editable by the HIA prior to ACB Lock in Volume 2):
Para 22 # & Weight
Parameter Name & Mode
Hard Fact Source / Questions
Score 1 (Low)
Score 2 (Medium)
Score 3 (High)
Param (8)
35.00%
Volume & Complexity
[IT / Tech Entities]
(Quantitative Band)
Annual production changes + Core system touchpoints (ITSM Log)
< 50 changes/yr AND zero CBS/UPI/BC touch
50–200 changes/yr OR internal middleware only
> 200 changes/yr OR touches CBS / UPI / ATM / BC App
Param (8)
35.00%
Volume & Complexity
[SFB Branches]
(Quantitative Band)
Total Deposits + Advances (INR Cr) & daily txn count (CBS MIS)
< Rs. 25 Cr AND < 300 txns/day
Rs. 25–75 Cr OR 300–800 txns/day
> Rs. 75 Cr OR > 800 txns/day
Param (2)
25.00%
Proposed Changes in Business Lines / Focus
(Binary Checklist)
Q1: New product/loan scheme in last 12m?
Q2: New IT app, API, or BC/vendor onboarded?
Q3: Major SOP/circular revised due to RBI mandate?
0 'Yes' answers
1 'Yes' answer
2 or 3 'Yes' answers
Param (6)
15.00%
Industry Trends & Environmental Factors
(Binary Checklist)
Q1: Active RBI/CERT-In fraud or cyber advisory?
Q2: Regional microfinance/sector delinquency stress?
Q3: Explicit RBI supervisory thematic focus?
0 'Yes' answers
1 'Yes' answer
2 or 3 'Yes' answers
Param (3)
15.00%
Significant Change in Management / Key Staff
(Quantitative Band)
HR attrition & key role rotation log (last 12 months)
0 leadership turnover & < 10% team attrition
Key specialist/deputy exit OR 10%–20% attrition
Dept/Branch Head changed OR > 20% key staff attrition
Param (9)
10.00%
Substantial Variations from Budget
(Quantitative Band)
Actual vs. Approved Budget % variance (Finance MIS)
<= 10.00% variance
> 10.00% to 25.00% variance
> 25.00% variance (overrun or abnormal spike)
 
13.3 Mandatory MIS Evidence Attachment & Auditee Raw-Fact Verification
To make every Entity Risk Assessment 100% defensible during RBI inspections and Management discussions:
• Mandatory Source Evidence Link: The UI prevents saving an EPS row unless an MIS extract, HR attrition report, ITSM change export, or Finance variance sheet is attached (stored in the S3 Vault with SHA-256 hash) or linked to an internal system query.
• Optional Auditee Raw-Fact Confirmation (Magic Link): Before locking ERA-YYYY-000000001, the Auditor can click [ Send Fact Check to Process Owner ]. Using Volume 1's Scoped Magic Link + OTP, the Business/IT Head views ONLY the raw factual inputs (e.g., 'Total Production Changes = 450; 2 Senior DevOps exits; Budget Variance = 4.2%') and clicks [ Confirm Raw Facts ] or [ Flag Discrepancy with Proof ]. They never see or edit the weights or rating—once the raw number is agreed, nobody can debate the math.
13.4 Worked Numeric Walkthrough: IT Change Management (ENT-2026-000000012)
Below is the exact reference calculation that QA engineers and developers must reproduce for ENT-2026-000000012 (IT Change Management):
Para 22 #
Inherent Risk Parameter
Verified SFB Fact (Raw Input)
Auto-Score (1–3)
ACB Weight
Weighted Score
(8)
Volume & complexity of activities
450 prod changes/yr touching CBS, UPI/IMPS & BC mobile apps
3 (High)
35.00%
3 x 0.35 = 1.05
(2)
Proposed changes in business lines / focus
Q1=Yes (Digital Micro-Loan), Q2=Yes (Video-KYC API), Q3=No → 2 Yes
3 (High)
25.00%
3 x 0.25 = 0.75
(6)
Industry trends & environmental factors
Q1=Yes (Zero-day advisories), Q2=No, Q3=Yes (RBI IT outage scrutiny) → 2 Yes
3 (High)
15.00%
3 x 0.15 = 0.45
(3)
Significant change in management / key staff
Stable Head of IT Infra; 2 senior DevOps/Release engineers left in 6m
2 (Medium)
15.00%
2 x 0.15 = 0.30
(9)
Substantial performance variations from budget
IT Change/Project capex variance is 4.2% (<= 10%)
1 (Low)
10.00%
1 x 0.10 = 0.10
TOTAL
WEIGHTED INHERENT BUSINESS RISK SCORE
Lookup Table (2.34 – 3.00) → HIGH (H) INHERENT RISK
—
100.00%
2.65 / 3.00
 

Chapter 14: Objective Control Risk Assessment & Day-1 Unaudited Defaults
CHAPTER 14 OBJECTIVES
Control Risk Directionality: Enforce unambiguous scoring semantics: Score 1 = Strong Controls (Low Control Risk); Score 3 = Weak/Failed Controls (High Control Risk).
Closed-Loop Auto-Feeding: Automatically populate Param (1) from prior closed Audit Reports (AUD) and Param (7) from live elapsed months since last audit.
Day-1 Unaudited Guardrail: Prevent untested Day-1 entities from ever being falsely rated Low Control Risk by defaulting Params (1) and (7) to Score 3.
 
14.1 Control Risk Directionality & Closed-Loop Integration
In RBI RBIA methodology, Control Risk measures the risk that internal controls fail to prevent or detect errors, fraud, or regulatory breaches. Therefore, a HIGHER Control Risk Score means WEAKER controls: Score 1 = Strong, effective controls (Low Control Risk); Score 2 = Moderate controls with partial gaps (Medium Control Risk); Score 3 = Weak/failed controls or overdue regulatory gaps (High Control Risk).
Crucially, once an entity completes its first audit inside this software, Control Risk becomes self-updating: locking an Audit Report (AUD-YYYY-000000001) in Volume 6 automatically writes its 100-Point Control Health Score, Overall H/M/L Rating, open/repeat OBS counts (tracked against our strict 30/60/90 SLAs), and CHK failure rate straight into Param (1) for the next risk assessment cycle.
14.2 Complete 1/2/3 Rubrics for All 4 Control Risk Parameters
Aligned strictly with our 3-Level (H / M / L) severity standard and 30/60/90 SLA policy, the 4 Control Risk parameters are scored using the following objective criteria:
Para 22 # & Weight
Parameter Name
Hard System Metric / Fact Source
Score 1 (Low Control Risk)
Score 2 (Medium Control Risk)
Score 3 (High Control Risk)
Param (1)
35.00%
Previous internal audit reports & compliance
Auto-pulled from prior closed AUD Rating (H/M/L), open High OBS, repeat OBS & CHK failure %
Prior AUD = L (Satisfactory); 0 open High OBS; 0 repeat OBS; < 5% CHK failure
Prior AUD = M (Needs Improvement); 1–2 open High OBS (within 30d SLA); 5%–15% CHK failure
Prior AUD = H (Unsatisfactory) OR >= 3 open High OBS OR any overdue High (>30d) OR repeat OBS OR > 15% CHK failure
Param (4)
30.00%
Results of latest regulatory examination report
Open RBI supervisory observations (AFI / RBS / SSM) & compliance due dates
0 open RBI supervisory observations for this entity/activity
1–2 minor/procedural RBI observations within due date
>= 1 major/KYC/cyber RBI finding OR any overdue RBI actionable
Param (5)
20.00%
Reports of external auditors
Open Statutory, Concurrent, or IS/Cyber Audit observations
0 open High-severity external/concurrent findings
1–2 Medium findings within target closure date
>= 1 High-severity finding OR overdue concurrent/IS audit issue
Param (7)
15.00%
Time elapsed since last audit
Auto-calculated: MONTHS_BETWEEN(TODAY, last_audit_date)
<= 12 months since last closed audit
> 12 to 24 months since last closed audit
> 24 months since last closed audit OR Never Audited
 
14.3 Day-1 Unaudited Default Rule (Score 3 Guardrail)
MANDATORY CODER RULE: DAY-1 UNAUDITED CONTROL RISK DEFAULT
The Greenfield Trap: On Day 1 (when ENT-2026-000000012 has no prior AUD record in the database), counting '0 open OBS' would falsely assign Param (1) = Score 1 (Strong Controls)—causing an untested, high-risk system to be misclassified as Low Control Risk.
Hard System Guardrail: IF entity.last_closed_audit_id IS NULL AND entity.last_audit_date IS NULL THEN automatically set Param (1) = 3 and Param (7) = 3 with system badge 'UNVERIFIED CONTROL ENVIRONMENT (DAY-1 DEFAULT)'.
Documented Override Exception: Only if the HIA uploads a verified prior External/Concurrent Audit Report or pre-go-live historical Internal Audit Report PDF (with SHA-256 hash) can Param (1) or Param (7) be scored below 3 on Day 1—logged as an audited migration input in LOG.
 
14.4 Worked Numeric Walkthrough & Day-1 Baseline Comparison
Scenario A — Steady-State Cycle for IT Change Management (ENT-2026-000000012):
Para 22 #
Control Risk Parameter
Verified SFB Fact (Raw Input)
Auto-Score (1–3)
ACB Weight
Weighted Score
(1)
Previous internal audit reports & compliance
Prior AUD = M; 1 open High OBS (within 30d SLA), 0 repeats, 8% CHK fail
2 (Medium)
35.00%
2 x 0.35 = 0.70
(4)
Results of latest regulatory examination report
1 major IT Change Management finding in latest RBI AFI/SSM
3 (High)
30.00%
3 x 0.30 = 0.90
(5)
Reports of external auditors
0 open High-severity external/IS audit findings
1 (Low)
20.00%
1 x 0.20 = 0.20
(7)
Time elapsed since last audit
Last closed AUD was 15 months ago (>12 to 24m)
2 (Medium)
15.00%
2 x 0.15 = 0.30
TOTAL
WEIGHTED CONTROL RISK SCORE (STEADY-STATE)
Lookup Table (1.67 – 2.33) → MEDIUM (M) CONTROL RISK
—
100.00%
2.10 / 3.00
 
Scenario B — Day-1 Never-Audited Baseline Comparison: If IT Change Management had never been audited before on Day 1 (same RBI AFI finding and 0 external findings), the Day-1 Default Rule sets Param (1) = 3 (1.05) and Param (7) = 3 (0.45), pushing Total Control Risk to 1.05 + 0.90 + 0.20 + 0.45 = 2.60 / 3.00 → HIGH (H) Control Risk. Intersecting H Inherent (2.65) x H Control (2.60) automatically places it in Cell C (Extremely High Risk — Mandatory 100% Transaction Testing) for its baseline audit.

Chapter 15: Risk Exposure Matrix (Cells A–I) & Dynamic Risk Trends
CHAPTER 15 OBJECTIVES
Matrix Intersection (Cells A–I): Intersect Inherent Risk (Y-Axis: L/M/H) with Control Risk (X-Axis: L/M/H) to assign each entity its Composite Risk Rating (EH, VH, H, M, L).
Dynamic Risk Trends (Para 51K(4)(iii)(e)): Compute year-over-year directional trends from exact decimals and auto-escalate Cell B/F entities with Increasing trends to Cell C urgency.
Mid-Year Re-Assessment Agility: Support event-driven re-assessments (new products, leadership exits, supervisory alerts) that dynamically update the live Annual Audit Plan.
 
15.1 3x3 Risk Exposure Matrix Intersection & 5-Tier Composite Rating
Every finalized Entity Risk Assessment (ERA-YYYY-000000001) intersects its Inherent Risk Rating (L/M/H) against its Control Risk Rating (L/M/H) using the ACB-locked exposure_matrix_rules table from Volume 2. Note the visual color-coding required on both the ERA screen and ACB Portal Tab 3:
Inherent Risk (Y) \ Control Risk (X)
Low Control Risk (1.00–1.66)
Medium Control Risk (1.67–2.33)
High Control Risk (2.34–3.00)
High Inherent Risk
(2.34 – 3.00)
Cell A — High Risk (H)
[Orange] • Every 12 Months
Comprehensive sample testing
Cell B — Very High Risk (VH)
[Pink] • Every 12 Months
Escalate to Cell C if Trend Increasing
Cell C — Extremely High (EH)
[Red] • Every 12 Months (Priority 1)
Mandatory 100% Testing (Para 18(3))
Medium Inherent Risk
(1.67 – 2.33)
Cell D — Medium Risk (M)
[Light Yellow] • Every 24 Months
Periodic sample testing
Cell E — High Risk (H)
[Orange] • Every 12 Months
Standard high-risk sample testing
Cell F — Very High Risk (VH)
[Pink] • Every 12 Months
Escalate to Cell C if Trend Increasing
Low Inherent Risk
(1.00 – 1.66)
Cell G — Low Risk (L)
[Green] • Every 36 Months (Cap)
Selective + Surprise Checks
Cell H — Medium Risk (M)
[Light Yellow] • Every 24 Months
Periodic sample testing
Cell I — High Risk (H)
[Orange] • Every 12 Months
Control-remediation focused testing
 
15.2 Dynamic Risk Trend Engine & Cell B/F Escalation (Para 51K(4)(iii)(e))
Storing exact decimals (e.g., 2.65 and 2.10) instead of only letters enables automated, debate-proof Dynamic Risk Trend tracking across assessment cycles. Whenever a new ERA is computed for an entity that has a prior finalized ERA, the backend computes separate deltas for both axes:
• Inherent Trend Delta: delta_inh = current_inherent_score - prior_inherent_score. If delta_inh >= +0.15 → INCREASING; if delta_inh <= -0.15 → DECREASING; otherwise → STABLE. (Tolerance band 0.15 is ACB-configurable; first-ever assessment sets BASELINE_NEW.)
• Control Trend Delta: delta_ctrl = current_control_score - prior_control_score. Same +/- 0.15 threshold rules apply (higher numeric score = deteriorating controls = INCREASING risk trend).
• Mandatory Para 51K(4)(iii)(e) Escalation Trigger: IF exposure_matrix_cell IN ('B', 'F') AND (inherent_trend = 'INCREASING' OR control_trend = 'INCREASING') THEN set escalated_to_cell_c = TRUE, effective_priority_tier = 'TIER_1', and testing_mandate = 'MANDATORY_100_PCT'. On ACB Portal Tab 3, these entities display an upward arrow badge (e.g., '2 Increasing ↗').
15.3 Activity-Level Matrices & Bottom-Up Micro Roll-Up Indicator
In compliance with RBI Paragraph 51K(4)(iii)(f), every child business activity inside auditable_entities (e.g., Andheri East Branch – Micro-credit vs. Andheri East Branch – Deposits) generates its own independent ERA and Risk Exposure Matrix placement. Additionally, once an entity has completed micro-level audits (Volume 5), the ERA header displays a read-only Bottom-Up Micro Roll-Up Indicator showing the highest Residual Risk Score (1–9) and open High OBS count across linked RSK items—giving the HIA an instant cross-check between top-down Paragraph 22 scoring and bottom-up fieldwork reality.
15.4 Event-Driven Mid-Year Re-Assessment Triggers
RBI Paragraph 51K(4)(i) requires both periodic (annual) and event-driven risk re-assessments. The ERA module supports five standardized assessment_trigger values: ANNUAL_CYCLE, NEW_PRODUCT_LAUNCH, MANAGEMENT_CHANGE, SUPERVISORY_EVENT (e.g., RBI inspection flash finding), and FRAUD_OR_CYBER_INCIDENT. Finalizing an event-driven ERA mid-year automatically checks if the entity moved into Cell C or rising Cell B/F; if so, the system prompts the HIA with a one-click [ Add Urgent Audit to Active Annual Plan (PLN) ] action.

Chapter 16: Risk-Driven Annual Audit Plan (PLN) & 12/24/36 Auto-Scheduler
CHAPTER 16 OBJECTIVES
Automated Plan Generation: Convert finalized Entity Risk Assessments (ERA) into a draft Annual Audit Plan (PLN-YYYY-000000001) using the Board's 12/24/36-Month policy.
Zero 36-Month Breaches: Automatically force-include any Low-Risk (Cell G) or Medium-Risk (Cell D/H) entity whose next_audit_due_date falls within the target Financial Year.
Capacity & ACB Governance: Balance Q1–Q4 budgeted hours against available in-house/specialist headcount and enforce ACB Plan Lock with strict deferral tracking.
 
16.1 12 / 24 / 36 Months Scheduling Algorithm & 36-Month Hard Ceiling
When the HIA clicks [ Generate Draft Annual Audit Plan ] for a target Financial Year (e.g., FY 2026–27: April 1, 2026 to March 31, 2027), the Auto-Scheduler executes this deterministic algorithm across all ACTIVE entities in ENT:
Step
Scheduling Rule Executed by Backend
Resulting Action in audit_plan_items (PLI)
Step 1
Fetch Latest Finalized ERA for each ACTIVE ENT (block generation if any active ENT lacks a current ERA, displaying missing-entity list).
Retrieves exposure_matrix_cell (A–I), escalated_to_cell_c flag, and Board audit_frequency_months (12 / 24 / 36).
Step 2
Compute next_audit_due_date = COALESCE(last_audit_date + INTERVAL '1 month' * audit_frequency_months, fy_start_date).
Never-audited entities default to immediate due date (fy_start_date).
Step 3
Enforce RBI Para 51J(3) 36-Month Hard Ceiling: hard_cap_date = last_audit_date + INTERVAL '36 months'.
effective_due_date = LEAST(next_audit_due_date, hard_cap_date). Guarantees zero entities ever exceed 36 months.
Step 4
Inclusion Filter: IF effective_due_date <= fy_end_date OR escalated_to_cell_c = TRUE → INCLUDE in PLN.
Creates PLI-YYYY-000000001 linked to PLN, ENT, and ERA.
Step 5
Cell G Surprise Check Selection (Para 18(3)): For Low-Risk entities not due this FY, allow HIA to flag configurable % (e.g., 10%–15%) for random Surprise Checks.
Creates PLI with surprise_check_flag = TRUE and planned_quarter assigned.
 
16.2 Tier 1 / Tier 2 / Tier 3 Sequencing & Tie-Breaker Rules
Because Cells C, B, F, A, E, and I all fall into the 12-Month bucket, a bank may have 30+ entities requiring annual audits. The scheduler automatically sorts them into three Priority Tiers across Q1 through Q4:
• Tier 1 (Q1 – Q2 Priority): All Cell C (Extremely High) entities + Cell B/F (Very High) entities with Increasing Risk Trends + any entity within 6 months of breaching the 36-month ceiling.
• Tier 2 (Q2 – Q3 Priority): Cell B and Cell F (Very High) entities with Stable or Decreasing Risk Trends + Mandatory Outsourced/BC Network audits.
• Tier 3 (Q3 – Q4 Priority): Cell A, E, I (High Risk) entities + due Cell D/H (24-month) and Cell G (36-month) entities + random Surprise Checks.
• Deterministic Tie-Breaker Within Same Tier: Sort descending by (1) exact inherent_numeric_score + control_numeric_score sum, (2) months_elapsed since last audit descending, and (3) prior open High OBS count descending.
16.3 Mandatory Coverage Gates (Outsourced BCs, Cell C 100%, Surprise Checks)
Before the HIA can submit PLN-YYYY-000000001 to the Audit Committee of the Board, a Pre-Submission Compliance Gate verifies four regulatory assertions and displays a green/red checklist:
• Gate 1 — Zero 36-Month Ceiling Breaches (Para 51J(3)): Confirms 100% of entities crossing 36 months during the FY are included in PLI.
• Gate 2 — 100% Cell C & Rising B/F Testing Mandate (Para 18(3)): Confirms every Tier 1 Cell C and escalated B/F plan item has testing_mandate = 'MANDATORY_100_PCT'.
• Gate 3 — Outsourced & BC Coverage (Para 51J(1)): Verifies all due is_outsourced = TRUE entities (BC networks and critical vendors) are scheduled.
• Gate 4 — Thematic SFB Coverage (Para 51K(3)(ii)): Confirms planned audits span IT/Cyber, KYC/AML, PSL, and Fraud-Prone supervisory categories.
16.4 Audit Resource Capacity Budgeting & Specialist Allocation (Para 51K(8))
To satisfy RBI Paragraph 51K(8), each Plan Item (PLI) captures budgeted_hours, assigned_lead_id, and required_skill_tag (Core_Banking, IT_Cyber, Credit_MFI, Treasury, Compliance_KYC). At the top of the PLN screen, a live Capacity Utilization Meter compares Total Budgeted Plan Hours against Total Available Team Hours (calculated from active In-House Auditors, External IT/Cyber Specialists, and Retired Bank Staff in users_and_roles). If budgeted hours exceed 95% of capacity, the UI displays an Amber Over-Allocation warning prompting the HIA to request additional specialist hours from the ACB.
16.5 Annual Audit Plan State Machine & Mid-Year Deferral Governance
Like Methodology (MTH), the Annual Audit Plan follows a strict governance workflow: DRAFT → HIA_SUBMITTED → ACB_APPROVED (requiring acb_approval_date, acb_resolution_ref, and signed ACB Minutes PDF). Once ACB_APPROVED:
• Audits Launch Directly from PLI (Triggering Dept Head Kickoff in Volume 5 v2.0): Clicking [ Launch Audit ] on any PLI creates AUD-YYYY-000000001, moves PLI.execution_status from PLANNED → IN_PROGRESS, and immediately prepares the Department Head Kickoff Nomination Link (KNF-YYYY-000000001) addressed to ENT.process_owner_email.
• Strict Deferral Governance: Moving a planned audit to DEFERRED requires HIA approval, a mandatory deferral reason, and is hard-blocked if deferral would cause the entity to breach the 36-month regulatory ceiling. All deferred items appear visibly in the Q1–Q4 Plan vs. Actual chart on ACB Portal Tab 2.

Chapter 17: Volume 3 PostgreSQL Database Schema & REST API Contracts
CHAPTER 17 OBJECTIVES
Normalized Macro Schema: Deliver PostgreSQL DDL for ERA, EPS, PLN, and PLI tables using universal CHAR(18) display IDs and strict foreign-key lineage.
Pure-Numeric Calculation Function: Provide the PostgreSQL stored function that computes axis decimals, looks up L/M/H and Cell A–I, and triggers Para 51K(4)(iii)(e) trend escalation.
Integration-Ready REST APIs: Document exact endpoints and JSON payloads for scoring, raw-fact confirmation, and automated Annual Plan generation.
 
17.1 PostgreSQL DDL: ERA, EPS, PLN & PLI Tables
Listing 17.1 — PostgreSQL DDL for Entity Risk Assessments (ERA/EPS) & Annual Audit Plans (PLN/PLI)
-- 1. Entity Risk Assessments (ERA-YYYY-000000001)
CREATE TABLE entity_risk_assessments (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id              CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('ERA'),
   entity_id               BIGINT       NOT NULL REFERENCES auditable_entities(id),
   methodology_id          BIGINT       NOT NULL REFERENCES rbia_methodology_versions(id),
   prior_era_id            BIGINT       NULL REFERENCES entity_risk_assessments(id),
   assessment_cycle       VARCHAR(20)  NOT NULL, -- e.g., 'FY 2026-27'
   assessment_trigger      VARCHAR(30)  NOT NULL CHECK (assessment_trigger IN (
                               'ANNUAL_CYCLE', 'NEW_PRODUCT_LAUNCH', 'MANAGEMENT_CHANGE',
                               'SUPERVISORY_EVENT', 'FRAUD_OR_CYBER_INCIDENT'
                           )),
   is_day1_unaudited       BOOLEAN      NOT NULL DEFAULT FALSE,
   inherent_numeric_score  NUMERIC(4,2) NULL CHECK (inherent_numeric_score BETWEEN 1.00 AND 3.00),
   inherent_rating         CHAR(1)      NULL CHECK (inherent_rating IN ('H','M','L')),
   inherent_trend          VARCHAR(15)  NOT NULL DEFAULT 'BASELINE_NEW' CHECK (inherent_trend IN (
                               'BASELINE_NEW', 'INCREASING', 'STABLE', 'DECREASING'
                           )),
   control_numeric_score   NUMERIC(4,2) NULL CHECK (control_numeric_score BETWEEN 1.00 AND 3.00),
   control_rating          CHAR(1)      NULL CHECK (control_rating IN ('H','M','L')),
   control_trend           VARCHAR(15)  NOT NULL DEFAULT 'BASELINE_NEW' CHECK (control_trend IN (
                               'BASELINE_NEW', 'INCREASING', 'STABLE', 'DECREASING'
                           )),
   exposure_matrix_cell    CHAR(1)      NULL CHECK (exposure_matrix_cell IN ('A','B','C','D','E','F','G','H','I')),
   composite_rating        VARCHAR(2)   NULL CHECK (composite_rating IN ('EH','VH','H','M','L')),
   escalated_to_cell_c     BOOLEAN      NOT NULL DEFAULT FALSE, -- Para 51K(4)(iii)(e)
   hia_override_applied   BOOLEAN      NOT NULL DEFAULT FALSE,
   hia_override_cell       CHAR(1)      NULL CHECK (hia_override_cell IN ('A','B','C','D','E','F','G','H','I')),
   hia_override_reason     TEXT         NULL,
   status                  VARCHAR(20)  NOT NULL DEFAULT 'DRAFT' CHECK (status IN (
                               'DRAFT', 'FACT_CHECK_SENT', 'HIA_FINALIZED'
                           )),
   custom_fields_data      JSONB        NOT NULL DEFAULT '{}'::jsonb,
   assessed_by_user_id     BIGINT       NOT NULL REFERENCES users_and_roles(id),
   finalized_by_user_id    BIGINT       NULL REFERENCES users_and_roles(id),
   finalized_at_utc        TIMESTAMPTZ  NULL,
   created_at_utc          TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_era_entity_cycle ON entity_risk_assessments(entity_id, assessment_cycle);

-- 2. Entity Parameter Scores — Debate-Proof Raw Facts & Evidence (EPS-YYYY-000000001)
CREATE TABLE entity_parameter_scores (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id              CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('EPS'),
   era_id                  BIGINT       NOT NULL REFERENCES entity_risk_assessments(id),
   parameter_id            BIGINT       NOT NULL REFERENCES risk_assessment_parameters(id),
   raw_metric_value        VARCHAR(150) NULL, -- e.g., '450 changes/yr' or '4.2%'
   binary_answers_json     JSONB        NULL, -- e.g., {"q1": true, "q2": true, "q3": false}
   is_day1_default_score   BOOLEAN      NOT NULL DEFAULT FALSE,
   auto_raw_score          SMALLINT     NOT NULL CHECK (auto_raw_score IN (1, 2, 3)),
   weightage_pct_snapshot  NUMERIC(5,2) NOT NULL,
   weighted_score          NUMERIC(4,2) NOT NULL, -- auto_raw_score * (weightage_pct / 100)
   evidence_file_url       TEXT         NOT NULL,
   evidence_sha256_hash    CHAR(64)     NOT NULL,
   auditee_fact_verified   BOOLEAN      NOT NULL DEFAULT FALSE,
   auditee_verified_at_utc TIMESTAMPTZ  NULL,
   auditee_fact_remarks    TEXT         NULL,
   UNIQUE (era_id, parameter_id)
);

-- 3. Annual Audit Plans (PLN-YYYY-000000001)
CREATE TABLE annual_audit_plans (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id              CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('PLN'),
   financial_year          VARCHAR(12)  NOT NULL, -- e.g., 'FY 2026-27'
   fy_start_date           DATE         NOT NULL,
   fy_end_date             DATE         NOT NULL,
   plan_version            SMALLINT     NOT NULL DEFAULT 1,
   methodology_id          BIGINT       NOT NULL REFERENCES rbia_methodology_versions(id),
   status                  VARCHAR(20)  NOT NULL DEFAULT 'DRAFT' CHECK (status IN (
                               'DRAFT', 'HIA_SUBMITTED', 'ACB_APPROVED', 'SUPERSEDED'
                           )),
   acb_approval_date       DATE         NULL,
   acb_resolution_ref      VARCHAR(100) NULL,
   acb_minutes_file_url    TEXT         NULL,
   acb_minutes_sha256      CHAR(64)     NULL,
   total_budgeted_hours    INT          NOT NULL DEFAULT 0,
   total_available_hours   INT          NOT NULL DEFAULT 0,
   created_by_user_id      BIGINT       NOT NULL REFERENCES users_and_roles(id),
   created_at_utc          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
   UNIQUE (financial_year, plan_version)
);

-- 4. Individual Audit Plan Items (PLI-YYYY-000000001)
CREATE TABLE audit_plan_items (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id              CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('PLI'),
   plan_id                 BIGINT       NOT NULL REFERENCES annual_audit_plans(id),
   entity_id               BIGINT       NOT NULL REFERENCES auditable_entities(id),
   era_id                  BIGINT       NOT NULL REFERENCES entity_risk_assessments(id),
   exposure_cell           CHAR(1)      NOT NULL CHECK (exposure_cell IN ('A','B','C','D','E','F','G','H','I')),
   escalated_to_cell_c     BOOLEAN      NOT NULL DEFAULT FALSE,
   priority_tier           VARCHAR(10)  NOT NULL CHECK (priority_tier IN ('TIER_1', 'TIER_2', 'TIER_3')),
   planned_quarter         CHAR(2)      NOT NULL CHECK (planned_quarter IN ('Q1', 'Q2', 'Q3', 'Q4')),
   testing_mandate         VARCHAR(30)  NOT NULL,
   surprise_check_flag     BOOLEAN      NOT NULL DEFAULT FALSE,
   budgeted_hours          INT          NOT NULL CHECK (budgeted_hours > 0),
   required_skill_tag      VARCHAR(40)  NOT NULL,
   assigned_lead_id        BIGINT       NULL REFERENCES users_and_roles(id),
   execution_status        VARCHAR(20)  NOT NULL DEFAULT 'PLANNED' CHECK (execution_status IN (
                               'PLANNED', 'IN_PROGRESS', 'COMPLETED', 'DEFERRED'
                           )),
   deferral_reason         TEXT         NULL,
   launched_audit_id       BIGINT       NULL, -- FK to audits(id) in Volume 5
   UNIQUE (plan_id, entity_id, surprise_check_flag)
);
 
17.2 PostgreSQL Function: Pure-Numeric Axis, Matrix Cell & Trend Engine
Listing 17.2 — PostgreSQL Stored Function Computing ERA Axis Scores, Cell A–I & Trend Escalation
CREATE OR REPLACE FUNCTION compute_entity_risk_assessment(p_era_id BIGINT)
RETURNS VOID LANGUAGE plpgsql AS $$
DECLARE
   v_mth_id        BIGINT;
   v_prior_era_id  BIGINT;
   v_inh_score     NUMERIC(4,2);
   v_ctrl_score    NUMERIC(4,2);
   v_inh_rating    CHAR(1);
   v_ctrl_rating   CHAR(1);
   v_cell          CHAR(1);
   v_comp          VARCHAR(2);
   v_prior_inh     NUMERIC(4,2);
   v_prior_ctrl    NUMERIC(4,2);
   v_inh_trend     VARCHAR(15) := 'BASELINE_NEW';
   v_ctrl_trend    VARCHAR(15) := 'BASELINE_NEW';
   v_escalate      BOOLEAN     := FALSE;
BEGIN
   SELECT methodology_id, prior_era_id INTO v_mth_id, v_prior_era_id
   FROM entity_risk_assessments WHERE id = p_era_id;

   -- 1. Sum exact weighted decimal scores for both axes
   SELECT ROUND(SUM(eps.weighted_score), 2) INTO v_inh_score
   FROM entity_parameter_scores eps
   JOIN risk_assessment_parameters prm ON prm.id = eps.parameter_id
   WHERE eps.era_id = p_era_id AND prm.axis_type = 'INHERENT';

   SELECT ROUND(SUM(eps.weighted_score), 2) INTO v_ctrl_score
   FROM entity_parameter_scores eps
   JOIN risk_assessment_parameters prm ON prm.id = eps.parameter_id
   WHERE eps.era_id = p_era_id AND prm.axis_type = 'CONTROL';

   -- 2. Lookup H/M/L from ACB-Locked lookup_thresholds
   SELECT output_rating_code INTO v_inh_rating FROM lookup_thresholds
   WHERE methodology_id = v_mth_id AND lookup_category = 'INHERENT_AXIS_HML'
     AND v_inh_score BETWEEN min_score AND max_score;

   SELECT output_rating_code INTO v_ctrl_rating FROM lookup_thresholds
   WHERE methodology_id = v_mth_id AND lookup_category = 'CONTROL_AXIS_HML'
     AND v_ctrl_score BETWEEN min_score AND max_score;

   -- 3. Intersect on exposure_matrix_rules (Cells A–I)
   SELECT matrix_cell, composite_rating INTO v_cell, v_comp
   FROM exposure_matrix_rules
   WHERE methodology_id = v_mth_id
     AND inherent_rating = v_inh_rating AND control_rating = v_ctrl_rating;

   -- 4. Compute Dynamic Risk Trends vs. Prior Cycle (+/- 0.15 tolerance)
   IF v_prior_era_id IS NOT NULL THEN
       SELECT inherent_numeric_score, control_numeric_score INTO v_prior_inh, v_prior_ctrl
       FROM entity_risk_assessments WHERE id = v_prior_era_id;

       v_inh_trend := CASE
           WHEN (v_inh_score - v_prior_inh) >= 0.15 THEN 'INCREASING'
           WHEN (v_inh_score - v_prior_inh) <= -0.15 THEN 'DECREASING'
           ELSE 'STABLE' END;

       v_ctrl_trend := CASE
           WHEN (v_ctrl_score - v_prior_ctrl) >= 0.15 THEN 'INCREASING'
           WHEN (v_ctrl_score - v_prior_ctrl) <= -0.15 THEN 'DECREASING'
           ELSE 'STABLE' END;
   END IF;

   -- 5. RBI Para 51K(4)(iii)(e): Escalate Cell B or F with Increasing Trend to Cell C urgency
   IF v_cell IN ('B', 'F') AND (v_inh_trend = 'INCREASING' OR v_ctrl_trend = 'INCREASING') THEN
       v_escalate := TRUE;
   END IF;

   UPDATE entity_risk_assessments
   SET inherent_numeric_score = v_inh_score,
       inherent_rating        = v_inh_rating,
       inherent_trend         = v_inh_trend,
       control_numeric_score  = v_ctrl_score,
       control_rating         = v_ctrl_rating,
       control_trend          = v_ctrl_trend,
       exposure_matrix_cell   = v_cell,
       composite_rating       = v_comp,
      escalated_to_cell_c    = v_escalate
   WHERE id = p_era_id;
END;
$$;
 
17.3 REST API Endpoint Registry & Sample JSON Payloads
HTTP Method & Endpoint
Allowed Roles
Action & Validation Behavior
POST /api/v1/assessments
HIA_CAE, Audit_Mgr, Auditor
Initializes ERA-YYYY-000000001 bound to active ACB_LOCKED MTH; auto-applies Day-1 Score 3 defaults if ENT never audited.
PUT /api/v1/assessments/{id}/scores
HIA_CAE, Audit_Mgr, Auditor
Saves raw MIS inputs, binary Yes/No answers & evidence SHA-256; executes compute_entity_risk_assessment() and returns live Cell A–I.
POST /api/v1/assessments/{id}/send-fact-check
Audit_Mgr, Auditor
Issues Scoped Magic Link + OTP to ENT.process_owner_email for raw-fact verification only.
POST /api/v1/assessments/{id}/finalize
HIA_CAE, Audit_Mgr
Locks ERA as HIA_FINALIZED; updates ENT next_audit_due_date; logs APPROVE in LOG.
POST /api/v1/plans/auto-generate
HIA_CAE, Audit_Mgr
Runs 12/24/36-Month Auto-Scheduler + 36-Month Ceiling enforcement across all active ENT; returns DRAFT PLN + PLI rows.
POST /api/v1/plans/{id}/acb-approve
HIA_CAE
Validates all 4 Pre-Submission Compliance Gates + ACB Minutes PDF; locks PLN as ACB_APPROVED.
PATCH /api/v1/plan-items/{id}/defer
HIA_CAE
Defers a PLI with mandatory reason; hard-blocks if deferral breaches 36-month ceiling.
 
Listing 17.3 — Sample JSON Response: Computed ERA for IT Change Management (ENT-2026-000000012)
// RESPONSE: PUT /api/v1/assessments/ERA-2026-000000012/scores (200 OK)
{
 "display_id": "ERA-2026-000000012",
 "entity_display_id": "ENT-2026-000000012",
 "entity_name": "IT Change Management",
 "methodology_display_id": "MTH-2026-000000001",
 "inherent_numeric_score": 2.65,
 "inherent_rating": "H",
 "inherent_trend": "STABLE",
 "control_numeric_score": 2.10,
 "control_rating": "M",
 "control_trend": "INCREASING",
 "exposure_matrix_cell": "B",
 "composite_rating": "VH",
 "escalated_to_cell_c": true,
 "board_audit_frequency_months": 12,
 "effective_priority_tier": "TIER_1",
 "testing_mandate": "MANDATORY_100_PCT"
}
 

Chapter 18: Volume 3 QA & UAT Acceptance Test Suite
CHAPTER 18 OBJECTIVES
Sprint 3 Exit Gate (v2.0): Verify every Paragraph 22 scoring formula, Day-1 unaudited default, Cell B/F trend escalation, and 36-month ceiling scheduling lock.
Exact Numeric Benchmark: Validate that ENT-2026-000000012 (IT Change Management) outputs Inherent = 2.65 (H), Control = 2.10 (M), and Cell B (Very High) to two decimal places.
 
18.1 Staging Preconditions & Worked Benchmark Seed Data
Deploy Volumes 1–3 (v2.0) migrations, lock MTH-2026-000000001 with SFB Industry Benchmark weights (Inherent 35/25/15/15/10%; Control 35/30/20/15%), and seed 10 representative Auditable Entities spanning Branches, HO Departments (including ENT-2026-000000012 IT Change Management), BC Networks, and Low-Risk entities approaching 34 months since last audit.
18.2 Formal QA/UAT Acceptance Test Matrix (25 Test Cases)
Test ID
Module
Test Scenario & Input Action
Expected System Result (Pass Criteria)
UAT-V3-01
ERA Prerequisite
Attempt to create ERA when no ACB_LOCKED methodology exists for FY.
Blocked with HTTP 409 NO_LOCKED_METHODOLOGY.
UAT-V3-02
Zero Dropdown Rule
Inspect EPS UI form for Param (8) and Param (9).
Only raw numeric/fact inputs appear; manual 1/2/3 override dropdown is absent.
UAT-V3-03
Quantitative Auto-Score
Enter 450 prod changes/yr touching CBS for Param (8).
Backend auto-assigns auto_raw_score = 3 and weighted_score = 1.05.
UAT-V3-04
Binary Checklist
Answer Q1=Yes, Q2=Yes, Q3=No on Param (2) Proposed Changes.
Backend counts 2 Yes → auto_raw_score = 3, weighted_score = 0.75.
UAT-V3-05
Evidence Mandate
Attempt to save EPS row without uploading MIS evidence file.
API returns HTTP 400 MISSING_EVIDENCE_ATTACHMENT.
UAT-V3-06
Inherent Benchmark
Submit all 5 IT Change Mgmt Inherent inputs (3, 3, 3, 2, 1).
inherent_numeric_score = 2.65, inherent_rating = 'H'.
UAT-V3-07
Control Benchmark
Submit all 4 IT Change Mgmt steady-state Control inputs (2, 3, 1, 2).
control_numeric_score = 2.10, control_rating = 'M'.
UAT-V3-08
Matrix Intersection
Run compute_entity_risk_assessment() on IT Change Mgmt (H x M).
exposure_matrix_cell = 'B', composite_rating = 'VH', frequency = 12m.
UAT-V3-09
Day-1 Unaudited Rule
Create ERA for brand-new never-audited ENT (last_audit_date = NULL).
Params (1) and (7) auto-default to Score 3 with 'UNVERIFIED' badge.
UAT-V3-10
Day-1 Cell C Placement
Run IT Change Mgmt ERA under Day-1 unaudited defaults.
Control score rises to 2.60 (H) → lands in Cell C (EH, Mandatory 100% Testing).
UAT-V3-11
Lookup Boundary Test
Test boundary scores: 1.66, 1.67, 2.33, 2.34.
1.66→L, 1.67→M, 2.33→M, 2.34→H (zero gaps or overlaps).
UAT-V3-12
Auditee Fact Check
Send Fact Check Magic Link to Process Owner; verify OTP.
Process Owner sees raw numbers only (no weights/ratings); Confirm stamps timestamp & LOG.
UAT-V3-13
Trend Computation
Create FY27 ERA with Control Score 2.30 vs. prior FY26 2.10 (+0.20).
control_trend auto-computes as 'INCREASING' (>= +0.15).
UAT-V3-14
Para 51K(4)(iii)(e)
Finalize Cell B entity with control_trend = 'INCREASING'.
escalated_to_cell_c = TRUE, priority = TIER_1, testing = MANDATORY_100_PCT.
UAT-V3-15
Cell F Escalation
Finalize Cell F entity with inherent_trend = 'INCREASING'.
escalated_to_cell_c = TRUE, auto-elevated to Cell C urgency.
UAT-V3-16
Activity Granularity
Score Branch Micro-credit (Cell C) and Branch Deposits (Cell G) separately.
Both child ENT records retain independent matrix cells and 12m vs. 36m cycles.
UAT-V3-17
Event-Driven ERA
Create mid-year ERA with trigger = 'FRAUD_OR_CYBER_INCIDENT' moving ENT to Cell C.
Finalization prompts HIA to append urgent Tier 1 PLI into active FY PLN.
UAT-V3-18
Auto-Scheduler 12/24/36
Run POST /api/v1/plans/auto-generate for FY 2026–27.
All Cell A/B/C/E/F/I entities scheduled; Cell D/H/G scheduled only if due in FY.
UAT-V3-19
36-Month Hard Cap
Seed Cell G entity last audited 34 months ago; run Auto-Scheduler.
Entity force-included in FY PLN (Q1/Q2) to prevent breaching 36-month cap.
UAT-V3-20
Tier Sequencing
Inspect generated PLI ordering across Q1–Q4.
Cell C & Rising B/F placed in TIER_1 (Q1–Q2); Cell A/E/I in TIER_3 (Q3–Q4).
UAT-V3-21
Outsourced BC Gate
Omit a due BC_Agent_Network entity from DRAFT PLN and attempt ACB Submit.
Pre-Submission Gate blocks with PARA_51J_1_OUTSOURCED_MISSING.
UAT-V3-22
Surprise Check Flag
Select 2 non-due Cell G branches for random Surprise Checks.
Creates PLI rows with surprise_check_flag = TRUE.
UAT-V3-23
Capacity Alert
Set total PLI budgeted_hours to 105% of available audit team hours.
UI triggers Amber Over-Allocation alert per Para 51K(8).
UAT-V3-24
ACB Plan Lock
HIA uploads signed ACB Minutes PDF & Resolution Ref and locks PLN.
PLN status becomes ACB_APPROVED; LOCK event logged in LOG.
UAT-V3-25
Deferral Ceiling Guard
Attempt to defer a PLI whose entity is at 35 months since last audit.
Backend hard-blocks deferral with HTTP 422 BREACHES_36_MONTH_CEILING.
 
18.3 Volume 3 Engineering Sign-Off Checklist
Sign-Off Gate
Owner
Verification Criteria
Status
1. Paragraph 22 Math & Day-1 Gate
Head of Internal Audit (HIA)
All 9 rubrics, Day-1 Score 3 defaults & IT Change Mgmt (2.65/2.10/Cell B) verified.
[  ] Pending
2. Dynamic Trend & Escalation Gate
Lead Backend Architect
Stored function compute_entity_risk_assessment() & Cell B/F → C escalation verified.
[  ] Pending
3. Auto-Scheduler & 36-Month Gate
HIA & QA Lead
12/24/36 scheduling, Para 51J(1)/(3) compliance gates & deferral block verified.
[  ] Pending
4. Volume 3 UAT Gate
QA Lead
All 25 UAT-V3 test cases passed with zero Sev-1/Sev-2 defects.
[  ] Pending
 
Chapter 19: The 5 Reusable Master Universes (CRCIC Architecture)
CHAPTER 19 OBJECTIVES
Full 5-Node Reusability: Upgrade Indents (IND) and Checklists (CHK) into reusable Master Templates alongside Causes (CAU), Risks (RSK), and Controls (CTR).
Zero Duplicate Fieldwork Setup: Allow auditors launching a repeat or branch audit to pull an entire pre-chained C → R → C → I → C program in one click.
Day-1 Inline Growth: Support greenfield inline creation during active audits, automatically saving newly authored items back into the Master Universes.
 
19.1 Upgrading IND & CHK into Reusable Master Libraries
Most legacy audit platforms treat Causes, Risks, and Controls as master libraries, but force auditors to re-type PBC Indent requests and Checklist test steps from scratch inside every new engagement. In a Small Finance Bank auditing 300 branches, 15 IT systems, and dozens of BC networks every year, re-typing the same evidence requests and test procedures wastes hundreds of senior audit hours and creates inconsistent testing depth across auditors.
This platform elevates all five nodes of the execution chain—C-R-C-I-C—into evergreen, reusable Master Universes. When an audit (AUD-YYYY-000000001) begins in Volume 5, selecting a Master Control (CTR) automatically brings along its linked Master Indent Templates (IND) and Master Checklist Templates (CHK), which the auditor instantiates into live engagement workpapers.
CRCIC Node
Master Table Name
18-Char ID Format
Core Reusable Content Stored
1. Cause (C)
cause_universe
CAU-YYYY-000000001
Root vulnerability / failure trigger categorized by BCBS/COSO domain (People, Process, System_IT, External, Governance).
2. Risk (R)
risk_universe
RSK-YYYY-000000001
Structured Bow-Tie Risk Statement (risk_event + potential_consequence → auto-concatenated risk_statement) & risk category.
3. Control (C)
control_universe
CTR-YYYY-000000001
Control title, description, Objective (Preventive/Detective/Corrective), Category (Automated/Semi/Manual), Mechanism (Frequency), & Owner Role template.
4. Indent (I)
master_indents
IND-YYYY-000000001
Standardized PBC evidence request template (exact CBS report name, ITSM log query, SOP/policy artifact, or screenshot required).
5. Checklist (C)
master_checklists
CHK-YYYY-000000001
Granular audit test procedure tagged by Test Type (ToD_Design, ToE_Operating, Substantive_Risk_Test) with expected Pass/Fail criteria.
 
19.2 Relational Chaining Across the 5-Node CRCIC Graph
Real-world banking controls rarely map 1-to-1. A single root cause (e.g., 'Absence of automated maker-checker gate') can trigger three different risks; a single strong control (e.g., 'Quarterly User Access Recertification') can mitigate five risks across CBS, UPI, and Active Directory; and one Indent (e.g., 'Production Change Log Extract') can feed four separate Checklist test steps.
Therefore, the five Master Universes are connected strictly via normalized Many-to-Many bridge tables—never via rigid single-parent foreign keys:
• cause_risk_mapping (CRM): Links multiple Causes (CAU) to multiple Risks (RSK).
• risk_control_mapping (RCM): Links multiple Risks (RSK) to multiple Controls (CTR), recording whether the control is PRIMARY or COMPENSATING for that risk.
• control_indent_mapping (CIM): Links each Master Control (CTR) to the exact Master Indent Templates (IND) needed to audit it.
• control_checklist_mapping (CCM): Links each Master Control (CTR) and Master Indent (IND) to the exact Master Checklist Templates (CHK) used for ToD, ToE, and Substantive testing.
19.3 Day-1 Inline Walkthrough Builder & Auto-Promotion Rules
Because the software launches on Day 1 as a Blank Slate (Volume 2), auditors do not have to pause fieldwork for three months to build libraries in advance. Inside an active audit workspace (Volume 5), the spreadsheet-style Walkthrough Builder provides inline [ + New Cause ], [ + New Risk ], [ + New Control ], [ + New Indent ], and [ + New Checklist ] actions:
• Instant Master Promotion: Any CRCIC record created inline inside AUD-2026-000000001 is immediately assigned a permanent 18-character Master ID (e.g., CTR-2026-000000001), stamped with created_in_audit_id = AUD-2026-000000001, and marked master_status = 'PENDING_LIBRARY_REVIEW'.
• Audit Manager Curation Gate: Audit Managers and the HIA review inline-created items in the Library Curation Queue and click [ Approve to Master Library ] (setting master_status = 'APPROVED_MASTER') or [ Merge into Existing Master ]—preventing messy duplicate controls while keeping Day-1 fieldwork fast.
19.4 Version Control & Point-in-Time Snapshot Isolation
Master libraries evolve over time as RBI circulars update or bank SOPs mature. However, editing CTR-2026-000000001 in FY 2027–28 must NEVER retroactively alter the wording inside a closed FY 2026–27 audit report. To guarantee 100% historical auditability:
• Incremental Master Version: Every material edit to an approved Master CAU, RSK, CTR, IND, or CHK increments its library_version (e.g., v1 → v2) and logs the full before/after JSON diff in immutable_audit_trail (LOG).
• Immutable Engagement Snapshots: Whenever a Master item is pulled into an active Audit (Volume 5), the engagement bridge table copies snapshot_text and master_version_used at launch time. Historical audits always render their exact point-in-time wording.
19.5 Master CRCIC Field-Level Validation Matrix
Master Module
Mandatory Fields
Key Validation Constraints & Business Rules
cause_universe (CAU)
cause_title, cause_category, cause_description
cause_category IN ('People','Process','System_IT','External','Governance'). Unique case-insensitive active title.
risk_universe (RSK)
risk_event, potential_consequence, risk_category
Enforces Volume 1 Bow-Tie Grammar: risk_statement auto-concatenates 'Risk of [Consequence] due to [Risk Event].'
control_universe (CTR)
control_title, control_description, control_objective, control_category, control_mechanism, control_owner_role
Must specify Preventive/Detective/Corrective + Automated/Semi/Manual + Frequency. Stores owner ROLE template (actual person is nominated per audit via Dept Head KNF in Vol 5 v2.0).
master_indents (IND)
indent_title, data_requested_desc, expected_file_format
Specifies exact log/SOP/MIS format (e.g., 'CSV Extract from ITSM + CBS Prod Change Log'). Supports default SLA days.
master_checklists (CHK)
check_step_title, test_type, test_procedure_steps, pass_fail_criteria
test_type IN ('ToD_Design','ToE_Operating','Substantive_Risk_Test'). Explicit pass/fail criteria prevents subjective fieldwork sign-off and separates ToD (Risk Owner) vs ToE (Control Owner) penalties in Vol 6 v2.0.
 

Chapter 20: Multi-Standard Crosswalk (STD & CSM) — 'Test Once, Comply Many'
CHAPTER 20 OBJECTIVES
Test Once, Comply Many: Map one Master Control (CTR) to multiple overlapping regulatory and international standards via a Many-to-Many Crosswalk (CSM).
One-Click Framework Filtering: Filter the Master Library by ISO/IEC 27001:2022, RBI SFB Cybersecurity Directions, or DPDPA to assemble a ready-to-run audit program instantly.
Zero Compliance Blind Spots: Automatically detect unmapped regulatory clauses (0 linked controls) as Design Gaps attributed to the Risk Owner in Volume 6 v2.0.
 
20.1 Eliminating Regulatory Audit Fatigue in Small Finance Banks
A modern Indian Small Finance Bank does not answer to a single rulebook. Its IT, Operations, and Compliance teams are simultaneously audited against: (1) RBI (Small Finance Banks – Cybersecurity, Technology: Risk, Resilience and Assurance Framework) Directions, 2026, (2) RBI Master Direction on IT Governance, Risk, Controls and Assurance Practices, (3) ISO/IEC 27001:2022 Annex A controls, (4) Digital Personal Data Protection Act (DPDPA) requirements, (5) NPCI UPI/IMPS/AEPS guidelines, and (6) UIDAI / SEBI / IRDAI mandates where applicable.
Without a Standards Crosswalk, the Internal Audit team tests 'Production Change Management CAB Approval' four separate times a year under four different audit checklists—exhausting IT teams and fragmenting evidence. With the STD + CSM Crosswalk, 'CTR-2026-000000001 (Mandatory CAB Approval & CI/CD Gate)' is tested ONCE, and its Pass/Fail result automatically updates the bank's live compliance posture across every mapped clause.
20.2 Standards Library Hierarchy (STD-YYYY-000000001)
The standards_library (STD-YYYY-000000001) stores external standards, laws, and regulatory circulars as normalized, granular clauses:
Hierarchy Level / Field
Example 1: RBI Regulatory Direction
Example 2: International Standard
Example 3: Data Privacy Law
framework_code
RBI-SFB-TECH-2026
ISO-27001-2022
DPDPA-2023-IND
issuing_authority
Reserve Bank of India (DoS)
ISO / IEC
MeitY / Data Protection Board
chapter_or_domain
Chapter IV: IT Change & Release Mgmt
Annex A.8: Technological Controls
Section 8: Reasonable Security Safeguards
clause_number
Para 24(2)(b)
Control A.8.32
Sec 8(5)
clause_title
Segregation of Duties in Production Deployments
Change Management
Preventing Personal Data Breaches via Access & Change Controls
applicability_status
APPLICABLE (Mandatory)
APPLICABLE (Certification Scope)
APPLICABLE (Statutory)
 
20.3 Many-to-Many Control-to-Standard Bridge (CSM) & Coverage Types
Each link inside control_standard_mapping (CSM-YYYY-000000001) connects one control_id (CTR) to one standard_clause_id (STD) and stores a mandatory coverage_type:
• FULL_COVERAGE: The single Master Control completely satisfies the regulatory clause on its own.
• PARTIAL_COVERAGE: The control addresses part of the clause; additional controls are required to achieve 100% clause compliance (the UI shows all linked controls side-by-side).
• SUPPORTING_REFERENCE: The control provides indirect assurance or compensating governance evidence for the clause.
20.4 One-Click Framework Audit Program Generation (e.g., ISO/IEC 27001:2022)
When an Audit Manager launches a thematic or certification-readiness audit (e.g., 'ISO/IEC 27001:2022 Internal Audit' or 'RBI SFB Cybersecurity Framework Compliance Audit'), the software provides a [ Build Program by Standard ] selector:
• Step 1 — Select Framework: Auditor selects framework_code = 'ISO-27001-2022' (or specific chapters/domains).
• Step 2 — Automated CRCIC Traversal: The backend traverses STD → CSM → CTR → RCM → RSK → CRM → CAU, plus CTR → CIM → Master IND and CTR → CCM → Master CHK.
• Step 3 — Instant Arranged Audit Program: The screen renders every applicable ISO clause in exact clause order (A.5.1 through A.8.34), pre-populated with its linked Master Controls, Risks, Causes, Indents, and Checklists—ready to tag directly into AUD-YYYY-000000001 and send to the Department Head via the Kickoff Nomination Link (KNF) in one click.
20.5 Cross-Framework Compliance Roll-Up & Unmapped Design Gap Tracking
The Crosswalk Dashboard delivers two instant executive diagnostics:
• Unmapped Regulatory Clause Alert (Control Design Gap — Risk Owner Accountability): Flags every APPLICABLE clause in STD that currently has ZERO mapped controls in CSM (COUNT(csm.id) = 0). Under Volume 6 v2.0's 4-Category Gap Tracking model, unmapped mandatory clauses are tracked directly as Control Design Gaps attributed to the owning Function's Risk Owner.
• Cross-Standard Impact Propagation: When CTR-2026-000000001 fails during an IT Change Management audit (OBS raised in Volume 6), its compliance status flips to NON_COMPLIANT across RBI-SFB-TECH-2026 Para 24(2)(b), ISO-27001-2022 A.8.32, and DPDPA Sec 8(5) simultaneously.

Chapter 21: AI Regulatory-to-CRCIC Ingestion Engine (ING) — 5-Step Pipeline
CHAPTER 21 OBJECTIVES
Automated Regulatory Ingestion: Upload any new RBI Master Direction, circular, or ISO standard (PDF/DOCX) and automatically parse it into granular STD clauses and draft CRCIC chains.
Semantic Deduplication: Prevent control library bloat by matching new regulatory clauses against existing Master Controls (CTR) using vector embeddings before suggesting new controls.
Banking AI Governance: Enforce Zero-Data-Retention / Private LLM endpoints and strict Human-in-the-Loop staging so AI NEVER writes directly to production master tables.
 
21.1 Turning New RBI Circulars into Structured CRCIC Chains
Whenever the Reserve Bank of India releases a 60-page Master Direction or updates a cybersecurity circular, banking audit teams historically spend 2 to 4 weeks manually copying paragraphs into Excel, writing risks, drafting controls, and figuring out which checklists need updates. The AI Regulatory-to-CRCIC Ingestion Engine (ING-YYYY-000000001) compresses that 4-week manual effort into a governed, auditable 5-step pipeline.
Pipeline Step
Engine Component
Input → Output Transformation
Governance Control
Step 1:
Clause Parsing
Document Parser (PyMuPDF / pdfplumber / DOCX)
Raw PDF/DOCX Circular → Numbered regulatory obligations with exact Chapter, Para & Sub-para citations.
Non-actionable text (definitions, preambles, dates) tagged as INFORMATIONAL_ONLY.
Step 2:
AI CRCIC Drafting
Private LLM Structured Extractor
Each actionable STD clause → Draft CAU + Draft RSK (Event + Consequence) + Draft CTR + Draft IND + Draft CHK.
Enforces Volume 1 Bow-Tie Grammar and 3-dimensional Control Taxonomy strictly.
Step 3:
Semantic Deduplication
Vector Similarity Engine (pgvector cosine similarity)
Draft CTR embedding vs. Existing Approved CTR embeddings → Top-3 matches with similarity score (0.00–1.00).
If similarity >= 0.82, AI recommends 'LINK_TO_EXISTING_CTR' via CSM instead of creating duplicate.
Step 4:
Staging Workbench
Human-in-the-Loop Review UI
All AI drafts land in regulatory_ingestion_staging → Audit Manager reviews, edits, links, or marks N/A.
AI has ZERO write access to master tables; human Maker-Checker sign-off mandatory.
Step 5:
Atomic Commit
Transactional Commit Service
Approved staging rows → Permanent 18-Char IDs minted in STD, CSM, CAU, RSK, CTR, IND, CHK.
Full AI_ACTION + CREATE + APPROVE trail logged in LOG-YYYY-000000001.
 
21.2 Steps 1 & 2: Clause Parsing (STD) & AI CRCIC Chain Synthesis
During Step 1, the parser preserves exact legal citation numbering (e.g., 'Chapter 3, Para 14(2)(c)') and stores the source document's SHA-256 hash in regulatory_ingestion_jobs (ING-YYYY-000000001). For each actionable regulatory requirement ('shall', 'must', 'ensure', 'mandated'), Step 2 invokes the Private LLM Gateway with a strict JSON-schema prompt generating:
• Draft Cause (CAU): The underlying vulnerability if the bank fails to implement the clause (tagged to People / Process / System_IT / External / Governance).
• Draft Risk (RSK): Separated strictly into risk_event and potential_consequence so the Bow-Tie concatenation rule holds 100%.
• Draft Control (CTR): Clear preventive/detective control statement with recommended automation nature and execution frequency.
• Draft Indent (IND) & Checklist (CHK): Concrete banking evidence artifact to request (e.g., 'CBS User Privilege Dump & CAB Minutes') and paired ToD + ToE test steps.
21.3 Step 3: Semantic Deduplication Against Existing Master Controls
Without deduplication, ingesting three overlapping circulars (RBI IT Governance, RBI SFB Cybersecurity, and ISO 27001) would create three nearly identical 'Change Management CAB Approval' controls. To prevent library bloat, PostgreSQL's pgvector extension stores a dense embedding vector (embedding_vector VECTOR(1536)) on every approved Master Control (CTR).
For every AI-drafted control, the backend runs a cosine similarity search (1 - (ctr.embedding_vector <=> draft_vector)):
• High Match (>= 0.82 Similarity): Auto-flags the staging row with an Emerald badge: 'EXISTING CONTROL MATCH (91%) — Recommended: Link via CSM to CTR-2026-000000001'. One click links the new regulatory clause without creating a duplicate control.
• Moderate Match (0.70 – 0.81 Similarity): Flags an Amber 'POSSIBLE OVERLAP' badge showing the existing control side-by-side so the Audit Manager decides whether to merge/expand the existing control or create a distinct new control.
• Novel Requirement (< 0.70 Similarity): Flags a Blue 'NEW CONTROL RECOMMENDED' badge ready for creation upon review.
21.4 Zero-Data-Retention / Private LLM Banking Security Guardrails
MANDATORY INFOSEC GUARDRAIL: BANKING AI DEPLOYMENT
Zero Public Training Endpoints: All AI Ingestion (Volume 4) and AI Audit Co-Pilot (Volume 5) calls MUST route exclusively through an Enterprise Zero-Data-Retention API (e.g., Vertex AI / Azure OpenAI private VPC endpoint with zero logging/training opt-out) OR a Bank-Hosted Private LLM (e.g., on-prem vLLM cluster).
Strict Database Isolation: The AI service account has READ-ONLY access to Master Control embeddings and WRITE access ONLY to regulatory_ingestion_staging. It holds ZERO INSERT/UPDATE privileges on production STD, CAU, RSK, CTR, IND, or CHK tables.
Full AI Provenance Audit: Every committed item stores source_ingestion_job_id and logs AI_ACTION in LOG recording whether the human reviewer accepted the AI draft verbatim or edited it.
 
21.5 Deterministic AI Prompt Contract & Strict JSON Output Schema
Listing 21.1 — Strict JSON Output Schema Enforced on AI Regulatory-to-CRCIC Extractor
{
 "clause_citation": "RBI/DoS/2026-27/419 - Para 24(2)(b)",
 "clause_title": "Segregation of Duties in Production Deployments",
 "is_actionable_requirement": true,
 "draft_cause": {
   "cause_title": "Shared production deployment credentials and missing CI/CD gate",
   "cause_category": "System_IT"
 },
 "draft_risk": {
   "risk_event": "Unauthorized or untested code deployed directly to CBS production",
   "potential_consequence": "Core Banking outage, ledger corruption, or breach of RBI IT Governance Directions",
   "risk_category": "IT_Cyber"
 },
 "draft_control": {
   "control_title": "Mandatory CAB Approval & Automated CI/CD Release Gate",
   "control_objective": "Preventive",
   "control_category": "Automated",
   "control_mechanism": "Event_Driven",
   "control_owner_role": "IT Release Manager"
 },
 "draft_indent": {
   "indent_title": "Emergency & Standard Production Deployment Log Reconciliation Pack",
   "data_requested_desc": "100% CBS production deployment log reconciled against Approved ITSM CR & CAB minutes."
 },
 "draft_checklists": [
   {
     "test_type": "ToD_Design",
     "check_step_title": "Verify automated CI/CD gate blocks unapproved tickets",
     "pass_fail_criteria": "Pass only if CI/CD pipeline rejects test deployment lacking Approved ITSM CR ID."
   },
   {
     "test_type": "ToE_Operating",
     "check_step_title": "Reconcile production deployments against CAB approvals",
     "pass_fail_criteria": "Pass only if 100% of sampled releases match Approved CAB tickets with zero bypasses."
   }
 ]
}
 

Chapter 22: Human-in-the-Loop Staging Workbench & Maker-Checker Commit
CHAPTER 22 OBJECTIVES
Governed Review Workbench: Provide a clean side-by-side UI where Audit Managers inspect raw regulatory text against AI-drafted CRCIC chains and deduplication matches.
Four Explicit Reviewer Dispositions: Force every staged clause into one of four outcomes: APPROVE_NEW, LINK_EXISTING_CTR, EDIT_AND_APPROVE, or MARK_NOT_APPLICABLE.
Atomic Transactional Commit: Mint all 18-character IDs across STD, CSM, and CRCIC in a single ACID transaction with zero partial commits.
 
22.1 Ingestion Job & Staging Row State Machine
Job / Row State
Actor / Trigger
Permitted Operations
Next Valid State(s)
UPLOADED
HIA_CAE / Audit_Mgr
Upload PDF/DOCX circular, assign framework_code, issuing_authority, effective_date.
PARSING_IN_PROGRESS
PARSED
Parser Worker
Displays extracted numbered clauses count; user confirms scope before invoking LLM.
AI_DRAFTING_IN_PROGRESS
STAGING_READY
AI Worker + pgvector
All actionable clauses drafted & scored for semantic deduplication. Ready for human review.
UNDER_REVIEW
UNDER_REVIEW
Auditor (Maker) → Audit_Mgr (Checker)
Edit draft wording, accept LINK_EXISTING_CTR, or mark N/A with mandatory justification.
READY_TO_COMMIT
COMMITTED
HIA_CAE / Audit_Mgr
Read-only historical record. All approved rows minted into Master STD/CSM/CRCIC tables.
Terminal State (Archival)
 
22.2 Reviewer Workbench Actions: Approve, Edit, Link Existing, or N/A
The Staging Workbench renders a split-pane interface: the Left Pane displays the verbatim regulatory clause citation and text; the Right Pane displays the AI-drafted CRCIC cards and Semantic Deduplication Match card. Every actionable staging row must be resolved via one of four explicit actions before [ Commit Approved Items ] becomes enabled:
• 1. Link to Existing Control (Deduplicate): Accepts the pgvector match (e.g., CTR-2026-000000001). Committing creates ONLY the new STD clause and the CSM bridge row—zero duplicate controls created.
• 2. Approve New CRCIC Chain (Verbatim or Edited): Reviewer tweaks any field (e.g., sharpening pass/fail criteria or adjusting Control Frequency) and marks row APPROVED_NEW. Committing creates the STD clause, new CAU/RSK/CTR/IND/CHK records, and links them via CSM.
• 3. Mark Not Applicable (N/A) for SFB: Used when a circular contains clauses applicable only to Universal Banks or Foreign Banks (e.g., overseas branch rules). Requires mandatory na_justification_text; committing saves the STD clause with applicability_status = 'NOT_APPLICABLE' so RBI inspectors see a documented rationale rather than a silent omission.
• 4. Reject / Informational Only: Excludes preamble, glossary, or non-binding narrative paragraphs from the compliance register.
22.3 Atomic Commit Engine: Minting 18-Char IDs & Logging to LOG
When the Audit Manager or HIA clicks [ Commit Approved Staging Items ], the backend executes a single PostgreSQL ACID transaction: (1) inserts all approved STD clauses, (2) inserts new approved CAU/RSK/CTR/IND/CHK records calling generate_display_id() and computes/stores the vector embedding for each new CTR, (3) inserts all CSM and CRCIC bridge rows, (4) updates job status = 'COMMITTED', and (5) writes structured AI_ACTION and APPROVE events to immutable_audit_trail (LOG). If any single constraint fails, the entire batch rolls back cleanly.
22.4 Managing Regulatory Amendments & Superseding Circulars
When the RBI issues an amending Master Direction superseding an earlier circular, the HIA tags supersedes_framework_code on the new ING job. Upon commit, superseded clauses in STD transition to status = 'SUPERSEDED' (linked via superseded_by_std_id) rather than being deleted—preserving historical compliance traceability while keeping active audit programs aligned strictly to the latest law.

Chapter 23: Volume 4 PostgreSQL Database Schema & REST API Contracts
CHAPTER 23 OBJECTIVES
Complete CRCIC & Crosswalk DDL: Provide production PostgreSQL 16+ (with pgvector) DDL for all 5 Master Libraries, 4 CRCIC bridges, STD, CSM, and ING staging tables.
Instant Framework Program SQL: Include the exact SQL query that assembles a complete ISO/IEC 27001:2022 or RBI audit program from a single framework filter.
REST API & JSON Contracts: Specify upload, semantic deduplication, staging review, atomic commit, and crosswalk query endpoints.
 
23.1 PostgreSQL DDL: 5 Master CRCIC Tables & Mapping Bridges
Listing 23.1 — PostgreSQL DDL for 5 Reusable Master Universes (CAU, RSK, CTR, Master IND, Master CHK)
CREATE EXTENSION IF NOT EXISTS vector; -- Required for semantic control deduplication

-- 1. Master Cause Universe (CAU-YYYY-000000001)
CREATE TABLE cause_universe (
   id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id          CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('CAU'),
   cause_title         VARCHAR(200) NOT NULL,
   cause_category      VARCHAR(25)  NOT NULL CHECK (cause_category IN (
                           'People', 'Process', 'System_IT', 'External', 'Governance'
                       )),
   cause_description   TEXT         NOT NULL,
   master_status       VARCHAR(25)  NOT NULL DEFAULT 'APPROVED_MASTER' CHECK (master_status IN (
                           'PENDING_LIBRARY_REVIEW', 'APPROVED_MASTER', 'RETIRED'
                       )),
   library_version     SMALLINT     NOT NULL DEFAULT 1,
   created_in_audit_id BIGINT       NULL,
   created_by_user_id  BIGINT       NOT NULL REFERENCES users_and_roles(id),
   created_at_utc      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 2. Master Risk Universe (RSK-YYYY-000000001) — Enforces Bow-Tie Grammar
CREATE TABLE risk_universe (
   id                    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id            CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('RSK'),
   risk_event            VARCHAR(200) NOT NULL,
   potential_consequence TEXT         NOT NULL,
   risk_statement        TEXT         NOT NULL GENERATED ALWAYS AS (
                             'Risk of ' || potential_consequence || ' due to ' || risk_event || '.'
                         ) STORED,
   risk_category         VARCHAR(30)  NOT NULL CHECK (risk_category IN (
                             'Operational', 'IT_Cyber', 'Credit', 'Compliance_AML',
                             'Fraud', 'Liquidity', 'Third_Party_BC'
                         )),
   master_status         VARCHAR(25)  NOT NULL DEFAULT 'APPROVED_MASTER',
   library_version       SMALLINT     NOT NULL DEFAULT 1,
   created_in_audit_id   BIGINT       NULL,
   created_by_user_id    BIGINT       NOT NULL REFERENCES users_and_roles(id),
   created_at_utc        TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 3. Master Control Library (CTR-YYYY-000000001) — 3D Taxonomy + pgvector Embedding
CREATE TABLE control_universe (
   id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id          CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('CTR'),
   control_title       VARCHAR(200) NOT NULL,
   control_description TEXT         NOT NULL,
   control_objective   VARCHAR(15)  NOT NULL CHECK (control_objective IN ('Preventive','Detective','Corrective')),
   control_category    VARCHAR(20)  NOT NULL CHECK (control_category IN ('Automated','Semi_Automated','Manual')),
   control_mechanism   VARCHAR(20)  NOT NULL CHECK (control_mechanism IN (
                           'Real_Time','Daily','Weekly','Monthly','Quarterly','Event_Driven'
                       )),
   control_owner_role  VARCHAR(120) NOT NULL,
   embedding_vector    VECTOR(1536) NULL,
   master_status       VARCHAR(25)  NOT NULL DEFAULT 'APPROVED_MASTER',
  library_version     SMALLINT     NOT NULL DEFAULT 1,
   created_in_audit_id BIGINT       NULL,
   created_by_user_id  BIGINT       NOT NULL REFERENCES users_and_roles(id),
   created_at_utc      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_ctr_embedding_hnsw ON control_universe USING hnsw (embedding_vector vector_cosine_ops);

-- 4. Master Indent Templates (IND-YYYY-000000001)
CREATE TABLE master_indents (
   id                   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id           CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('IND'),
   indent_title         VARCHAR(200) NOT NULL,
   data_requested_desc  TEXT         NOT NULL,
   expected_file_format VARCHAR(120) NOT NULL,
   default_sla_days     SMALLINT     NOT NULL DEFAULT 5,
   master_status        VARCHAR(25)  NOT NULL DEFAULT 'APPROVED_MASTER',
   library_version      SMALLINT     NOT NULL DEFAULT 1,
   created_by_user_id   BIGINT       NOT NULL REFERENCES users_and_roles(id),
   created_at_utc       TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 5. Master Checklist Templates (CHK-YYYY-000000001)
CREATE TABLE master_checklists (
   id                   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id           CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('CHK'),
   check_step_title     VARCHAR(200) NOT NULL,
   test_type            VARCHAR(25)  NOT NULL CHECK (test_type IN (
                            'ToD_Design', 'ToE_Operating', 'Substantive_Risk_Test'
                       )),
   test_procedure_steps TEXT         NOT NULL,
   pass_fail_criteria   TEXT         NOT NULL,
   master_status        VARCHAR(25)  NOT NULL DEFAULT 'APPROVED_MASTER',
   library_version      SMALLINT     NOT NULL DEFAULT 1,
   created_by_user_id   BIGINT       NOT NULL REFERENCES users_and_roles(id),
   created_at_utc       TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 6. Many-to-Many CRCIC Bridge Tables
CREATE TABLE cause_risk_mapping (
   cause_id BIGINT NOT NULL REFERENCES cause_universe(id),
   risk_id  BIGINT NOT NULL REFERENCES risk_universe(id),
   PRIMARY KEY (cause_id, risk_id)
);

CREATE TABLE risk_control_mapping (
   risk_id       BIGINT      NOT NULL REFERENCES risk_universe(id),
   control_id    BIGINT      NOT NULL REFERENCES control_universe(id),
   mapping_role  VARCHAR(15) NOT NULL DEFAULT 'PRIMARY' CHECK (mapping_role IN ('PRIMARY','COMPENSATING')),
   PRIMARY KEY (risk_id, control_id)
);

CREATE TABLE control_indent_mapping (
   control_id       BIGINT NOT NULL REFERENCES control_universe(id),
   master_indent_id BIGINT NOT NULL REFERENCES master_indents(id),
   PRIMARY KEY (control_id, master_indent_id)
);

CREATE TABLE control_checklist_mapping (
   control_id          BIGINT NOT NULL REFERENCES control_universe(id),
   master_indent_id    BIGINT NULL REFERENCES master_indents(id),
   master_checklist_id BIGINT NOT NULL REFERENCES master_checklists(id),
   PRIMARY KEY (control_id, master_checklist_id)
);
 
23.2 PostgreSQL DDL: STD, CSM & AI Regulatory Ingestion Staging (ING)
Listing 23.2 — PostgreSQL DDL for Standards Crosswalk (STD/CSM) & AI Ingestion Engine (ING)
-- 1. Standards & Regulatory Clause Library (STD-YYYY-000000001)
CREATE TABLE standards_library (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id              CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('STD'),
   framework_code          VARCHAR(40)  NOT NULL,
   framework_name          VARCHAR(180) NOT NULL,
   issuing_authority       VARCHAR(120) NOT NULL,
   chapter_or_domain       VARCHAR(180) NOT NULL,
   clause_number           VARCHAR(60)  NOT NULL,
   clause_title            VARCHAR(220) NOT NULL,
   clause_verbatim_text    TEXT         NOT NULL,
   applicability_status    VARCHAR(20)  NOT NULL DEFAULT 'APPLICABLE' CHECK (applicability_status IN (
                               'APPLICABLE', 'NOT_APPLICABLE', 'SUPERSEDED'
                           )),
   na_justification_text   TEXT         NULL,
   superseded_by_std_id    BIGINT       NULL REFERENCES standards_library(id),
   source_ingestion_job_id BIGINT       NULL,
   created_at_utc          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
   UNIQUE (framework_code, clause_number)
);

-- 2. Many-to-Many Control-to-Standard Crosswalk (CSM-YYYY-000000001)
CREATE TABLE control_standard_mapping (
   id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id          CHAR(18)    NOT NULL UNIQUE DEFAULT generate_display_id('CSM'),
   control_id          BIGINT      NOT NULL REFERENCES control_universe(id),
   standard_clause_id  BIGINT      NOT NULL REFERENCES standards_library(id),
   coverage_type       VARCHAR(25) NOT NULL CHECK (coverage_type IN (
                           'FULL_COVERAGE', 'PARTIAL_COVERAGE', 'SUPPORTING_REFERENCE'
                       )),
   mapped_by_user_id   BIGINT      NOT NULL REFERENCES users_and_roles(id),
   created_at_utc      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
   UNIQUE (control_id, standard_clause_id)
);

-- 3. AI Regulatory Ingestion Jobs (ING-YYYY-000000001)
CREATE TABLE regulatory_ingestion_jobs (
   id                       BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id               CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('ING'),
   framework_code           VARCHAR(40)  NOT NULL,
   framework_name           VARCHAR(180) NOT NULL,
   issuing_authority        VARCHAR(120) NOT NULL,
   source_file_name         VARCHAR(200) NOT NULL,
   source_file_url          TEXT         NOT NULL,
   source_file_sha256       CHAR(64)     NOT NULL,
   supersedes_framework     VARCHAR(40)  NULL,
   total_clauses_parsed     INT          NOT NULL DEFAULT 0,
   actionable_clauses_count INT          NOT NULL DEFAULT 0,
   job_status               VARCHAR(25)  NOT NULL DEFAULT 'UPLOADED' CHECK (job_status IN (
                                'UPLOADED', 'PARSING_IN_PROGRESS', 'PARSED',
                                'AI_DRAFTING_IN_PROGRESS', 'STAGING_READY',
                                'UNDER_REVIEW', 'COMMITTED', 'FAILED'
                            )),
   uploaded_by_user_id      BIGINT       NOT NULL REFERENCES users_and_roles(id),
   committed_by_user_id     BIGINT       NULL REFERENCES users_and_roles(id),
   committed_at_utc         TIMESTAMPTZ  NULL,
   created_at_utc           TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 4. Human-in-the-Loop AI Staging Rows
CREATE TABLE regulatory_ingestion_staging (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   ingestion_job_id        BIGINT       NOT NULL REFERENCES regulatory_ingestion_jobs(id),
   chapter_or_domain       VARCHAR(180) NOT NULL,
   clause_number           VARCHAR(60)  NOT NULL,
   clause_title            VARCHAR(220) NOT NULL,
   clause_verbatim_text    TEXT         NOT NULL,
   is_actionable           BOOLEAN      NOT NULL DEFAULT TRUE,
   ai_draft_crcic_json     JSONB        NULL,
   matched_existing_ctr_id BIGINT       NULL REFERENCES control_universe(id),
   similarity_score        NUMERIC(4,3) NULL CHECK (similarity_score BETWEEN 0.000 AND 1.000),
   reviewer_disposition    VARCHAR(25)  NOT NULL DEFAULT 'PENDING' CHECK (reviewer_disposition IN (
                               'PENDING', 'APPROVE_NEW', 'LINK_EXISTING_CTR',
                               'MARK_NOT_APPLICABLE', 'REJECT_INFORMATIONAL'
                           )),
   edited_crcic_json       JSONB        NULL,
   na_justification_text   TEXT         NULL,
   reviewed_by_user_id     BIGINT       NULL REFERENCES users_and_roles(id),
   reviewed_at_utc         TIMESTAMPTZ  NULL
);
 
23.3 PostgreSQL View: 'Test Once, Comply Many' Framework Program Query
Listing 23.3 — SQL View Assembling Instant Framework-Specific Audit Programs (e.g., ISO 27001)
CREATE OR REPLACE VIEW vw_framework_crcic_program AS
SELECT
   std.framework_code,
   std.chapter_or_domain,
   std.clause_number,
   std.display_id          AS std_display_id,
   std.clause_title,
   csm.coverage_type,
   ctr.display_id          AS ctr_display_id,
   ctr.control_title,
   ctr.control_objective,
   ctr.control_category,
   rsk.display_id          AS rsk_display_id,
   rsk.risk_statement,
   cau.display_id          AS cau_display_id,
   cau.cause_title,
   ind.display_id          AS ind_display_id,
   ind.indent_title,
   chk.display_id          AS chk_display_id,
   chk.test_type,
   chk.check_step_title
FROM standards_library std
LEFT JOIN control_standard_mapping csm  ON csm.standard_clause_id = std.id
LEFT JOIN control_universe ctr          ON ctr.id = csm.control_id AND ctr.master_status = 'APPROVED_MASTER'
LEFT JOIN risk_control_mapping rcm      ON rcm.control_id = ctr.id
LEFT JOIN risk_universe rsk             ON rsk.id = rcm.risk_id
LEFT JOIN cause_risk_mapping crm        ON crm.risk_id = rsk.id
LEFT JOIN cause_universe cau            ON cau.id = crm.cause_id
LEFT JOIN control_indent_mapping cim    ON cim.control_id = ctr.id
LEFT JOIN master_indents ind            ON ind.id = cim.master_indent_id
LEFT JOIN control_checklist_mapping ccm ON ccm.control_id = ctr.id
LEFT JOIN master_checklists chk         ON chk.id = ccm.master_checklist_id
WHERE std.applicability_status = 'APPLICABLE'
ORDER BY std.framework_code, std.clause_number, ctr.display_id;
 
23.4 REST API Endpoint Registry & Sample JSON Payloads
HTTP Method & Endpoint
Allowed Roles
Action & Validation Behavior
POST /api/v1/masters/{type}
HIA_CAE, Audit_Mgr, Auditor
Creates master CAU/RSK/CTR/IND/CHK; computes pgvector embedding on CTR; enforces Bow-Tie grammar on RSK.
POST /api/v1/masters/{type}/{id}/approve
HIA_CAE, Audit_Mgr
Promotes inline PENDING_LIBRARY_REVIEW item to APPROVED_MASTER; logs APPROVE in LOG.
GET /api/v1/standards/{framework_code}/program
HIA_CAE, Audit_Mgr, Auditor
Queries vw_framework_crcic_program to return complete arranged CRCIC audit program + unmapped clause Design Gap count.
POST /api/v1/crosswalk/map
HIA_CAE, Audit_Mgr
Creates Many-to-Many CSM-YYYY-000000001 mapping between CTR and STD with coverage_type.
POST /api/v1/ingestion/upload
HIA_CAE, Audit_Mgr
Uploads PDF/DOCX circular, stores SHA-256 hash, creates ING-YYYY-000000001 & triggers async Step 1–3 pipeline.
PATCH /api/v1/ingestion/{id}/staging/{row_id}
HIA_CAE, Audit_Mgr, Auditor
Sets reviewer_disposition (APPROVE_NEW / LINK_EXISTING_CTR / MARK_NOT_APPLICABLE), edits JSON, saves justification.
POST /api/v1/ingestion/{id}/commit
HIA_CAE, Audit_Mgr
Validates 0 PENDING rows; atomically mints permanent 18-Char IDs across STD/CSM/CRCIC; logs AI_ACTION & APPROVE.
 

Chapter 24: Volume 4 QA & UAT Acceptance Test Suite
CHAPTER 24 OBJECTIVES
Sprint 4 Exit Gate (v2.0): Verify all 5 Reusable CRCIC Master Libraries, Many-to-Many Standards Crosswalk queries, and the 5-Step AI Ingestion pipeline.
AI Safety & Deduplication Gate: Prove that AI drafts never touch production master tables without human commit and that pgvector deduplication catches >= 0.82 overlaps.
 
24.1 Staging Preconditions & Reference Circular Test Pack
Deploy Volumes 1–4 (v2.0) migrations with PostgreSQL pgvector enabled. Prepare two sample PDF documents for testing: (1) a 10-clause excerpt of RBI SFB Cybersecurity Directions (2026) containing IT Change Management & Access Control rules, and (2) a 5-clause excerpt of ISO/IEC 27001:2022 Annex A (including A.8.32 Change Management) to verify cross-standard deduplication.
24.2 Formal QA/UAT Acceptance Test Matrix (25 Test Cases)
Test ID
Module
Test Scenario & Input Action
Expected System Result (Pass Criteria)
UAT-V4-01
5 Master Libraries
Create one approved record each in CAU, RSK, CTR, Master IND, Master CHK.
All 5 mint valid CHAR(18) IDs; RSK auto-generates Bow-Tie risk_statement.
UAT-V4-02
Many-to-Many Graph
Link 1 CTR to 2 RSKs, 2 Master INDs, and 3 Master CHKs.
Bridge tables (RCM, CIM, CCM) store all links cleanly with zero duplication.
UAT-V4-03
Inline Auto-Promotion
Auditor creates new CTR inline inside an audit walkthrough.
Mints permanent CTR-2026-xxxxxxxxx with master_status = 'PENDING_LIBRARY_REVIEW'.
UAT-V4-04
Library Curation
Audit Manager approves pending inline CTR in Curation Queue.
master_status flips to 'APPROVED_MASTER'; embedding vector computed; APPROVE logged.
UAT-V4-05
Master Versioning
Edit approved CTR description text after it was used in a closed audit.
library_version increments v1→v2; closed audit snapshot remains untouched; UPDATE logged.
UAT-V4-06
Standards Creation
Create 5 clauses under framework_code = 'ISO-27001-2022' in STD.
Each clause receives STD-YYYY-000000001; duplicate (framework, clause) blocked (HTTP 409).
UAT-V4-07
Crosswalk Mapping
Map CTR-2026-000000001 to both RBI Para 24(2)(b) and ISO A.8.32.
Two CSM-YYYY-000000001 rows created; single CTR now satisfies both frameworks.
UAT-V4-08
Framework Program API
Call GET /api/v1/standards/ISO-27001-2022/program.
Returns all mapped ISO clauses ordered cleanly with full CAU→RSK→CTR→IND→CHK chains.
UAT-V4-09
Unmapped Clause Gap
Leave ISO A.8.33 with 0 mapped controls and query Crosswalk Dashboard.
Dashboard flags A.8.33 in 'Unmapped Regulatory Design Gaps' (feeds Risk Owner KRA in Vol 6).
UAT-V4-10
Cross-Std Roll-Up
Mark CTR-2026-000000001 as Failed in fieldwork.
Compliance status updates to NON_COMPLIANT on both RBI and ISO 27001 dashboards.
UAT-V4-11
ING File Upload
Upload 10-clause RBI PDF circular via POST /api/v1/ingestion/upload.
Creates ING-2026-000000001, stores file SHA-256 hash, transitions to PARSED.
UAT-V4-12
Non-Actionable Filter
Include 2 preamble/definition paragraphs in uploaded test PDF.
Step 1 tags preamble paragraphs as is_actionable = FALSE (Informational).
UAT-V4-13
AI CRCIC JSON Schema
Run Step 2 AI Drafting on 8 actionable regulatory clauses.
100% of drafts validate against Listing 21.1 JSON schema with valid Bow-Tie fields.
UAT-V4-14
AI DB Isolation
Inspect production STD/CTR tables immediately after Step 2 completes.
0 AI-drafted rows exist in production master tables; all reside strictly in staging.
UAT-V4-15
Zero-Retention Check
Inspect AI Gateway outbound configuration & request headers.
Routes strictly to private/zero-retention endpoint; no public consumer API keys allowed.
UAT-V4-16
Semantic Match (>=0.82)
Ingest ISO A.8.32 (Change Mgmt) when RBI CAB Approval CTR already exists.
Step 3 pgvector returns similarity >= 0.82 and recommends LINK_EXISTING_CTR.
UAT-V4-17
Novel Control (<0.70)
Ingest a brand-new DPDPA Consent Manager clause with no existing CTR.
Step 3 returns similarity < 0.70 and recommends APPROVE_NEW.
UAT-V4-18
Pending Row Guard
Attempt POST /api/v1/ingestion/{id}/commit while 2 rows are still PENDING.
API blocks commit with HTTP 422 UNREVIEWED_STAGING_ROWS.
UAT-V4-19
Link Existing Commit
Set ISO A.8.32 staging row to LINK_EXISTING_CTR and commit.
Creates new STD clause + CSM link to existing CTR; 0 duplicate CTR rows created.
UAT-V4-20
Edit & Approve Commit
Reviewer edits AI-drafted CHK pass/fail criteria and commits APPROVE_NEW.
Saves human-edited text; logs AI_ACTION with edited_diff in LOG.
UAT-V4-21
N/A Justification Gate
Attempt to set staging row to MARK_NOT_APPLICABLE with blank rationale.
Blocked with HTTP 400 NA_JUSTIFICATION_REQUIRED.
UAT-V4-22
N/A Commit Record
Provide valid SFB N/A justification and commit.
STD clause saved with applicability_status = 'NOT_APPLICABLE' and preserved rationale.
UAT-V4-23
Atomic Rollback Test
Inject a simulated constraint error on row 8 of an 8-row commit batch.
Entire transaction rolls back cleanly; 0 partial rows committed; job stays UNDER_REVIEW.
UAT-V4-24
RBAC Commit Gate
Standard Auditor attempts POST /api/v1/ingestion/{id}/commit.
Returns HTTP 403 FORBIDDEN (only Audit_Manager or HIA_CAE can commit).
UAT-V4-25
Superseding Circular
Commit new ING job with supersedes_framework = 'RBI-OLD-2023'.
Old STD clauses transition to SUPERSEDED (linked to new STD IDs), never deleted.
 
24.3 Volume 4 Engineering Sign-Off Checklist
Sign-Off Gate
Owner
Verification Criteria
Status
1. 5-Node CRCIC Reusability Gate
Head of Internal Audit (HIA)
CAU, RSK, CTR, Master IND, Master CHK & inline curation workflow verified.
[  ] Pending
2. Standards Crosswalk Gate
HIA & Compliance Lead
STD/CSM Many-to-Many mapping, ISO 27001 program builder & unmapped Design Gap alerts verified.
[  ] Pending
3. AI Ingestion & InfoSec Gate
CISO & Lead AI Engineer
Zero-retention LLM gateway, pgvector deduplication & Human-in-the-Loop isolation verified.
[  ] Pending
4. Volume 4 UAT Gate
QA Lead
All 25 UAT-V4 test cases passed with atomic rollback & LOG provenance verified.
[  ] Pending
 
Chapter 25: Launching an Audit Engagement (AUD) & Relational Tagging
CHAPTER 25 OBJECTIVES
Unified Audit Container: Launch AUD-YYYY-000000001 directly from an approved Annual Plan Item (PLI), inheriting its Macro Exposure Cell (A–I), 100% testing mandate, and Audit Scope/Objective.
Zero ID Concatenation: Tag Master Causes, Risks, and Controls into the engagement via relational bridge tables (ATC, ATR, ATCR) with immutable point-in-time snapshots.
Kickoff-Ready Scoping: Capture Audit Objective ('Why we are conducting this audit') and Controls in Scope upfront so they auto-render inside the Department Head Kickoff Nomination Link (KNF).
 
25.1 Launching AUD-YYYY-000000001 from the Annual Audit Plan (PLI)
An Audit Engagement (AUD-YYYY-000000001) is the operational workspace where macro planning meets micro fieldwork. Clicking [ Launch Audit ] on an approved audit_plan_items (PLI) row creates the AUD record, flips PLI.execution_status to IN_PROGRESS, and locks in the engagement header:
• Inherited Macro Context (Read-Only): Displays ENT display_id, Entity Name, Business Activity, Macro Exposure Matrix Cell (e.g., Cell B – Very High Risk | 12-Month Cycle), Testing Mandate (MANDATORY_100_PCT if Cell C or escalated B/F), and Department Head email (ENT.process_owner_email).
• Audit Scope & Objective Statement (Mandatory for Kickoff): Captures audit_objective_why (why this audit is being conducted) and audit_scope_summary, which render verbatim on the Department Head Kickoff Nomination screen (Chapter 26).
• Unified Engagement & Report Numbering: There is NO separate RPT-YYYY-000000001 series. AUD-2026-000000001 serves directly as the official Audit Report Reference Number across all on-screen views, PPTX, DOCX, and PDF exports.
25.2 Audit Team Allocation (ATA) & RBI Competence / Tenure Tracking
To satisfy RBI Paragraph 51J(2) (minimum 3-year staff tenure) and Paragraph 51K(8) (competent audit resources including external IT/cyber specialists and retired bank staff), every engagement allocates its team inside audit_team_allocations (ATA), enforcing strict Maker–Checker separation (preparer_id <> reviewer_id) and logging actual hours against PLI.budgeted_hours.
25.3 Relational Tagging (ATC / ATR / ATCR) & Immutable Snapshots
When scoping AUD-2026-000000001, the Lead Auditor tags Master Causes (CAU), Risks (RSK), and Controls (CTR)—individually or in one click via Volume 4's Standards Crosswalk—inserting rows into ATC, ATR, and ATCR with snapshot_text and master_version_used so future library edits never mutate historical audit workpapers.
25.4 Day-1 Inline Walkthrough Builder inside the Active Audit Workspace
During greenfield walkthroughs, the spreadsheet-style Inline Builder allows creating new Causes, Risks, Controls, Indents, and Checklists directly inside AUD, immediately minting permanent 18-character Master IDs queued for Audit Manager Library Curation (Volume 4).

Chapter 26: 5-Role Ownership, Kickoff Nomination (KNF) & Deemed Auto-Fallback
CHAPTER 26 OBJECTIVES (v2.1 ZERO-STALL UPGRADE)
Ending Ownership Ping-Pong: Send a Kickoff Scope & Ownership Nomination Link (KNF) directly to the Department Head on Day 1 so authority comes from their own boss.
Zero-Stall Deemed Auto-Fallback (v2.1): Ensure an audit NEVER pauses for auditee silence: Hour-73 KNF auto-fallback and 48-hour Wrong-Tagging auto-revert keep fieldwork moving uninterrupted.
Strict 5-Role & Dual-SPOC Split: Separate Primary/Co-SPOC, Risk Owner, Control Owner, Observation Owner, and Action Owner with clear Branch/Vendor IT Co-SPOC rules.
 
26.1 Eliminating Ownership Ping-Pong via Department Head Authority
Before fieldwork starts, the Auditor defines the Audit Scope, Objective (Why), and Controls in Scope inside AUD-YYYY-000000001 and dispatches a single Scoped Magic Link (KNF-YYYY-000000001) to the Department Head. Kickoff Nominations establish the upfront roles (Primary/Co-SPOC, Risk Owner, Control Owners), while Child Action Owners (ACT) are assigned post-finding only if a control fails.
26.2 Complete 5-Role Responsibility Matrix (SPOC, Risk, Control, Obs, Action)
Role Name
Where It Lives
Cardinality & Nominator
Strictly In Their Control (Zero Dependency Scope)
Magic Link Actions
1. Audit SPOC
(Primary + Co-SPOC)
AUD & IND
1 Primary Internal SPOC + Optional Co-SPOC(s).
Nominated via KNF (or Fallback).
Routing IND within 24 hrs, scheduling walkthroughs, basic completeness check, & logging Blocker Escalation >= 48h early.
Upload IND Evidence;
Route to Provider;
Log Blocker (BLK)
2. Risk Owner
(Function / Unit Head)
Scoped Risk (ATR) & ENT
1 per Risk / Unit.
Nominated via KNF (or Fallback).
Unit Risk Appetite, Control Design (ToD), budgeting automated tools/SOPs, & maintaining Audit Score >= 60/100.
Confirm Scope/Facts;
Flag Wrong Tagging
3. Control Owner
(BAU Operator)
Scoped Control (ATCR)
1 per Control.
Nominated via KNF (or Fallback).
Operating existing control per SOP (ToE), maintaining BAU logs, & delivering accurate IND evidence on time.
Walkthrough Fact Check;
Deliver IND Data;
Flag Wrong Tagging
4. Observation Owner
(Accountable Head)
Parent Observation (OBS)
Strictly 1 (Dept Head / VP).
Defaults to Dept Head from KNF.
Assigning ACT owners within 5d, enforcing 30/60/90 SLA on own dept, & escalating external dept slippage >= 7d early.
Accept OBS;
Assign Child ACTs;
Escalate Ext Blocker
5. Action Owner
(Execution Fixer)
Child Action Plan (ACT — Vol 6)
1 per Task (Unlimited/OBS).
Nominated Post-Finding (or Fallback).
Delivering assigned fix by ACT target date, uploading genuine closure proof, & logging verified dependency blockers (BLK).
Submit SMART MAP;
Upload Closure Proof;
Log Blocker (BLK)
 
26.3 Primary Internal SPOC + Technical / External Co-SPOC Architecture
Audit Scenario
Primary Audit SPOC (Mandatory Internal Employee)
Technical / External Co-SPOC (Optional on AUD / IND)
Software Enforcement Rule
HO Dept / Core IT Audit
Department Compliance Coordinator / IT Governance Lead
Optional System-Specific Tech SPOC (e.g., CBS / PAM Admin)
Primary SPOC routes & coordinates; Co-SPOC can upload targeted IND dumps directly.
Branch IT Audit
Branch Manager (BM) or Branch Operations Manager (BOM)
Regional IT Support Engineer / Central IT Infra SPOC
BM owns physical IT hygiene INDs; Regional IT Co-SPOC receives firewall/antivirus/AD INDs.
Outsourced Vendor / Corporate BC IT Audit
Bank's Internal Vendor Relationship Manager / Procurement Lead
Vendor's Delivery Manager or InfoSec Lead (External)
Primary SPOC MUST be internal bank email (RBI Right to Audit leverage). External Co-SPOC requires HIA external_vendor_override = TRUE.
 
26.4 Dept Head Kickoff Workflow (KNF), 72-Hr Deemed Fallback & 48-Hr Revert (v2.1)
Ownership confirmation is strictly a governance and KRA tracker—NEVER a hard gate that can block an audit. The 4-step Kickoff Nomination workflow enforces two automatic Zero-Stall Fallback guardrails:
• Step 1 — Pre-Filled Kickoff Link (72-Hr SLA): Lead Auditor sends KNF-YYYY-000000001 to the Department Head (pre-populated with prior audit owners if available) for 10-second OTP confirmation. Automated reminders fire at Hour 48.
• Step 2 — Hour-73 Deemed Auto-Fallback (Zero Audit Delay — v2.1): If the Department Head ignores the Kickoff Link past 72 hours, the 4-hourly cron job automatically flips KNF.status = 'DEEMED_FALLBACK', stamps deemed_fallback_at_utc, and unlocks fieldwork at Hour 73: (a) if a prior audit exists, prior owners auto-roll forward; (b) if Day-1 (no prior audit), the Department Head (ENT.process_owner_email) automatically defaults as Primary SPOC, Risk Owner, and Control Owner for all scoped items. The system logs DEEMED_OWNERSHIP in LOG, alerts CXO/HIA, and deducts Kickoff SLA KRA points from the Dept Head.
• Step 3 — Nominee Informational Mode + 48-Hr Wrong-Tagging Auto-Revert (v2.1): Nominees receive authoritative emails citing their Dept Head (no 'Accept' click required to start fieldwork) plus a secondary [ Report Wrong Tagging ] link. If flagged (wrong_tagging_flagged = TRUE, stamping wrong_tagging_flagged_at_utc) and the Dept Head fails to reassign a valid owner within 48 hours, interim ownership automatically reverts to the Department Head (reverted_to_dept_head_at_utc) so Indents route directly to them and they absorb any resulting delay penalty until reassigned.
• Step 4 — Zero Chinese Wall Violations: All KNF submissions, fallbacks, and re-assignments reject any Internal Audit Function email (is_audit_function = TRUE) with HTTP 403 CHINESE_WALL_VIOLATION.

Chapter 27: Per-Audit Risk Prioritisation Matrix (P1–P5 / S1–S4) & M x F Math
CHAPTER 27 OBJECTIVES
Inherent-First Micro Scoping: Score every RSK tagged to AUD-YYYY-000000001 on Inherent Magnitude (M: 1–3) x Inherent Frequency (F: 1–3) BEFORE testing controls.
Zero-Guesswork Impact Math: Replace subjective loss guesses with 5 objective banking impact parameters and the Worst-Case MAX Rule.
Exact RBI Para 51K(5)(ii) Alignment: Implement 5 Pink Priority Cells (P1–P5) vs. 4 White Standard Cells (S1–S4), including the Score = 3 Tail-Risk Tie-Breaker and S4 non-exclusion rule.
 
27.1 Inherent-First Scoring Before Fieldwork Begins
Every tagged Risk (RSK) is scored strictly as Inherent Risk before fieldwork begins so critical exposures like Unauthorized CBS Emergency Deployment always land at the top of the fieldwork queue.
27.2 Debate-Proof 5-Parameter Impact (Magnitude M) & MAX Rule
#
Impact Parameter
Score 1 (Low Impact)
Score 2 (Medium Impact)
Score 3 (High Impact)
1
Financial Impact
(Exposure Tier & RBI Threshold)
Non-financial MIS OR < Rs. 10 Lakhs/day throughput; < Rs. 25,000 write-off power
Sub-ledger/Dept system Rs. 10 Lakhs – Rs. 1 Cr/day; Rs. 25k – Rs. 1 Lakh
> Rs. 1 Cr/day OR touches Core GL / Customer Accounts / UPI-NEFT-RTGS OR >= Rs. 1 Lakh RBI fraud threshold
2
Regulatory & Legal Impact
(RBI Compliance)
Internal SOP/checklist deviation only; zero statutory or RBI circular breach
Procedural delay in internal/MIS filing with zero RBI penalty or query
Direct breach of RBI Master Directions (KYC/AML, PSL, Cyber, CRR/SLR, IT Gov) or statutory law
3
Operational & IT Impact
(RTO / System Tier)
Non-critical internal tool; manual workaround; downtime < 2 hours
Departmental or single-branch app disruption; RTO 2 to 8 hours
Critical Tier-1 system (CBS, UPI/IMPS, ATM, BC App) outage or core data corruption (> 30 mins RTO)
4
Reputational Impact
(Visibility Tier)
Internal bank staff visibility only; zero external or customer exposure
Localized customer queries at branch level; zero media/social escalation
Customer-facing digital/branch failure, press/social media visibility, or Banking Ombudsman escalation
5
Customer Impact
(Depositor Scope)
Zero direct customer account impact (internal back-office only)
Non-financial service delay affecting 10–100 customers
Unauthorized debit, wrong interest/fee, blocked funds, or > 100 customers impacted
 
27.3 Debate-Proof Frequency (F) Table & Score = 3 Tail-Risk Tie-Breaker
Frequency Basis
Score 1 (Low Frequency)
Score 2 (Medium Frequency)
Score 3 (High Frequency)
A. Historical Occurrences (Incident/OBS Log)
0 occurrences in last 24 months
1 to 3 occurrences in last 12 months
>= 4 occurrences in last 12 months
B. Process Trigger Cadence (New Process)
Annual or quarterly batch (<= 4/yr)
Weekly or monthly process (12–52/yr)
Daily / Real-time high-volume process
 
CRITICAL CODER RULE: THE SCORE = 3 TAIL-RISK TIE-BREAKER
Ordered Pair Lookup: Always look up (magnitude_score, frequency_score) in prioritisation_matrix_rules so (3, 1) maps to Cell P4 (Pink Priority Tail Risk — 100% Targeted Event Testing) while (1, 3) maps to Cell S2 (White Standard Hygiene).
 
27.4 9-Cell Fieldwork Queue, Sample Size % & Reviewer Sign-Off Rules
Ref
Exact RBI Cell Label
Zone & Score
Testing Order & Sample Size %
Reviewer & Escalation Protocol
P1
High Magnitude & High Frequency
Pink (9: 3x3)
Day 1 Priority; 100% / Full-Population CAATs
Senior Auditor + Mandatory Manager/HIA; Flash Alert (Para 51K(6))
P2
High Magnitude & Medium Frequency
Pink (6: 3x2)
Week 1 Priority; High sample (50%–75%)
Senior Auditor + Mandatory Audit Manager Sign-off
P3
Medium Magnitude & High Frequency
Pink (6: 2x3)
Week 1 Priority; Full-population automated CAATs
Auditor + Mandatory Audit Manager Sign-off
P4
High Magnitude & Low Frequency
Pink (3*: 3x1)
Core Fieldwork; 100% Targeted Event Testing
Senior Auditor + Mandatory Manager Sign-off (Tail-Risk)
P5
Medium Magnitude & Medium Frequency
Pink (4: 2x2)
Core Fieldwork; Standard sample (25%–40%)
Auditor + Standard Review
S1
Medium Magnitude & Low Frequency
White (2: 2x1)
Later Fieldwork; Reduced sample (10%–15%)
Staff Auditor
S2
Low Magnitude & High Frequency
White (3: 1x3)
Later Fieldwork; Quick automated hygiene script
Staff Auditor
S3
Low Magnitude & Medium Frequency
White (2: 1x2)
Tested Last; Light walkthrough / 5-item check
Staff Auditor
S4
Low Magnitude & Low Frequency
White (1: 1x1)
Tested Last / Rotational (NEVER excluded — Para 51K(5)(ii))
Staff Auditor
 
27.5 Worked Numeric Example: IT Change Management (RSK-001 & RSK-002)
Risk ID & Event
5 Impact Scores (Fin/Reg/Ops/Rep/Cust)
Inherent M (MAX)
Inherent F (Fact)
Score
Matrix Cell & Auto-Action
RSK-2026-000000001
Unauthorized CBS Emergency Deployment
3 / 3 / 3 / 3 / 3
3 (High)
3 (5 bypasses in 12m)
9
Cell P1 (Pink) → Day-1 Indent, 100% Emergency Testing, Manager Sign-off
RSK-2026-000000002
Post-Release Functional Defects (Weak UAT)
1 / 1 / 2 / 1 / 2
2 (Medium)
2 (12 monthly releases)
4
Cell P5 (Pink) → Core Fieldwork, 30% Sample (15 of 50 releases)
 

Chapter 28: Fieldwork Execution (IND → CHK), SPOC Safe-Harbor & AI Co-Pilot
CHAPTER 28 OBJECTIVES
SPOC Safe-Harbor & Routing TAT: Track 24-hour routing timestamps and >= 48-hour Blocker Escalations on every Indent (IND) so SPOCs are never penalized for another team's delay.
Evidence / Data Quality Gap Tracking: Enforce a standardized Rejection Reason Dropdown whenever an Auditor rejects an Indent.
Dual-Mode Testing & AI Co-Pilot: Separate ToD (Risk Owner) vs. ToE (Control Owner) accountability, enforce SHA-256 hashing, and deploy all 4 Embedded AI Co-Pilot assistants.
 
28.1 Priority-Sorted Indents (IND), SPOC Safe-Harbor & Data Quality Gaps
• 1. 24-Hour Routing Stamp (routed_at_utc): Primary SPOC clicks [ Route to Data Provider ] inside the Magic Link portal, stamping routed_at_utc.
• 2. SPOC Safe-Harbor Blocker Button (blocker_escalated_at_utc): Logging a Blocker Escalation >= 48 hours before IND due_date sets spoc_safe_harbor_active = TRUE (0 KRA deduction for SPOC) and shifts the -10 pt penalty onto the stalling Control Owner.
• 3. Evidence / Data Quality Gap Tracking (indent_rejection_count): Returning an IND (CLARIFICATION_NEEDED) increments indent_rejection_count and mandates a standardized Rejection Reason Dropdown (WRONG_DATE_RANGE, MISSING_MANDATORY_COLUMNS, UNRECONCILED_POPULATION, INCOMPLETE_LOG_DUMP, UNREADABLE_OR_CORRUPT_FILE) plus attribution (CONTROL_OWNER_BAD_DATA vs. SPOC_NO_BASIC_CHECK).
• 4. SHA-256 Evidence Integrity Vault: Every uploaded file is streamed to S3 with a 64-char SHA-256 hash, uploader email, UTC timestamp, and IP.
28.2 Dual-Mode Checklists (CHK): ToD (Risk Owner), ToE (Control Owner) & Substantive
• 1. Test of Design (ToD_Design — Risk Owner Accountability): Failed ToD (missing tool, budget, or SOP) routes Design Gap KRA penalty strictly to the Risk Owner.
• 2. Test of Operating Effectiveness (ToE_Operating — Control Owner Accountability): Failed ToE (operating negligence or manual bypasses) routes Operating Gap KRA penalty strictly to the Control Owner.
• 3. Substantive Risk Testing (Substantive_Risk_Test): Auto-flagged as MANDATORY on Control Gaps (0 CTR), failed ToD/ToE, or Cell C / escalated B/F (Para 18(3) 100% testing).
28.3 Maker–Checker Workpaper Review & Sign-Off State Machine
Enforces DRAFT → SUBMITTED_FOR_REVIEW → APPROVED / RETURNED_FOR_REWORK with preparer_id <> reviewer_id. Pink Cells (P1–P5) require Audit_Manager or HIA_CAE approval before Draft Report. Any CHK = FAIL automatically prompts OBS creation with Raising Workpaper attached.
28.4 Embedded AI Audit Co-Pilot (4 Assistants + Banking Guardrails)
AI Co-Pilot Assistant
Screen & Trigger Point
Exact Input → AI Output Delivered
Human-in-the-Loop Guardrail
1. Control-to-IND & CHK Suggester
AUD Scoping / Control Testing
CTR + STD → Recommended PBC Indents & ToD/ToE/Substantive CHKs.
[ Accept / Edit / Ignore ]; logs AI_ACTION.
2. Evidence & Document Gap Analyzer
IND / CHK File Upload
Uploaded PDF/CSV + CTR/STD → Structured Gap Summary with citations.
Populates DRAFT Raising Workpaper only.
3. OBS, Recommendation & RCA Drafter
OBS Creation (CHK = FAIL)
Failed CHK + Gap Summary + RSK/CAU → Draft OBS, Rec & 5-Whys RCA.
DRAFT textboxes only; human approval mandatory.
4. Auditee MAP & Comment Rewriter
Auditee Magic Link (OBS/ACT)
Rough Auditee MAP → Board-ready SMART Action Plan.
Language clarity ONLY; cannot alter OBS facts.
 

Chapter 29: Volume 5 PostgreSQL Database Schema & REST API Contracts (v2.1)
CHAPTER 29 OBJECTIVES (v2.1)
Zero-Stall KNF & Wrong-Tagging DDL: Add DEEMED_FALLBACK status and deemed_fallback_at_utc on KNF, plus wrong_tagging_flagged_at_utc and reverted_to_dept_head_at_utc on ATR and ATCR.
Complete Fieldwork & AI Contracts: Deliver full PostgreSQL DDL for AUD, KNF, Co-SPOCs, ATA, P1–S4, IND, CHK, evidence_files, and REST API payloads.
 
29.1 PostgreSQL DDL: AUD, KNF (Deemed Fallback), Co-SPOCs & 5-Role Bridges
Listing 29.1 — PostgreSQL DDL for AUD, KNF (v2.1 Deemed Auto-Fallback), Co-SPOCs & 5-Role Bridges
-- 1. RBI Para 51K(5)(ii) Prioritisation Matrix Rules (P1–P5 Pink / S1–S4 White)
CREATE TABLE prioritisation_matrix_rules (
   ref_code                  VARCHAR(2)   PRIMARY KEY CHECK (ref_code IN ('P1','P2','P3','P4','P5','S1','S2','S3','S4')),
   magnitude_score           SMALLINT     NOT NULL CHECK (magnitude_score IN (1, 2, 3)),
   frequency_score           SMALLINT     NOT NULL CHECK (frequency_score IN (1, 2, 3)),
   numeric_score             SMALLINT     NOT NULL GENERATED ALWAYS AS (magnitude_score * frequency_score) STORED,
   rbi_cell_label            VARCHAR(60)  NOT NULL,
   audit_focus_zone          VARCHAR(20)  NOT NULL CHECK (audit_focus_zone IN ('PINK_PRIORITY', 'WHITE_STANDARD')),
   sort_order                SMALLINT     NOT NULL UNIQUE,
   default_sample_pct        NUMERIC(5,2) NOT NULL,
   mandatory_manager_review  BOOLEAN      NOT NULL,
   residual_hml_mapping      CHAR(1)      NOT NULL CHECK (residual_hml_mapping IN ('H','M','L')),
   UNIQUE (magnitude_score, frequency_score)
);

-- 2. Active Audit Engagements (AUD-YYYY-000000001)
CREATE TABLE audits (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id              CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('AUD'),
   plan_item_id            BIGINT       NULL REFERENCES audit_plan_items(id),
  entity_id               BIGINT       NOT NULL REFERENCES auditable_entities(id),
   methodology_id          BIGINT       NOT NULL REFERENCES rbia_methodology_versions(id),
   audit_title             VARCHAR(220) NOT NULL,
   audit_objective_why     TEXT         NOT NULL,
   audit_scope_summary     TEXT         NOT NULL,
   audit_type              VARCHAR(25)  NOT NULL CHECK (audit_type IN ('PLANNED_RBIA','SURPRISE_CHECK','THEMATIC_STANDARD','AD_HOC_SPECIAL')),
   macro_exposure_cell     CHAR(1)      NOT NULL,
   testing_mandate         VARCHAR(30)  NOT NULL,
   dept_head_name          VARCHAR(150) NOT NULL,
   dept_head_email         VARCHAR(180) NOT NULL,
   primary_spoc_name       VARCHAR(150) NULL,
   primary_spoc_email      VARCHAR(180) NULL,
   review_period_start     DATE         NOT NULL,
   review_period_end       DATE         NOT NULL,
   fieldwork_start_date    DATE         NOT NULL,
   fieldwork_end_date      DATE         NULL,
   lead_auditor_id         BIGINT       NOT NULL REFERENCES users_and_roles(id),
   hia_approver_id         BIGINT       NULL REFERENCES users_and_roles(id),
   base_score              NUMERIC(5,2) NOT NULL DEFAULT 100.00,
   total_penalty_deducted  NUMERIC(5,2) NOT NULL DEFAULT 0.00,
   final_audit_score       NUMERIC(5,2) NULL,
   overall_audit_rating    CHAR(1)      NULL CHECK (overall_audit_rating IN ('H','M','L')),
   report_status           VARCHAR(25)  NOT NULL DEFAULT 'PLANNING' CHECK (report_status IN (
                               'PLANNING', 'KICKOFF_SENT', 'FIELDWORK',
                               'DRAFT_REPORT', 'MANAGEMENT_RESPONSE', 'FINAL_LOCKED'
                           )),
   custom_fields_data      JSONB        NOT NULL DEFAULT '{}'::jsonb,
   created_at_utc          TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 3. v2.1 Department Head Kickoff Nominations (KNF-YYYY-000000001) — Includes Hour-73 DEEMED_FALLBACK
CREATE TABLE audit_kickoff_nominations (
   id                       BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id               CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('KNF'),
   audit_id                 BIGINT       NOT NULL UNIQUE REFERENCES audits(id),
   dept_head_email          VARCHAR(180) NOT NULL,
   prefilled_from_audit_id  BIGINT       NULL REFERENCES audits(id),
   sent_at_utc              TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
   sla_due_at_utc           TIMESTAMPTZ  NOT NULL DEFAULT (NOW() + INTERVAL '72 hours'),
   reminder_48h_sent        BOOLEAN      NOT NULL DEFAULT FALSE,
   reminder_72h_escalated   BOOLEAN      NOT NULL DEFAULT FALSE,
   deemed_fallback_at_utc   TIMESTAMPTZ  NULL, -- Stamped automatically at Hour 73 if ignored
   nomination_payload_json  JSONB        NULL,
   status                   VARCHAR(25)  NOT NULL DEFAULT 'PENDING_DEPT_HEAD' CHECK (status IN (
                                'PENDING_DEPT_HEAD', 'SUBMITTED', 'DEEMED_FALLBACK', 'REOPENED_WRONG_TAG'
                            )),
   submitted_ip             INET         NULL,
   submitted_at_utc         TIMESTAMPTZ  NULL
);

-- 4. Optional Technical / External Co-SPOCs & Team Allocations (ATA)
CREATE TABLE audit_co_spocs (
   id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   audit_id            BIGINT       NOT NULL REFERENCES audits(id),
   co_spoc_name        VARCHAR(150) NOT NULL,
   co_spoc_email       VARCHAR(180) NOT NULL,
   co_spoc_type        VARCHAR(25)  NOT NULL CHECK (co_spoc_type IN ('TECHNICAL_INTERNAL_IT','EXTERNAL_VENDOR_LEAD')),
   external_override   BOOLEAN      NOT NULL DEFAULT FALSE,
   nominated_by_knf_id BIGINT       NULL REFERENCES audit_kickoff_nominations(id),
   UNIQUE (audit_id, co_spoc_email)
);

CREATE TABLE audit_team_allocations (
   id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   audit_id            BIGINT      NOT NULL REFERENCES audits(id),
   user_id             BIGINT      NOT NULL REFERENCES users_and_roles(id),
   role_in_audit       VARCHAR(20) NOT NULL CHECK (role_in_audit IN ('LEAD','FIELD_AUDITOR','REVIEWER')),
   allocated_hours     INT         NOT NULL CHECK (allocated_hours > 0),
   actual_hours_logged INT         NOT NULL DEFAULT 0,
   UNIQUE (audit_id, user_id)
);

-- 5. Scoped Risk Bridge (ATR) & Scoped Controls (ATCR) — v2.1 48-Hr Wrong-Tagging Auto-Revert
CREATE TABLE audit_tagged_risks (
   id                            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   audit_id                      BIGINT       NOT NULL REFERENCES audits(id),
   risk_id                       BIGINT       NOT NULL REFERENCES risk_universe(id),
   master_version_used           SMALLINT     NOT NULL,
   snapshot_risk_statement       TEXT         NOT NULL,
   risk_owner_name               VARCHAR(150) NULL,
   risk_owner_email              VARCHAR(180) NULL,
   wrong_tagging_flagged         BOOLEAN      NOT NULL DEFAULT FALSE,
   wrong_tagging_flagged_at_utc  TIMESTAMPTZ  NULL,
   reverted_to_dept_head_at_utc  TIMESTAMPTZ  NULL, -- Auto-reverts at +48h if Dept Head silent
   wrong_tagging_reason          TEXT         NULL,
   suggested_owner_email         VARCHAR(180) NULL,
   inh_financial_score           SMALLINT     NOT NULL CHECK (inh_financial_score IN (1,2,3)),
   inh_regulatory_score          SMALLINT     NOT NULL CHECK (inh_regulatory_score IN (1,2,3)),
   inh_operational_score         SMALLINT     NOT NULL CHECK (inh_operational_score IN (1,2,3)),
   inh_reputational_score        SMALLINT     NOT NULL CHECK (inh_reputational_score IN (1,2,3)),
   inh_customer_score            SMALLINT     NOT NULL CHECK (inh_customer_score IN (1,2,3)),
   inherent_magnitude_m          SMALLINT     NOT NULL GENERATED ALWAYS AS (
                                     GREATEST(inh_financial_score, inh_regulatory_score,
                                              inh_operational_score, inh_reputational_score, inh_customer_score)
                                 ) STORED,
   inherent_frequency_f          SMALLINT     NOT NULL CHECK (inherent_frequency_f IN (1,2,3)),
   inherent_risk_score           SMALLINT     NOT NULL GENERATED ALWAYS AS (
                                     GREATEST(inh_financial_score, inh_regulatory_score,
                                              inh_operational_score, inh_reputational_score, inh_customer_score)
                                    * inherent_frequency_f
                                 ) STORED,
   inherent_matrix_cell          VARCHAR(2)   NOT NULL REFERENCES prioritisation_matrix_rules(ref_code),
   control_effectiveness         VARCHAR(25)  NULL CHECK (control_effectiveness IN ('EFFECTIVE','PARTIALLY_EFFECTIVE','INEFFECTIVE')),
   residual_magnitude_m          SMALLINT     NULL CHECK (residual_magnitude_m IN (1,2,3)),
   residual_frequency_f          SMALLINT     NULL CHECK (residual_frequency_f IN (1,2,3)),
   residual_risk_score           SMALLINT     NULL,
   residual_matrix_cell          VARCHAR(2)   NULL REFERENCES prioritisation_matrix_rules(ref_code),
   residual_rating_hml           CHAR(1)      NULL CHECK (residual_rating_hml IN ('H','M','L')),
   UNIQUE (audit_id, risk_id)
);

CREATE TABLE audit_tagged_causes (
   audit_id            BIGINT   NOT NULL REFERENCES audits(id),
   cause_id            BIGINT   NOT NULL REFERENCES cause_universe(id),
   master_version_used SMALLINT NOT NULL,
   snapshot_text       TEXT     NOT NULL,
   PRIMARY KEY (audit_id, cause_id)
);

CREATE TABLE audit_tagged_controls (
   audit_id                      BIGINT       NOT NULL REFERENCES audits(id),
   control_id                    BIGINT       NOT NULL REFERENCES control_universe(id),
   master_version_used           SMALLINT     NOT NULL,
   snapshot_text                 TEXT         NOT NULL,
   control_owner_name            VARCHAR(150) NULL,
   control_owner_email           VARCHAR(180) NULL,
   nominated_by_knf_id           BIGINT       NULL REFERENCES audit_kickoff_nominations(id),
   wrong_tagging_flagged         BOOLEAN      NOT NULL DEFAULT FALSE,
   wrong_tagging_flagged_at_utc  TIMESTAMPTZ  NULL,
   reverted_to_dept_head_at_utc TIMESTAMPTZ  NULL, -- Auto-reverts at +48h if Dept Head silent
   wrong_tagging_reason          TEXT         NULL,
   suggested_owner_email         VARCHAR(180) NULL,
   testing_priority_cell         VARCHAR(2)   NOT NULL REFERENCES prioritisation_matrix_rules(ref_code),
   PRIMARY KEY (audit_id, control_id)
);
 
29.2 PostgreSQL DDL: Audit Indents (Safe-Harbor & Rejections), CHK & Evidence
Listing 29.2 — PostgreSQL DDL for IND (Safe-Harbor & Rejections), CHK & Evidence Vault
CREATE TABLE audit_indents (
   id                        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id                CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('IND'),
   audit_id                  BIGINT       NOT NULL REFERENCES audits(id),
   master_indent_id          BIGINT       NULL REFERENCES master_indents(id),
   control_id                BIGINT       NULL REFERENCES control_universe(id),
   risk_id                   BIGINT       NOT NULL REFERENCES risk_universe(id),
   priority_cell             VARCHAR(2)   NOT NULL REFERENCES prioritisation_matrix_rules(ref_code),
   indent_title              VARCHAR(200) NOT NULL,
   data_requested_desc       TEXT         NOT NULL,
   recipient_spoc_email      VARCHAR(180) NOT NULL,
   co_spoc_email             VARCHAR(180) NULL,
   routed_to_provider_email  VARCHAR(180) NULL,
   routed_at_utc             TIMESTAMPTZ  NULL,
   spoc_safe_harbor_active   BOOLEAN      NOT NULL DEFAULT FALSE,
   blocker_escalated_at_utc  TIMESTAMPTZ  NULL,
   issued_date               DATE         NULL,
   due_date                  DATE         NOT NULL,
   submitted_date            DATE         NULL,
   indent_rejection_count    SMALLINT     NOT NULL DEFAULT 0,
   last_rejection_reason     VARCHAR(40)  NULL CHECK (last_rejection_reason IN (
                                 'WRONG_DATE_RANGE', 'MISSING_MANDATORY_COLUMNS',
                                 'UNRECONCILED_POPULATION', 'INCOMPLETE_LOG_DUMP',
                                 'UNREADABLE_OR_CORRUPT_FILE'
                             )),
   rejection_attributed_to   VARCHAR(30)  NULL CHECK (rejection_attributed_to IN (
                                 'CONTROL_OWNER_BAD_DATA', 'SPOC_NO_BASIC_CHECK'
                             )),
   status                   VARCHAR(25)  NOT NULL DEFAULT 'DRAFT' CHECK (status IN (
                                 'DRAFT', 'SENT_TO_AUDITEE', 'ROUTED_TO_PROVIDER',
                                 'SUBMITTED', 'CLARIFICATION_NEEDED', 'CLOSED'
                             )),
   custom_fields_data        JSONB        NOT NULL DEFAULT '{}'::jsonb,
   created_by_user_id        BIGINT       NOT NULL REFERENCES users_and_roles(id),
   created_at_utc            TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE audit_checklists (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id              CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('CHK'),
   audit_id                BIGINT       NOT NULL REFERENCES audits(id),
   audit_indent_id         BIGINT       NULL REFERENCES audit_indents(id),
   master_checklist_id     BIGINT       NULL REFERENCES master_checklists(id),
   control_id              BIGINT       NULL REFERENCES control_universe(id),
   risk_id                 BIGINT       NOT NULL REFERENCES risk_universe(id),
   priority_cell           VARCHAR(2)   NOT NULL REFERENCES prioritisation_matrix_rules(ref_code),
   test_type               VARCHAR(25)  NOT NULL CHECK (test_type IN ('ToD_Design','ToE_Operating','Substantive_Risk_Test')),
   check_step_description  TEXT         NOT NULL,
   population_size         INT          NULL,
   sample_size_tested      INT          NULL,
   exceptions_count        INT          NOT NULL DEFAULT 0,
   test_result            VARCHAR(15)  NOT NULL DEFAULT 'PENDING' CHECK (test_result IN ('PENDING','PASS','FAIL','NOT_APPLICABLE')),
   workpaper_notes         TEXT         NULL,
   ai_gap_analysis_json    JSONB        NULL,
   preparer_id             BIGINT       NOT NULL REFERENCES users_and_roles(id),
   reviewer_id             BIGINT       NULL REFERENCES users_and_roles(id),
   review_status           VARCHAR(20)  NOT NULL DEFAULT 'DRAFT' CHECK (review_status IN ('DRAFT','SUBMITTED_FOR_REVIEW','RETURNED_FOR_REWORK','APPROVED')),
   reviewed_at_utc         TIMESTAMPTZ  NULL,
   CONSTRAINT chk_maker_checker_diff CHECK (reviewer_id IS NULL OR reviewer_id <> preparer_id)
);

CREATE TABLE evidence_files (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   audit_id                BIGINT       NOT NULL REFERENCES audits(id),
   linked_table            VARCHAR(30)  NOT NULL CHECK (linked_table IN ('audit_indents','audit_checklists','observations','action_plans','blocker_escalations')),
   linked_record_id        BIGINT       NOT NULL,
   workpaper_category      VARCHAR(30)  NOT NULL CHECK (workpaper_category IN ('INDENT_EVIDENCE','RAISING_WORKPAPER','CLOSURE_WORKPAPER','BLOCKER_PROOF','GENERAL_SUPPORT')),
   original_file_name      VARCHAR(240) NOT NULL,
   storage_s3_url          TEXT         NOT NULL,
   file_size_bytes         BIGINT       NOT NULL,
   sha256_hash             CHAR(64)     NOT NULL,
   uploaded_by_email       VARCHAR(180) NOT NULL,
   uploaded_ip             INET        NOT NULL,
   uploaded_at_utc         TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
 
29.3 REST API Endpoint Registry & KNF / AI Co-Pilot JSON Payloads
HTTP Method & Endpoint
Allowed Roles
Action & Validation Behavior
POST /api/v1/audits/launch
HIA_CAE, Audit_Mgr
Creates AUD-YYYY-000000001 from PLI with Scope/Objective; allocates team (ATA).
POST /api/v1/audits/{id}/kickoff/send
Audit_Mgr, Auditor
Creates KNF-YYYY-000000001 (pre-filled from prior audit), sends Magic Link + 72h SLA to Dept Head.
POST /api/v1/kickoff/{knf_id}/submit
Dept Head (Magic Link)
Submits Primary/Co-SPOC, Risk Owner & Control Owners; enforces Chinese Wall; emails all nominees.
POST /api/v1/kickoff/{knf_id}/report-wrong-tag
Nominee (Magic Link)
Flags wrong_tagging_flagged=TRUE + timestamp; starts 48h auto-revert clock to Dept Head.
POST /api/v1/audits/{id}/scope-risks
Audit_Mgr, Auditor
Tags RSK with 5 Impact scores + F; computes Inherent M x F & Cell P1–S4.
POST /api/v1/indents/{ind_id}/route
Primary SPOC (Magic Link)
Records routed_to_provider_email & routed_at_utc (24-hr SLA proof).
POST /api/v1/indents/{ind_id}/reject
Audit_Mgr, Auditor
Moves IND to CLARIFICATION_NEEDED; increments indent_rejection_count; mandates Rejection Reason enum.
PATCH /api/v1/checklists/{chk_id}/review
Audit_Mgr, HIA_CAE
Approves or returns CHK workpaper; enforces preparer_id <> reviewer_id.
POST /api/v1/ai/analyze-evidence-gap
Audit_Mgr, Auditor
AI Co-Pilot #2: Cross-checks uploaded file against CTR & STD; returns draft Gap Summary.
 

Chapter 30: Volume 5 QA & UAT Acceptance Test Suite (v2.1)
CHAPTER 30 OBJECTIVES (v2.1)
Sprint 5 Exit Gate (v2.1): Verify Dept Head Kickoff (KNF), Hour-73 Deemed Auto-Fallback, 48-Hr Wrong-Tagging Auto-Revert, 5-Role Ownership, Primary/Co-SPOC, SPOC Safe-Harbor, IND Data Quality Rejections, P1–S4 tie-breaker, and 4 AI Co-Pilot guardrails.
 
30.1 Staging Preconditions & IT Change Management Fieldwork Seed
Deploy Volumes 1–5 (v2.1) migrations, approve PLN-2026-000000001 containing PLI for ENT-2026-000000012 (IT Change Management), and seed Master CRCIC items CAU-001, RSK-001/002, CTR-001/002.
30.2 Formal QA/UAT Acceptance Test Matrix (25 Test Cases)
Test ID
Module
Test Scenario & Input Action
Expected System Result (Pass Criteria)
UAT-V5-01
Launch AUD
Launch AUD-2026-000000001 from PLI with Scope & Objective ('Why').
Creates AUD-2026-000000001 (unified Report ID); PLI flips to IN_PROGRESS.
UAT-V5-02
KNF Dispatch
Click [ Send Kickoff Nomination Link ] to Dept Head email.
Mints KNF-2026-000000001 with 72h SLA; pre-fills prior audit owners if available.
UAT-V5-03
KNF Submission
Dept Head verifies OTP and submits Primary SPOC, Co-SPOC, Risk & Control Owners.
Updates AUD/ATR/ATCR; emails all nominees citing Dept Head authority; logs LOG.
UAT-V5-04
KNF Chinese Wall
Dept Head attempts to nominate an active In-House Auditor as Control Owner.
API rejects with HTTP 403 CHINESE_WALL_VIOLATION.
UAT-V5-05
Hour-73 Fallback
Leave KNF unsubmitted for 73 hours (Day-1 entity); run 4-hourly cron job.
KNF flips to DEEMED_FALLBACK; Dept Head auto-assigned SPOC/Risk/Control; fieldwork unlocks.
UAT-V5-06
Prior Roll-Forward
Leave KNF unsubmitted for 73 hours on a repeat-audited entity; run cron.
Prior audit's owners auto-roll forward; DEEMED_OWNERSHIP logged; CXO/HIA alerted.
UAT-V5-07
Wrong-Tag 48h Revert
Nominee flags Wrong Tagging; Dept Head stays silent for 49 hours; run cron.
Ownership auto-reverts to Dept Head (reverted_to_dept_head_at_utc set); IND routes to Dept Head.
UAT-V5-08
Primary/Co-SPOC
Configure Branch IT Audit with BM (Primary) + Regional IT (Tech Co-SPOC).
Primary SPOC strictly internal; Co-SPOC receives targeted IT Indents cleanly.
UAT-V5-09
Vendor Co-SPOC
Add External Vendor InfoSec email as Co-SPOC without, then with HIA override.
Blocked without override (HTTP 403); permitted with external_override=TRUE.
UAT-V5-10
5-Param MAX Impact
Score RSK-002 Impact: Fin=1, Reg=1, Ops=2, Rep=1, Cust=2.
Generated column inherent_magnitude_m = 2 (MAX, not average).
UAT-V5-11
RSK-001 Cell P1
Score RSK-001 (Inherent M=3, F=3).
inherent_risk_score = 9, cell = 'P1' (Pink), 100% testing & Manager review flagged.
UAT-V5-12
Score=3 Tie-Breaker
Score Risk A (M=3, F=1 → 3) and Risk B (M=1, F=3 → 3).
Risk A maps to Cell P4 (Pink Priority); Risk B maps to Cell S2 (White Standard).
UAT-V5-13
S4 Non-Exclusion
Attempt to exclude Cell S4 (M=1, F=1) risk from fieldwork scope.
Blocked per RBI Para 51K(5)(ii): S4 remains in rotational/design check scope.
UAT-V5-14
Queue Auto-Sort
Open IND and CHK workspace with items across P1, P4, P5, S2, S4.
Queues auto-sort strictly in order: P1 → P4 → P5 → S2 → S4.
UAT-V5-15
SPOC Routing TAT
Primary SPOC verifies OTP on IND-001 and clicks [ Route to Control Owner ].
Stamps routed_at_utc & routed_to_provider_email; status = ROUTED_TO_PROVIDER.
UAT-V5-16
SPOC Safe-Harbor
SPOC logs Blocker Escalation 50 hours before IND-001 due_date.
Sets spoc_safe_harbor_active=TRUE, creates BLK record; 0 SPOC KRA penalty.
UAT-V5-17
Data Quality Reject
Auditor rejects IND-001 without reason dropdown, then with WRONG_DATE_RANGE.
Blank reason rejected (HTTP 400); valid enum increments indent_rejection_count.
UAT-V5-18
SHA-256 Evidence
SPOC uploads CBS deployment CSV via Magic Link.
File stored in S3 Vault with 64-char SHA-256 hash, uploader IP & UTC timestamp.
UAT-V5-19
ToD vs ToE Split
Create ToD_Design (CI/CD gate) and ToE_Operating (CAB check) CHKs.
Both save cleanly; ToD links to Risk Owner accountability, ToE to Control Owner.
UAT-V5-20
Maker-Checker Block
Preparer attempts to approve their own CHK workpaper via API.
PostgreSQL chk_maker_checker_diff constraint rejects with HTTP 403/400.
UAT-V5-21
Pink Cell Sign-Off
Attempt to move AUD to DRAFT_REPORT while a P1 CHK lacks Manager approval.
Blocked with HTTP 422 PINK_CELL_MANAGER_SIGNOFF_REQUIRED.
UAT-V5-22
CHK Fail Trigger
Mark CHK-2026-000000001 = FAIL (3 of 18 emergency releases bypassed).
UI prompts OBS creation and links CHK + CSV evidence as Raising Workpaper.
UAT-V5-23
AI Co-Pilot #1 & #2
Run [ AI Suggest IND/CHK ] and [ AI Analyze Evidence Gap ] on CBS CSV.
Returns DRAFT suggestions & cites CR-884/912/940; zero auto-commit; AI_ACTION logged.
UAT-V5-24
AI Co-Pilot #3 & #4
Run [ AI Draft OBS/RCA ] and Auditee [ Refine MAP with AI ].
Populates DRAFT OBS/RCA & SMART MAP without altering factual OBS.
UAT-V5-25
Standard Program
Launch Thematic Audit and click [ Load ISO-27001-2022 Program ].
Imports all mapped CAU/RSK/CTR/IND/CHK chains into AUD in one transaction.
 
30.3 Volume 5 Engineering Sign-Off Checklist
Sign-Off Gate
Owner
Verification Criteria
Status
1. Dept Head Kickoff & Fallback Gate
Head of Internal Audit (HIA)
KNF pre-fill, Hour-73 DEEMED_FALLBACK, 48h Wrong-Tag revert & Primary/Co-SPOC verified.
[  ] Pending
2. P1–S4 Matrix & Tie-Breaker Gate
HIA & Lead Backend Architect
5-Param MAX Impact, Score=3 tie-breaker (P4 vs S2) & S4 non-exclusion verified.
[  ] Pending
3. Safe-Harbor, Rejections & AI Gate
CISO & Lead AI Engineer
SPOC Safe-Harbor, IND Rejection dropdown, SHA-256 Vault & 4 AI Co-Pilot guardrails verified.
[  ] Pending
4. Volume 5 UAT Gate
QA Lead
All 25 UAT-V5 test cases passed with zero Sev-1/Sev-2 defects.
[  ] Pending
 
Chapter 31: Post-Fieldwork Residual Risk Engine & Anti-Override Lock
CHAPTER 31 OBJECTIVES
Dual-Snapshot Risk Tracking: Record Post-Testing Residual Risk right beside Pre-Testing Inherent Risk inside audit_tagged_risks (ATR).
Anti-Override System Lock: Physically block auditors from lowering Residual Risk when any linked Control (CTR) failed fieldwork testing.
 
31.1 Side-by-Side Inherent vs. Residual Risk Architecture
Residual Risk measures the bank's post-testing exposure on the exact same M x F (1–9) scale and P1–S4 matrix, stored side-by-side in ATR to power the Before-vs-After movement chart.
31.2 Automated Control Effectiveness Roll-Up & Residual Math
• EFFECTIVE (100% CHK Passed): Preventive controls reduce Residual Frequency (F); Detective controls reduce Residual Magnitude (M).
• PARTIALLY_EFFECTIVE: At most 1-step reduction if a verified Compensating Control passed 100% of ToE tests.
• INEFFECTIVE (Primary Control Failed): Zero reduction permitted; Residual Risk stays locked equal to Inherent Risk.
31.3 The Anti-Override Lock (Blocking Artificial Risk Reduction)
HARD SYSTEM GUARDRAIL: RESIDUAL RISK ANTI-OVERRIDE LOCK
The Audit Integrity Rule: IF any linked CHK for a Risk has test_result = 'FAIL' (or an open OBS exists), the backend HARD-BLOCKS saving residual_risk_score < inherent_risk_score (HTTP 422 RESIDUAL_LOCK_FAILED_CONTROL). Residual Risk drops only after OBS and 100% of Child ACTs are VERIFIED_CLOSED.
 
31.4 Worked Before-vs-After Benchmark (RSK-001 Failed vs. RSK-002 Passed)
Risk Area (AUD-2026-000000001)
Inherent (M x F)
Inherent Cell
Fieldwork Result (CHK)
Residual (M x F)
Residual Cell
Net Risk Movement
RSK-001: Unauthorized CBS Emergency Deployment
3 x 3 = 9
P1 (Pink)
FAIL (3/18 bypassed CAB → OBS-001)
3 x 3 = 9
P1 (Pink)
No Reduction (Locked — Escalate)
RSK-002: Post-Release Functional Defects (Weak UAT)
2 x 2 = 4
P5 (Pink)
PASS (15/15 automated UAT verified)
2 x 1 = 2
S1 (White)
Reduced (4 → 2) — Control Effective
RSK-003: Unapproved DB Schema Modification
3 x 2 = 6
P2 (Pink)
PASS (100% DBA PAM logs clean)
3 x 1 = 3
P4 (Pink)
Reduced (6 → 3) — Tail Risk Monitored
RSK-004: Delayed Critical Security Patching
3 x 2 = 6
P2 (Pink)
FAIL (OS patches > 60d → OBS-002)
3 x 2 = 6
P2 (Pink)
No Reduction (Locked — High OBS)
RSK-005: Missing Rollback / Backout Plan
2 x 1 = 2
S1 (White)
PASS (100% rollback scripts tested)
2 x 1 = 2
S1 (White)
Controlled (Low Residual)
 

Chapter 32: Parent Observations (OBS), 30/60/90 SLA, 5-Day Deemed Acceptance & Dual WPs
CHAPTER 32 OBJECTIVES (v2.1 ZERO-STALL UPGRADE)
Strict 3-Level Severity (H / M / L) & 30 / 60 / 90 SLA Lock: Hard-enforce H = 30d, M = 60d, L = 90d maximum closure dates pulled from ACB-locked MTH.
5-Business-Day Deemed Acceptance (v2.1): Prevent auditees from stalling report issuance by ignoring OBS Magic Links—auto-transitioning ignored OBS to OPEN_DEEMED_ACCEPTED at Day 5.
Mandatory Dual Workpapers: Require both Raising Workpaper and Closure Verification Workpaper on every OBS.
 
32.1 1:1 Equivalence: Observation Severity = Residual Risk Rating (Strict H/M/L)
Severity Rating (Strict H/M/L)
Residual Risk Matrix Cells Mapped
Residual Score Range
Strict Locked SLA
Governance & Score Impact
H (High)
Cells P1, P2, P3, and P4 (High Magnitude Tail Risk)
Score 9 (3x3), Score 6 (3x2, 2x3), or Score 3* (3x1 Tail)
30 Calendar Days
Deducts -15.00 pts; triggers Para 51K(6) ACB Escalation if regulatory/CBS.
M (Medium)
Cells P5 and S1
Score 4 (2x2) or Score 2 (2x1)
60 Calendar Days
Deducts -5.00 pts; tracked on Department Head ACB Dashboard.
L (Low)
Cells S2, S3, and S4
Score 3 (1x3), Score 2 (1x2), or Score 1 (1x1)
90 Calendar Days
Deducts -1.00 pt; standard operational remediation.
 
32.2 Strict 30 / 60 / 90 SLA Lock & 5-Business-Day Deemed Acceptance (v2.1)
• Strict 30 / 60 / 90 SLA Lock: When OBS-YYYY-000000001 is issued, sla_due_date = issued_date + locked_sla_days (30/60/90). Setting target_closure_date beyond sla_due_date is physically blocked by trg_enforce_obs_sla unless HIA approves an SLA Exception Override (>= 50 char rationale logged in LOG).
• 5-Business-Day Deemed Acceptance (OPEN_DEEMED_ACCEPTED — v2.1): If the Observation Owner ignores the Parent OBS Magic Link for > 5 business days after issuance, the 4-hourly cron job automatically flips OBS.status to 'OPEN_DEEMED_ACCEPTED', stamps deemed_accepted_at_utc, and auto-populates management_comments with: 'No response received within 5 business days; issued as Deemed Accepted.' The strict 30 / 60 / 90 SLA clock continues ticking uninterrupted from issued_date, the Audit Report can still be finalized on schedule, and the finding is flagged on ACB Portal Tab 1 & Tab 5 as 'Unacknowledged / Non-Cooperation'.
32.3 Mandatory Raising Workpaper & Closure Verification Workpaper
Every OBS requires both a RAISING_WORKPAPER (at creation) and an independently verified CLOSURE_WORKPAPER (at closure) stored in evidence_files with SHA-256 hashes. PostgreSQL trigger trg_guard_obs_closure physically blocks closing any OBS lacking both workpapers.
32.4 Live Aging, Overdue Buckets, Repeat Findings & Para 51K(6) Escalations
Tracks single Observation Owner (Dept Head), live overdue buckets (Not Due | 0–30 | 31–60 | >60 Days), automated Repeat Finding detection (is_repeat_finding = TRUE on repeat entity_id + control_id), Extension Abuse (>= 2x), and immediate MD/CEO & ACB Chair Flash Alerts (Para 51K(6)).

Chapter 33: Child Action Plans (ACT), Fallback ACT-001, 100% Roll-Up & RCA
CHAPTER 33 OBJECTIVES (v2.1 ZERO-STALL UPGRADE)
5-Day Default Dept Head Fallback Child ACT (v2.1): If the Observation Owner fails to assign Child ACTs within 5 business days, auto-create default ACT-001 directly on the Dept Head tied to the 30/60/90 deadline.
100% Roll-Up & Cosmetic Closure Tracking: Block Parent OBS closure until 100% of Child ACTs close, and enforce a standardized Rejection Reason Dropdown on returned ACTs.
5-Whys Root Cause Closure: Confirm RCA-YYYY-000000001 and promote novel causes to the Master Cause Universe (CAU).
 
33.1 Parent OBS → Child ACT Workflow & 5-Day Default Dept Head Fallback (v2.1)
Once a Parent OBS is issued, the Observation Owner decomposes remediation into 1 to N Child Action Plans (ACT-YYYY-000000001) within 5 business days. Under Edition v2.1's Zero-Stall Fallback Rule:
• Automatic Fallback Child ACT-001 at Day 5: If COUNT(ACT WHERE observation_id = OBS.id) = 0 after 5 business days (coinciding with OPEN_DEEMED_ACCEPTED), the cron job automatically creates a default Child Action Plan (is_deemed_fallback_act = TRUE) assigned directly to the Observation Owner (Dept Head) with target_date = OBS.sla_due_date. This guarantees the Audit Report (AUD) can be finalized and locked on schedule, triggers OBS_LATE_ACT_ASSIGN (-10 pts) on the Dept Head's KRA scorecard, and concentrates full remediation accountability onto them until they reassign sub-tasks.
33.2 100% Roll-Up Closure Lock, MAX Target Date & Cosmetic Closure Gaps
• 100% Roll-Up Closure Lock: Parent OBS cannot close while any Child ACT remains open.
• Auto-Rolled MAX Target Date: Parent OBS.target_closure_date automatically syncs to MAX(target_date) across open Child ACTs.
• Cosmetic Closure Gap Tracking: Returning an ACT (RETURNED_OPEN) increments closure_rejection_count and mandates a standardized Rejection Reason Dropdown (INCOMPLETE_FIX, CONTROL_STILL_BYPASSABLE, INSUFFICIENT_PROOF, UNVERIFIED_POPULATION, WRONG_ENVIRONMENT_EVIDENCE), triggering -10 pts/rejection on Action Owner's KRA.
33.3 Worked 4-Action-Owner Example (OBS-001 → ACT-001 to ACT-004)
Child Action ID
Action Owner & Dept
Specific SMART Remediation Task
Target Date (<=30d)
Status
ACT-2026-000000001
DevOps Lead (IT Eng)
Implement automated CI/CD API gate blocking production deployments without Approved ITSM CR.
15-Oct-2026
VERIFIED_CLOSED
ACT-2026-000000002
InfoSec Mgr (PAM)
Revoke shared production credentials and onboard release accounts into PAM vault.
15-Oct-2026
VERIFIED_CLOSED
ACT-2026-000000003
IT Gov Mgr (IT Gov)
Revise Change Mgmt SOP to mandate post-facto CAB review within 24h for hotfixes.
10-Oct-2026
VERIFIED_CLOSED
ACT-2026-000000004
CBS Vendor Mgr (CBS)
Configure daily reconciliation script comparing CBS prod changes against ITSM tickets.
25-Oct-2026
OPEN (Overdue)
 
33.4 Root Cause Analysis (RCA-YYYY-000000001) & Cause Universe Promotion
Every Parent OBS links to a 5-Whys Root Cause Analysis (RCA) cross-checked against planned CAU, with one-click [ Promote to Master Cause Universe ] minting a new CAU-YYYY-000000001 for novel systemic vulnerabilities.

Chapter 34: Universal Blocker-Shift (BLK), 5-Role HR Scorecard (KRA), 100-Pt Rating & Reports
CHAPTER 34 OBJECTIVES
Universal Blocker-Shift (BLK): Ensure ZERO employee across all 5 roles is penalized for an external dependency they do not control when a Verified Blocker Escalation is logged on time.
Dual TAT + 4-Category Gap KRA Engine: Combine timestamps (TAT) with 4 structured Gap Categories into a Quarterly 5-Role HR Consequence Scorecard (KRA-YYYY-000000001).
100-Point Audit Rating & Unified AUD Reports: Compute 0–100 Audit Scores (54.00/100 H benchmark), feed Param (1) closed-loop, and generate AUD PPTX, DOCX, and PDF.
 
34.1 Universal Blocker-Shift Engine (BLK) — Zero Unfair Dependency Penalties
Role
Hidden Dependency Trap
Universal Blocker-Shift Software Guardrail (BLK-YYYY-000000001)
1. Audit SPOC
Waiting on Control Owner / Co-SPOC for IND logs.
Logs BLK >= 48 hrs before IND due_date → SPOC penalty = 0 (Safe Harbor); -10 pt penalty shifts to stalling Control Owner.
2. Control Owner
Control failed due to unfunded tool/budget (ToD Design Gap).
Automatic CHK split: ToE_Operating penalizes Control Owner; ToD_Design routes strictly to Risk Owner.
3. Risk Owner
None—owns budget, SOP design & unit risk appetite.
No Safe Harbor for Design Gaps. Risk Owner owns all ToD failures, unmapped STD clauses & Audit Scores < 60.
4. Observation Owner
Lagging Child ACT sits in another reporting department.
Penalized ONLY for internal dept ACTs OR failing to log external slippage BLK >= 7 days before 30/60/90 SLA breach.
5. Action Owner
Waiting on Procurement / Vendor / InfoSec dependency.
Logs Verified Dependency Blocker (BLK) with proof → Action Owner SLA clock pauses; penalty shifts to blocking team.
 
34.2 Dual TAT + 4-Category Gap Tracking & 5-Role HR Consequence Scorecard (KRA)
Gap Category
Exact Database Trigger
Objective Metric Tracked
Accountable Role
1. Control Design Gap
CHK (ToD_Design + FAIL) OR STD clause with 0 CSM controls
Failed ToD Checks + Unmapped Mandatory Clauses + Audit Score < 60
Risk Owner
2. Control Operating Gap
CHK (ToE_Operating + FAIL) OR OBS (High / Repeat)
Exception Ratio, High ToE OBS Count, and Repeat Finding Count
Control Owner
3. Evidence / Data Quality Gap
IND CLARIFICATION_NEEDED + Rejection Reason dropdown
indent_rejection_count (CONTROL_OWNER_BAD_DATA vs SPOC_NO_BASIC_CHECK)
Control Owner or SPOC
4. Cosmetic Closure Gap
ACT RETURNED_OPEN + Closure Rejection dropdown
closure_rejection_count & First-Time-Right Closure % (>= 2 triggers KRI)
Action Owner
 
Worked Management & HR Benchmark — IT Change Management (AUD-2026-000000001 / CTR-2026-000000001, 0 blockers logged):
Role (Real Bank Title)
Own Controllable Failure (Zero External Dependency)
Base
Deduction
Final KRA
HR Appraisal / Bonus Impact
1. Audit SPOC (IT Coord)
Sat on 2 Indents 4d before routing (-20) + unescalated overdue IND-001 (-10).
100
-30
70
-5% Bonus (Meets Exp Cap)
2. Control Owner (Release Mgr)
3 unapproved CAB bypasses (1 High ToE: -20, 1 Repeat: -15) + IND-001 7d late (-10).
100
-45
55
-15% Bonus (Needs Imp Cap)
3. Risk Owner (CIO / IT Infra)
Unfunded CI/CD gate (1 High ToD Design Gap: -20) + Audit Score 54 < 60 (-30).
100
-50
50
-15% Bonus + ACB Defense
4. Obs Owner (Head – IT)
Delayed ACT assign 8d (-10), breached 30d High SLA (-30), 2 ext (-20), unescalated (-10).
100
-70
30
-25% Hold / Malus + ACB Named
5. Action Owner (DevOps Lead)
Missed ACT-001 target by 15d with 0 blockers (-25) + 2 rejected closure proofs (-20).
100
-45
55
-15% Bonus (Needs Imp Cap)
 
34.3 Pure-Numeric 100-Point Audit Rating, Caps & Closed-Loop Param (1) Sync
Formula: Final Audit Score = MAX(0.00, 100.00 - [ (N_High x 15.00) + (N_Med x 5.00) + (N_Low x 1.00) + (N_Repeat x 5.00) + MIN(25.00, CHK_Failure_Pct x 0.50) ]). Anti-Dilution Caps: >= 1 High OBS caps Rating at M; >= 3 High OBS caps Rating at H. IT Change Management Benchmark: 100.00 - (30 + 5 + 1 + 5 + 5) = 54.00 / 100 → Rating H (Unsatisfactory), syncing Param (1) = Score 3.
34.4 4-Section Report Layout & Interactive View → PPTX / DOCX / PDF Export
Strictly numbered AUD-YYYY-000000001 (zero RPT series), exporting AUD-2026-000000001_Executive_Summary.pptx, _Audit_Report.docx, and SHA-256 stamped _Audit_Report.pdf (logged as EXPORT in LOG).

Chapter 35: Volume 6 PostgreSQL Database Schema & REST API Contracts (v2.1)
CHAPTER 35 OBJECTIVES (v2.1)
Zero-Stall OBS & ACT DDL: Add OPEN_DEEMED_ACCEPTED status & deemed_accepted_at_utc on observations, and is_deemed_fallback_act on action_plans.
Complete Locks & Views: Include triggers for Strict 30/60/90 SLA, 100% Child ACT Roll-Up, Dual Workpapers, compute_audit_report_rating(), and vw_hr_consequence_scorecard.
 
35.1 PostgreSQL DDL: OBS (Deemed Accepted), ACT (Fallback), BLK, KRA & Exports
Listing 35.1 — PostgreSQL DDL for OBS (v2.1 Deemed Accepted), ACT (Fallback), BLK & KRA
-- 1. Parent Observations (OBS-YYYY-000000001) — v2.1 OPEN_DEEMED_ACCEPTED & Strict 30/60/90 SLA
CREATE TABLE observations (
   id                        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id                CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('OBS'),
   audit_id                  BIGINT       NOT NULL REFERENCES audits(id),
   entity_id                 BIGINT       NOT NULL REFERENCES auditable_entities(id),
   primary_checklist_id      BIGINT       NOT NULL REFERENCES audit_checklists(id),
   control_id                BIGINT       NULL REFERENCES control_universe(id),
   risk_id                   BIGINT       NOT NULL REFERENCES risk_universe(id),
   cause_id                  BIGINT       NULL REFERENCES cause_universe(id),
   observation_title         VARCHAR(220) NOT NULL,
   observation_type          VARCHAR(40)  NOT NULL CHECK (observation_type IN (
                                 'Control_Design_Gap', 'Control_Operating_Failure',
                                 'Regulatory_RBI_Non_Compliance', 'IT_Cyber_Vulnerability',
                                 'Process_Policy_Gap', 'Documentation_Hygiene'
                             )),
   observation_theme         VARCHAR(80)  NOT NULL,
   criteria_text             TEXT         NOT NULL,
   condition_text            TEXT         NOT NULL,
   report_risk_statement     TEXT         NOT NULL,
   report_impact_breakdown   TEXT         NOT NULL,
   recommendation_text       TEXT         NOT NULL,
   severity_rating_hml       CHAR(1)      NOT NULL CHECK (severity_rating_hml IN ('H','M','L')),
   residual_risk_score       SMALLINT     NOT NULL CHECK (residual_risk_score BETWEEN 1 AND 9),
   is_repeat_finding         BOOLEAN      NOT NULL DEFAULT FALSE,
   prior_obs_id              BIGINT       NULL REFERENCES observations(id),
   immediate_acb_escalation  BOOLEAN      NOT NULL DEFAULT FALSE,
   department_name           VARCHAR(120) NOT NULL,
   observation_owner_name    VARCHAR(150) NOT NULL,
   observation_owner_email   VARCHAR(180) NOT NULL,
   management_comments       TEXT         NULL,
   issued_date               DATE         NOT NULL DEFAULT CURRENT_DATE,
   sla_due_date              DATE         NOT NULL, -- Auto-set: issued_date + 30/60/90d from MTH
   target_closure_date       DATE         NULL,
   sla_exception_approved    BOOLEAN      NOT NULL DEFAULT FALSE,
   sla_exception_reason      TEXT         NULL,
   act_assigned_at_utc       TIMESTAMPTZ  NULL,
   deemed_accepted_at_utc    TIMESTAMPTZ  NULL, -- Stamped at +5 business days if Obs Owner silent
   extension_count           SMALLINT     NOT NULL DEFAULT 0,
   status                    VARCHAR(30)  NOT NULL DEFAULT 'DRAFT' CHECK (status IN (
                                 'DRAFT', 'OPEN', 'OPEN_DEEMED_ACCEPTED',
                                 'REMEDIATION_SUBMITTED', 'VERIFIED_CLOSED', 'REOPENED'
                             )),
   closed_by_user_id         BIGINT       NULL REFERENCES users_and_roles(id),
   closed_at_utc             TIMESTAMPTZ  NULL,
   custom_fields_data        JSONB        NOT NULL DEFAULT '{}'::jsonb,
   created_at_utc            TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 2. Child Action Plans (ACT-YYYY-000000001) — v2.1 Default Dept Head Fallback + Cosmetic Rejections
CREATE TABLE action_plans (
   id                             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id                     CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('ACT'),
   observation_id                 BIGINT       NOT NULL REFERENCES observations(id),
   audit_id                       BIGINT       NOT NULL REFERENCES audits(id),
   action_title                   VARCHAR(220) NOT NULL,
   management_action_plan         TEXT         NOT NULL,
   action_owner_name              VARCHAR(150) NOT NULL,
   action_owner_email             VARCHAR(180) NOT NULL,
   action_department              VARCHAR(120) NOT NULL,
   is_deemed_fallback_act         BOOLEAN      NOT NULL DEFAULT FALSE, -- TRUE if auto-created at Day 5 on Dept Head
   original_target_date           DATE         NOT NULL,
   target_date                    DATE         NOT NULL,
   extension_count                SMALLINT     NOT NULL DEFAULT 0,
   closure_rejection_count        SMALLINT     NOT NULL DEFAULT 0,
   last_closure_rejection_reason  VARCHAR(40)  NULL CHECK (last_closure_rejection_reason IN (
                                      'INCOMPLETE_FIX', 'CONTROL_STILL_BYPASSABLE',
                                      'INSUFFICIENT_PROOF', 'UNVERIFIED_POPULATION',
                                      'WRONG_ENVIRONMENT_EVIDENCE'
                                  )),
   sla_paused_by_blocker_id       BIGINT       NULL,
   status                         VARCHAR(35)  NOT NULL DEFAULT 'OPEN' CHECK (status IN (
                                      'OPEN', 'IN_PROGRESS', 'SUBMITTED_FOR_AUDIT_VERIFICATION',
                                      'RETURNED_OPEN', 'VERIFIED_CLOSED'
                                  )),
   verified_by_user_id            BIGINT       NULL REFERENCES users_and_roles(id),
   verified_at_utc                TIMESTAMPTZ  NULL,
   custom_fields_data             JSONB        NOT NULL DEFAULT '{}'::jsonb,
   created_at_utc                 TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 3. Universal Blocker-Shift Engine (BLK) & Quarterly 5-Role HR Consequence Scorecards (KRA)
CREATE TABLE blocker_escalations (
   id                        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id                CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('BLK'),
   audit_id                 BIGINT       NOT NULL REFERENCES audits(id),
   target_table              VARCHAR(25)  NOT NULL CHECK (target_table IN ('audit_indents','observations','action_plans')),
   target_record_id          BIGINT       NOT NULL,
   target_display_id        CHAR(18)     NOT NULL,
   reporter_role             VARCHAR(25)  NOT NULL CHECK (reporter_role IN ('AUDIT_SPOC','OBSERVATION_OWNER','ACTION_OWNER')),
   reporter_email            VARCHAR(180) NOT NULL,
   blocking_party_email      VARCHAR(180) NOT NULL,
   blocking_department       VARCHAR(120) NOT NULL,
   blocker_reason            TEXT         NOT NULL,
   proof_evidence_file_id    BIGINT       NULL REFERENCES evidence_files(id),
   logged_before_sla_hours   INT          NOT NULL,
   verification_status       VARCHAR(20)  NOT NULL DEFAULT 'PENDING_AUDIT' CHECK (verification_status IN ('PENDING_AUDIT','VERIFIED_SHIFTED','REJECTED_INVALID')),
   verified_by_user_id       BIGINT       NULL REFERENCES users_and_roles(id),
   verified_at_utc           TIMESTAMPTZ  NULL,
   created_at_utc            TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE hr_consequence_scorecards (
   id                        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id                CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('KRA'),
   financial_year            VARCHAR(12)  NOT NULL,
   quarter                   CHAR(2)      NOT NULL CHECK (quarter IN ('Q1','Q2','Q3','Q4')),
   methodology_id            BIGINT       NOT NULL REFERENCES rbia_methodology_versions(id),
   employee_email            VARCHAR(180) NOT NULL,
   employee_name             VARCHAR(150) NOT NULL,
   department_name           VARCHAR(120) NOT NULL,
   accountable_role          VARCHAR(25)  NOT NULL CHECK (accountable_role IN ('AUDIT_SPOC','CONTROL_OWNER','RISK_OWNER','OBSERVATION_OWNER','ACTION_OWNER')),
   base_kra_score            NUMERIC(5,2) NOT NULL DEFAULT 100.00,
   tat_delay_deduction       NUMERIC(5,2) NOT NULL DEFAULT 0.00,
   gap_failure_deduction     NUMERIC(5,2) NOT NULL DEFAULT 0.00,
   blocker_shifted_in_pts    NUMERIC(5,2) NOT NULL DEFAULT 0.00,
   safe_harbor_protected_cnt SMALLINT     NOT NULL DEFAULT 0,
   final_kra_score           NUMERIC(5,2) NOT NULL,
   appraisal_rating_cap      VARCHAR(80)  NOT NULL,
   bonus_deduction_pct       NUMERIC(5,2) NOT NULL,
   hold_malus_flag           BOOLEAN      NOT NULL DEFAULT FALSE,
   breach_breakdown_json     JSONB        NOT NULL,
   is_locked_for_hr          BOOLEAN      NOT NULL DEFAULT FALSE,
   locked_by_hia_id          BIGINT       NULL REFERENCES users_and_roles(id),
   locked_at_utc             TIMESTAMPTZ  NULL,
   UNIQUE (financial_year, quarter, employee_email, accountable_role)
);

CREATE TABLE root_cause_analyses (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id               CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('RCA'),
   audit_id                 BIGINT       NOT NULL REFERENCES audits(id),
   observation_id          BIGINT       NOT NULL UNIQUE REFERENCES observations(id),
   planned_cause_id         BIGINT       NULL REFERENCES cause_universe(id),
   confirmed_rca_category   VARCHAR(30)  NOT NULL CHECK (confirmed_rca_category IN ('System_IT','Process','People','Third_Party_BC','Governance')),
   five_whys_analysis       TEXT         NOT NULL,
   confirmed_rca_statement  TEXT         NOT NULL,
   matches_planned_cause    BOOLEAN      NOT NULL DEFAULT TRUE,
   promoted_to_cause_id     BIGINT       NULL REFERENCES cause_universe(id),
   created_at_utc           TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE report_exports (
   id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   audit_id            BIGINT       NOT NULL REFERENCES audits(id),
   audit_display_id    CHAR(18)     NOT NULL,
   export_format       VARCHAR(15)  NOT NULL CHECK (export_format IN ('EXEC_PPTX','REPORT_DOCX','REPORT_PDF')),
   file_name           VARCHAR(220) NOT NULL,
   storage_s3_url      TEXT         NOT NULL,
   sha256_hash         CHAR(64)     NOT NULL,
   generated_by_id     BIGINT       NOT NULL REFERENCES users_and_roles(id),
   generated_at_utc    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
 
35.2 PostgreSQL Triggers: 30/60/90 SLA, 100% ACT Roll-Up & Dual Workpaper Lock
Listing 35.2 — Database Triggers Enforcing Strict 30/60/90 SLA, 100% Child ACT Closure & Dual Workpapers
CREATE OR REPLACE FUNCTION enforce_strict_30_60_90_sla()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
   IF NEW.target_closure_date IS NOT NULL
      AND NEW.target_closure_date > NEW.sla_due_date
      AND (NEW.sla_exception_approved = FALSE OR LENGTH(COALESCE(NEW.sla_exception_reason,'')) < 50) THEN
       RAISE EXCEPTION 'STRICT_SLA_VIOLATION: Target date % exceeds locked 30/60/90 SLA due date % for %.',
           NEW.target_closure_date, NEW.sla_due_date, NEW.display_id;
   END IF;
   RETURN NEW;
END;
$$;
CREATE TRIGGER trg_enforce_obs_sla BEFORE INSERT OR UPDATE OF target_closure_date ON observations
   FOR EACH ROW EXECUTE FUNCTION enforce_strict_30_60_90_sla();

CREATE OR REPLACE FUNCTION guard_observation_closure()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE v_total_acts INT; v_open_acts INT; v_raising_wp INT; v_closure_wp INT;
BEGIN
   IF NEW.status = 'VERIFIED_CLOSED' AND OLD.status <> 'VERIFIED_CLOSED' THEN
       SELECT COUNT(*), COUNT(*) FILTER (WHERE status <> 'VERIFIED_CLOSED')
       INTO v_total_acts, v_open_acts FROM action_plans WHERE observation_id = NEW.id;
       IF v_total_acts = 0 OR v_open_acts > 0 THEN
           RAISE EXCEPTION 'OBS_CLOSURE_LOCK: % cannot close while % of % Child ACTs remain open.', NEW.display_id, v_open_acts, v_total_acts;
       END IF;
       SELECT COUNT(*) INTO v_raising_wp FROM evidence_files WHERE linked_table='observations' AND linked_record_id=NEW.id AND workpaper_category='RAISING_WORKPAPER';
       SELECT COUNT(*) INTO v_closure_wp FROM evidence_files WHERE linked_table='observations' AND linked_record_id=NEW.id AND workpaper_category='CLOSURE_WORKPAPER';
       IF v_raising_wp = 0 OR v_closure_wp = 0 THEN
           RAISE EXCEPTION 'DUAL_WORKPAPER_LOCK: Both Raising & Closure Workpapers mandatory before closing %.', NEW.display_id;
       END IF;
   END IF;
   RETURN NEW;
END;
$$;
CREATE TRIGGER trg_guard_obs_closure BEFORE UPDATE ON observations
   FOR EACH ROW EXECUTE FUNCTION guard_observation_closure();

CREATE OR REPLACE FUNCTION sync_obs_max_target_date()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE v_max_dt DATE;
BEGIN
  SELECT COALESCE(MAX(target_date) FILTER (WHERE status <> 'VERIFIED_CLOSED'), MAX(target_date))
   INTO v_max_dt FROM action_plans WHERE observation_id = NEW.observation_id;
   UPDATE observations SET target_closure_date = v_max_dt WHERE id = NEW.observation_id;
   RETURN NEW;
END;
$$;
CREATE TRIGGER trg_sync_obs_target_date AFTER INSERT OR UPDATE OF target_date, status ON action_plans
   FOR EACH ROW EXECUTE FUNCTION sync_obs_max_target_date();
 
35.3 PostgreSQL Function & View: 100-Pt Rating & HR Consequence Scorecard
Listing 35.3 — 100-Point Audit Rating Function & Quarterly HR Consequence Export View
CREATE OR REPLACE FUNCTION compute_audit_report_rating(p_audit_id BIGINT)
RETURNS VOID LANGUAGE plpgsql AS $$
DECLARE
   v_n_high INT; v_n_med INT; v_n_low INT; v_n_repeat INT;
   v_total_chk INT; v_failed_chk INT; v_chk_fail_pct NUMERIC(5,2) := 0.00;
   v_penalty NUMERIC(6,2); v_final_score NUMERIC(5,2); v_rating CHAR(1);
BEGIN
   SELECT COUNT(*) FILTER (WHERE severity_rating_hml = 'H'),
          COUNT(*) FILTER (WHERE severity_rating_hml = 'M'),
          COUNT(*) FILTER (WHERE severity_rating_hml = 'L'),
          COUNT(*) FILTER (WHERE is_repeat_finding = TRUE)
   INTO v_n_high, v_n_med, v_n_low, v_n_repeat
   FROM observations WHERE audit_id = p_audit_id AND status <> 'DRAFT';

   SELECT COUNT(*) FILTER (WHERE test_result IN ('PASS','FAIL')),
          COUNT(*) FILTER (WHERE test_result = 'FAIL')
   INTO v_total_chk, v_failed_chk FROM audit_checklists WHERE audit_id = p_audit_id;

   IF v_total_chk > 0 THEN
       v_chk_fail_pct := ROUND((v_failed_chk::NUMERIC / v_total_chk::NUMERIC) * 100.00, 2);
   END IF;

   v_penalty := (v_n_high * 15.00) + (v_n_med * 5.00) + (v_n_low * 1.00)
              + (v_n_repeat * 5.00) + LEAST(25.00, ROUND(v_chk_fail_pct * 0.50, 2));
   v_final_score := GREATEST(0.00, 100.00 - v_penalty);

   v_rating := CASE WHEN v_final_score >= 80.00 THEN 'L'
                    WHEN v_final_score >= 60.00 THEN 'M' ELSE 'H' END;
   IF v_n_high >= 3 THEN v_rating := 'H';
   ELSIF v_n_high >= 1 AND v_rating = 'L' THEN v_rating := 'M'; END IF;

   UPDATE audits SET total_penalty_deducted = v_penalty,
                     final_audit_score = v_final_score,
                     overall_audit_rating = v_rating WHERE id = p_audit_id;
END;
$$;

CREATE OR REPLACE VIEW vw_hr_consequence_scorecard AS
SELECT
   k.display_id AS kra_id, k.financial_year, k.quarter,
   k.employee_name, k.employee_email, k.department_name, k.accountable_role,
   k.base_kra_score, k.tat_delay_deduction, k.gap_failure_deduction,
   k.blocker_shifted_in_pts, k.safe_harbor_protected_cnt,
   k.final_kra_score, k.appraisal_rating_cap, k.bonus_deduction_pct,
   k.hold_malus_flag, k.is_locked_for_hr
FROM hr_consequence_scorecards k
ORDER BY k.financial_year DESC, k.quarter DESC, k.final_kra_score ASC;
 
35.4 REST API Endpoint Registry & BLK / KRA JSON Payloads
HTTP Method & Endpoint
Allowed Roles
Action & Validation Behavior
PUT /api/v1/audits/{id}/risks/{atr_id}/residual
Audit_Mgr, Auditor
Computes Residual M x F; enforces Anti-Override Lock if linked CHK failed.
POST /api/v1/observations
Audit_Mgr, Auditor
Creates Parent OBS; auto-sets 30/60/90 sla_due_date, Raising WP & repeat check.
POST /api/v1/observations/{id}/actions
Obs Owner / Auditor
Creates Child ACT; enforces 30/60/90 SLA cap; syncs Parent MAX target_date.
PATCH /api/v1/actions/{act_id}/verify
Audit_Mgr, HIA_CAE
Closes ACT or sets RETURNED_OPEN (requiring Cosmetic Rejection Reason dropdown).
POST /api/v1/blockers
SPOC / Obs / Action Owner
Logs BLK-YYYY-000000001 with proof file; queues for Audit Manager verification.
PATCH /api/v1/blockers/{blk_id}/verify
Audit_Mgr, HIA_CAE
Sets VERIFIED_SHIFTED (pauses reporter SLA & shifts penalty) or REJECTED_INVALID.
POST /api/v1/consequence-scorecard/generate
HIA_CAE
Runs 5-Role TAT + 4-Gap KRA engine across quarter, maps kra_penalty_bands, locks KRA.
GET /api/v1/consequence-scorecard/export
HIA_CAE, ACB_Board
Exports locked Quarterly HR Consequence Scorecard (CSV/PDF); logs EXPORT.
POST /api/v1/audits/{id}/finalize-lock
HIA_CAE
Computes 100-Pt Rating, locks AUD (even with OPEN_DEEMED_ACCEPTED OBS), syncs ENT & Param (1).
 

Chapter 36: Volume 6 QA & UAT Acceptance Test Suite (v2.1)
CHAPTER 36 OBJECTIVES (v2.1)
Sprint 6 Exit Gate (v2.1): Validate Residual Lock, 30/60/90 SLA Lock, 5-Day Deemed OBS Acceptance, Default Dept Head Fallback ACT-001, Universal Blocker-Shift (BLK), Cosmetic Rejections, 5-Role HR KRA Scorecard, 100-Pt Rating & AUD Reports.
 
36.1 Staging Preconditions & IT Change Management Closure Seed
Use AUD-2026-000000001 from Volume 5 v2.1 with KNF-nominated 5-Role owners, 40 CHKs (36 PASS, 4 FAIL), and locked 30/60/90 SLAs & KRA Penalty Bands.
36.2 Formal QA/UAT Acceptance Test Matrix (25 Test Cases)
Test ID
Module
Test Scenario & Input Action
Expected System Result (Pass Criteria)
UAT-V6-01
Residual Passed
Compute Residual Risk on RSK-002 (Inherent 2x2=4) after CTR-002 PASSED.
Residual drops to 2x1=2 (Cell S1 White).
UAT-V6-02
Anti-Override Lock
Attempt to lower RSK-001 Residual Frequency from 3 to 1 while CHK-001 = FAIL.
API rejects with HTTP 422 RESIDUAL_LOCK_FAILED_CONTROL; stays 3x3=9 (P1).
UAT-V6-03
Strict 30/60/90 SLA
Create High (H), Med (M), Low (L) OBS; inspect auto-calculated sla_due_date.
Sets +30d for H, +60d for M, +90d for L automatically from locked MTH.
UAT-V6-04
SLA Breach Guard
Attempt to set High OBS target date to +45 days without HIA Exception Override.
PostgreSQL trg_enforce_obs_sla aborts with STRICT_SLA_VIOLATION.
UAT-V6-05
5-Day Deemed OBS
Leave issued OBS-002 unacknowledged for 6 business days; run cron job.
Flips to OPEN_DEEMED_ACCEPTED; stamps comment; 30d SLA clock runs uninterrupted.
UAT-V6-06
Fallback ACT-001
Inspect Child ACTs on OBS-002 after 5-day Deemed Acceptance triggers.
Auto-creates default ACT-001 (is_deemed_fallback_act=TRUE) on Dept Head; deducts -10 KRA.
UAT-V6-07
Zero-Stall Finalize
HIA clicks [ Finalize & Lock Audit Report ] while OBS-002 is OPEN_DEEMED_ACCEPTED.
Report locks cleanly on schedule; AUD PDF notes Deemed Accepted status.
UAT-V6-08
Raising Workpaper
Attempt to issue OBS-001 without any RAISING_WORKPAPER attached.
Blocked with HTTP 400 RAISING_WORKPAPER_REQUIRED.
UAT-V6-09
Repeat & Para 51K(6)
Raise High OBS-001 on repeat (ENT-012, CTR-001) with immediate_acb_escalation.
Auto-flags is_repeat_finding=TRUE; dispatches Flash Alert to MD & ACB Chair.
UAT-V6-10
4 Child Actions
Spawn ACT-001 to ACT-004 under OBS-001 across 4 Action Owners.
All 4 mint CHAR(18) ACT IDs; MAX target date auto-rolls onto Parent OBS.
UAT-V6-11
Cosmetic Rejection
Auditor returns ACT-001 (RETURNED_OPEN) without dropdown, then with INCOMPLETE_FIX.
Blank rejected (HTTP 400); valid enum increments closure_rejection_count.
UAT-V6-12
100% Roll-Up Lock
Close ACT-001..003 (leaving ACT-004 OPEN); attempt to close Parent OBS-001.
PostgreSQL trigger aborts with OBS_CLOSURE_LOCK (1 of 4 open).
UAT-V6-13
Dual Workpaper Lock
Close ACT-004, then attempt to close OBS-001 WITHOUT Closure Workpaper.
PostgreSQL trigger aborts with DUAL_WORKPAPER_LOCK.
UAT-V6-14
Clean OBS Closure
Attach approved CLOSURE_WORKPAPER (SHA-256) and close OBS-001.
OBS-001 transitions to VERIFIED_CLOSED; closed_at_utc & APPROVE logged.
UAT-V6-15
BLK SPOC Shift
SPOC logs BLK 50h before IND-001 due date; Audit Mgr verifies VERIFIED_SHIFTED.
SPOC KRA deduction = 0 (Safe Harbor); -10 pts shifts to stalling Control Owner.
UAT-V6-16
BLK Action Pause
DevOps logs BLK on ACT-001 citing Procurement PO delay + ticket proof; verified.
ACT-001 SLA clock pauses; penalty shifts to Procurement.
UAT-V6-17
BLK Obs External
Head–IT logs BLK on external dept ACT-004 slippage 8 days before 30d SLA.
Observation Owner exempt from external slippage penalty.
UAT-V6-18
ToD vs ToE Routing
Fail ToD_Design CHK & ToE_Operating CHK.
KRA routes ToD (-20) strictly to Risk Owner; ToE (-20) strictly to Control Owner.
UAT-V6-19
5-Role KRA Benchmark
Run KRA engine on IT Change Mgmt failure scenario (0 blockers logged).
Exact scores: SPOC=70 (-5%), Ctrl=55 (-15%), Risk=50 (-15%), Obs=30 (-25% Hold), Act=55 (-15%).
UAT-V6-20
HR Scorecard Export
HIA locks Quarterly KRA Scorecard and exports CSV/PDF via /export.
Outputs locked vw_hr_consequence_scorecard with SHA-256 footer; EXPORT logged.
UAT-V6-21
RCA Promotion
Create RCA-001 with matches_planned_cause=FALSE; click [ Promote to CAU ].
Mints new CAU-2026-xxxxxxxxx and links promoted_to_cause_id.
UAT-V6-22
100-Pt Benchmark
Run compute_audit_report_rating() on IT Change Mgmt (2H, 1M, 1L, 1 Rep, 10% CHK).
Exact output: penalty = 46.00, final_audit_score = 54.00, rating = 'H'.
UAT-V6-23
Closed-Loop Sync
HIA finalizes AUD-2026-000000001.
Updates ENT.last_audit_date, PLI=COMPLETED, and next-cycle Param (1) = Score 3.
UAT-V6-24
PPTX/DOCX/PDF
Generate all 3 unified AUD-2026-000000001 export formats.
Generates _Executive_Summary.pptx, _Audit_Report.docx & SHA-256 _Audit_Report.pdf.
UAT-V6-25
Post-Lock Guard
Attempt to edit OBS-001 or KRA-001 after FINAL_LOCKED / is_locked_for_hr=TRUE.
API blocks mutation with HTTP 403 RECORD_LOCKED.
 
36.3 Volume 6 Engineering Sign-Off Checklist
Sign-Off Gate
Owner
Verification Criteria
Status
1. Residual, 30/60/90 & Deemed Gate
Head of Internal Audit (HIA)
Anti-override lock, 30/60/90 SLA, 5-day OPEN_DEEMED_ACCEPTED & fallback ACT-001 verified.
[  ] Pending
2. ACT Roll-Up & Blocker-Shift Gate
Lead Backend Architect
100% Roll-Up, Dual Workpapers, Cosmetic Rejections & BLK penalty-shift verified.
[  ] Pending
3. 5-Role HR KRA & 100-Pt Gate
HIA, HR & Reporting Lead
TAT + 4-Gap KRA benchmark, 54.00/100 Audit Rating & PPTX/DOCX/PDF exports verified.
[  ] Pending
4. Volume 6 UAT Gate
QA Lead
All 25 UAT-V6 test cases passed with zero Sev-1/Sev-2 defects.
[  ] Pending
 
Chapter 37: Persistent App Shell, 12-Col Grid & Drag-and-Drop Dashboard Studio (DSH)
CHAPTER 37 OBJECTIVES
Symmetric Boardroom UI: Lock a persistent 64px Dark-Navy Header (#0F294A), 48px 5-Tab Bar, and 12-column CSS Grid across all 5 tabs with zero layout shift.
Metadata-Driven Zero Hardcoding: Store every tab, KPI card, chart, and aging bucket in TAB, WGT, BKT, and LYT managed via Admin → Dashboard Studio.
Strict Reconciliation & Export: Enforce 100% KPI-to-Table reconciliation and 1-click 'Export 5-Slide ACB Pack' (PDF / PPTX).
 
37.1 Persistent Dark-Navy App Shell (#0F294A) & Single-View Tab Switching
Unified single-view web application: fixed 64px #0F294A header with Global Filters (FY, Quarter, Dept Head, Severity H/M/L) + [ Export 5-Slide ACB Pack ], fixed 48px 5-Tab Bar, and symmetric 12-column grid (4 KPIs + Analytical Charts + Full-Width Data Table).
37.2 Metadata-Driven Zero-Hardcoding Engine (TAB, WGT, BKT, LYT)
Metadata Table
18-Char Prefix
No-Code Capability Unlocked in Admin → Dashboard Studio
dashboard_tabs
TAB-YYYY-000000001
Add, rename, reorder, hide, or toggle include_in_acb_export for any portal tab.
dashboard_widgets
WGT-YYYY-000000001
Configure visual type, whitelisted SQL view, X/Y axes, H/M/L grouping, and drill-down link.
dashboard_custom_buckets
BKT-YYYY-000000001
Edit Overdue Aging day-ranges (Not Due, 0–30, 31–60, >60, or add >90 Days) and hex colors.
dashboard_user_layouts
DSH-YYYY-000000001
Stores React-Grid-Layout coordinates for Official HIA-Locked ACB Template and Personal Views.
 
37.3 Drag-and-Drop Editor: Official ACB Locked Template vs. Personal Views
Only HIA_CAE can lock the Official ACB Default Template; Audit Managers and ACB members can save personal rearranged views with a one-click [ Reset to Official ACB Default ] button.
37.4 Read-Only Data Integrity & Strict KPI-to-Table Reconciliation Rule
MANDATORY ENGINEERING GUARDRAIL: 100% KPI-TO-TABLE RECONCILIATION
Single Shared Query Source: Every KPI card MUST query the exact same filtered SQL view and WHERE clause as its bottom Accountability Data Table. Users can never manually type or override any KPI number.
 
37.5 One-Click 'Export 5-Slide ACB Pack' (PDF & PPTX) Engine
Renders all export-enabled tabs into a 16:9 widescreen PDF or editable PPTX deck stamped with SHA-256 export certification and logged as EXPORT in LOG.

Chapter 38: Complete Specification of the 5-Tab ACB Governance Portal (D1–D5)
CHAPTER 38 OBJECTIVES (v2.1)
Exact Widget Blueprint: Document every KPI card, chart, and watchlist table across Tabs 1–5 with reconciled Q3 FY 2026–27 benchmarks.
Deemed Accepted & Non-Cooperation Visibility: Surface OPEN_DEEMED_ACCEPTED observations, active BLK blockers, 30/60/90 SLA exceptions, and the locked Quarterly KRA Scorecard directly to the Board.
 
38.1 Tab 1 (D1): Observations & Aging (30/60/90 SLAs, Deemed Accepted & BLK)
Grid Zone
Widget Title & Visual Type
Reconciled Q3 Benchmark & Exact Data Logic (v2.1)
Row 1 — KPI 1–4
1. Total Open Observations
2. Open by Severity (H / M / L)
3. Overdue > 60 Days
4. Last Quarter Raised
1. 42 Active Open OBS (status IN ('OPEN','OPEN_DEEMED_ACCEPTED','REMEDIATION_SUBMITTED','REOPENED')).
2. H: 11 | M: 19 | L: 12 → Sum = 42.
3. 7 High-Aging Items (4H + 2M + 1L).
4. 18 New Findings Raised in Q3.
Row 2 — Charts 1–3
1. Open OBS by Dept Head (H/M/L)
2. Overdue Aging Buckets (H/M/L)
3. Last Quarter by Type & Theme
Dept split sums to 42 (IT 12, Credit 11, Branch Ops 9, Compliance 6, Treasury 4); Aging stacked H/M/L sums to 42 against strict 30/60/90 SLAs; Q3 Themes sum to 18.
Row 3 — Table
Open Observations Aging & Accountability Tracker
Columns: OBS ID, Audit ID, Title & Theme, Dept Head, Severity Pill, Locked SLA (30/60/90d), Days Open, Overdue Bucket, Active Blocker (BLK) & 'Deemed Accepted / Non-Cooperation' Badge.
 
38.2 Tab 2 (D2): Audit Plan & 36-Month Regulatory Coverage
Displays 75% Plan Execution (36/48), 100% Cell C & Rising B/F Testing Compliance (Para 18(3)), 0 Entities Breaching 36 Months (Para 51J(3)), 14 Outsourced BC & Surprise Audits, Q1–Q4 Plan vs. Actual chart, Entity Type coverage bars, and the 36-Month Ceiling Watchlist.
38.3 Tab 3 (D3): Bank-Wide Risk Posture (A–I Matrix & Closed Audit Ratings)
Interactive 3x3 Risk Exposure Matrix (81 mapped entities across Cells A–I with Increasing ↗ trend badges), Q3 Closed Audit Report Ratings (25 audits: 3H / 8M / 14L, Avg 78.40/100), and High-Rated Audits table (AUD-00001 IT Change Mgmt 54.00/100 H, AUD-00008 58.50 H, AUD-00014 56.00 H).
38.4 Tab 4 (D4): Systemic Root Cause (RCA/CAU), Repeats & SLA Exceptions
Displays 42 Confirmed RCAs Pareto (System/IT 14, Process 11, People 9, Third-Party/BC 5, Governance 3), 4 Repeat Findings, 5 Extension Abuse (>=2x) & HIA >30/60/90 SLA Exceptions, 6 New Causes Promoted to CAU, and the Repeat/Extension/SLA Exception Watchlist.
38.5 Tab 5 (D5): RBI Compliance, Non-Cooperation Flags, Resources & KRA Lock
Displays 92% RBI AFI/MAP Verified (23/25), 2 Active Para 51K(6) Escalations, 100% Staff Tenure >= 3 Years (Para 51J(2)), ACB Locked v2.1 Methodology & Quick Link to Locked Quarterly KRA Scorecard, SFB Thematic RAG Scorecard, Audit Resource Utilization, and the strictly reconciled 4-row Open Actionables Table (plus Unacknowledged / Deemed Accepted Non-Cooperation flags).

Chapter 39: PostgreSQL Dashboard DDL, Reconciled SQL Views & REST APIs (v2.1)
39.1 PostgreSQL DDL: dashboard_tabs, widgets, custom_buckets & layouts
Listing 39.1 — PostgreSQL DDL for Metadata-Driven Drag-and-Drop Dashboard Studio (DSH)
CREATE TABLE dashboard_tabs (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   display_id              CHAR(18)     NOT NULL UNIQUE DEFAULT generate_display_id('DSH'),
   tab_order               SMALLINT     NOT NULL,
   tab_title               VARCHAR(100) NOT NULL,
   portal_type             VARCHAR(25)  NOT NULL DEFAULT 'ACB_BOARD' CHECK (portal_type IN ('ACB_BOARD','HIA_OPS')),
   is_active               BOOLEAN      NOT NULL DEFAULT TRUE,
   include_in_acb_export   BOOLEAN      NOT NULL DEFAULT TRUE,
   created_at_utc          TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE dashboard_widgets (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   tab_id                  BIGINT       NOT NULL REFERENCES dashboard_tabs(id),
   widget_title            VARCHAR(160) NOT NULL,
   widget_subtitle         VARCHAR(220) NULL,
   widget_type             VARCHAR(30)  NOT NULL CHECK (widget_type IN (
                               'KPI_CARD', 'STACKED_BAR_HML', 'STACKED_COLUMN_HML',
                               'GROUPED_BAR', 'MATRIX_3X3_AI', 'RAG_SCORECARD', 'DATA_TABLE'
                           )),
   data_source_view        VARCHAR(100) NOT NULL,
   query_config_json       JSONB        NOT NULL,
   reconciles_with_wgt_id  BIGINT       NULL REFERENCES dashboard_widgets(id),
   default_grid_x         SMALLINT     NOT NULL DEFAULT 0,
   default_grid_y          SMALLINT     NOT NULL DEFAULT 0,
   default_grid_w          SMALLINT     NOT NULL CHECK (default_grid_w BETWEEN 2 AND 12),
   default_grid_h          SMALLINT     NOT NULL CHECK (default_grid_h BETWEEN 2 AND 12),
   is_active               BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE dashboard_custom_buckets (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   bucket_group_name       VARCHAR(60)  NOT NULL,
   bucket_order            SMALLINT     NOT NULL,
   bucket_label            VARCHAR(60)  NOT NULL,
   min_days                INT          NULL,
   max_days                INT          NULL,
   badge_hex_color         CHAR(7)      NOT NULL DEFAULT '#0F294A',
   UNIQUE (bucket_group_name, bucket_order)
);

CREATE TABLE dashboard_user_layouts (
   id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
   tab_id                  BIGINT       NOT NULL REFERENCES dashboard_tabs(id),
   user_id                 BIGINT       NULL REFERENCES users_and_roles(id),
   is_official_acb_locked  BOOLEAN      NOT NULL DEFAULT FALSE,
   layout_json             JSONB        NOT NULL,
   updated_by_user_id      BIGINT       NOT NULL REFERENCES users_and_roles(id),
   updated_at_utc          TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
 
39.2 Reconciled SQL Views Powering Tabs 1–5 (Includes OPEN_DEEMED_ACCEPTED)
Listing 39.2 — Reconciled Tab 1 & Tab 3 SQL Views (v2.1 Zero-Stall Telemetry)
CREATE OR REPLACE VIEW vw_acb_tab1_open_observations AS
SELECT
   o.display_id                        AS obs_id,
   a.display_id                        AS audit_id,
   o.observation_title,
   o.observation_theme,
   o.observation_type,
   o.department_name,
  o.observation_owner_name            AS department_head,
   o.severity_rating_hml               AS severity,
   o.sla_due_date,
   o.sla_exception_approved,
   (o.status = 'OPEN_DEEMED_ACCEPTED') AS is_deemed_accepted_non_coop,
   (CURRENT_DATE - o.issued_date)      AS days_open,
   GREATEST(0, CURRENT_DATE - COALESCE(o.target_closure_date, o.sla_due_date)) AS overdue_days,
   CASE
       WHEN CURRENT_DATE <= COALESCE(o.target_closure_date, o.sla_due_date) THEN 'Not Due'
       WHEN (CURRENT_DATE - COALESCE(o.target_closure_date, o.sla_due_date)) BETWEEN 1 AND 30  THEN '0 to 30 Days'
       WHEN (CURRENT_DATE - COALESCE(o.target_closure_date, o.sla_due_date)) BETWEEN 31 AND 60 THEN '31 to 60 Days'
       ELSE 'More than 60 Days'
   END                                AS overdue_bucket,
   o.target_closure_date,
   o.is_repeat_finding,
   o.extension_count,
   EXISTS (
       SELECT 1 FROM blocker_escalations b
       WHERE b.target_table = 'observations' AND b.target_record_id = o.id
        AND b.verification_status = 'VERIFIED_SHIFTED'
   )                                   AS has_verified_blocker,
   o.issued_date
FROM observations o
JOIN audits a ON a.id = o.audit_id
WHERE o.status IN ('OPEN', 'OPEN_DEEMED_ACCEPTED', 'REMEDIATION_SUBMITTED', 'REOPENED');

CREATE OR REPLACE VIEW vw_acb_tab3_risk_posture AS
SELECT DISTINCT ON (e.id)
   e.display_id AS entity_id, e.entity_name, e.business_activity,
   era.exposure_matrix_cell, era.composite_rating,
   era.inherent_trend, era.control_trend, era.escalated_to_cell_c, era.finalized_at_utc
FROM auditable_entities e
JOIN entity_risk_assessments era ON era.entity_id = e.id AND era.status = 'HIA_FINALIZED'
WHERE e.status = 'ACTIVE'
ORDER BY e.id, era.finalized_at_utc DESC;
 
39.3 REST API Endpoint Registry & Sample JSON Payloads
HTTP Method & Endpoint
Allowed Roles
Action & Validation Behavior
GET /api/v1/dashboard/tabs/{tab_id}/render
HIA_CAE, Audit_Mgr, ACB_Board
Loads Official/Personal layout + executes reconciled SQL views with global filters.
PUT /api/v1/dashboard/tabs/{tab_id}/layout
HIA_CAE, Audit_Mgr, ACB_Board
Saves drag-and-drop layout; only HIA_CAE can lock Official ACB Template.
POST /api/v1/dashboard/studio/widgets
HIA_CAE, Sys_Admin
Creates metadata widget; validates view against strict SQL whitelist.
POST /api/v1/dashboard/export-acb-pack
HIA_CAE, Audit_Mgr, ACB_Board
Exports 5-Slide PDF/PPTX ACB Pack; stamps SHA-256 & logs EXPORT.
 

Chapter 40: Master 31-Table Relational Database Index & Zero-Stall Runbook (v2.1)
40.1 Complete Enterprise 31-Table Schema Index Across All 7 Volumes
#
Table Name
18-Char Prefix
Defined In
Primary Architectural Purpose
1
system_id_sequences
— (Engine)
Vol 1 v2 (Ch 3)
Atomic concurrency-safe XXX-YYYY-000000001 sequence counter (26 prefixes).
2
domain_whitelist
— (Config)
Vol 1 v2 (Ch 4)
Approved bank email domains for passwordless OTP & Magic Links.
3
users_and_roles
USR
Vol 1 v2 (Ch 4)
Tier-1 portal users, Chinese Wall flag, 3-yr tenure & specialist caps.
4
magic_link_tokens
— (Token)
Vol 1 v2 (Ch 4)
SHA-256 hashed Scoped Magic Links (KNF, IND, OBS, ACT, ERA, BLK).
5
otp_challenges
— (Auth)
Vol 1 v2 (Ch 4)
Salted SHA-256 6-digit OTP challenges (5–10m TTL, max 3 tries).
6
user_sessions
— (Auth)
Vol 1 v2 (Ch 4)
30-min sliding portal & scoped Auditee/Dept Head session registry.
7
immutable_audit_trail
LOG
Vol 1 v2 (Ch 5)
Year/Month partitioned, append-only, SHA-256 hash-chained log.
8
auditable_entities
ENT
Vol 2 v2 (Ch 11)
Master Audit Universe with parent-child activities & 36m ceiling.
9
rbia_methodology_versions
MTH
Vol 2 v2 (Ch 11)
Versioned ACB-locked methodology container with strict 30/60/90 SLAs.
10
risk_assessment_parameters
PRM
Vol 2 v2 (Ch 11)
9 mandatory RBI Para 22 + custom parameters & 1/2/3 rubrics.
11
lookup_thresholds
LKP
Vol 2 v2 (Ch 11)
Pure-numeric cutoffs (1.00–3.00 & 0–100 → H/M/L).
12
exposure_matrix_rules
— (A–I)
Vol 2 v2 (Ch 11)
9-cell Risk Exposure Matrix & Board 12/24/36 frequency rules.
13
kra_penalty_bands & weights
— (KRA Policy)
Vol 2 v2 (Ch 11)
ACB/HR-locked KRA bonus/appraisal cap bands & 5-role breach deductions.
14
custom_fields_config
CFD
Vol 2 v2 (Ch 11)
No-code Admin Custom Fields Builder (9 types, JSONB GIN).
15
entity_risk_assessments
ERA
Vol 3 v2 (Ch 17)
Macro Para 22 assessment output, dynamic trends & B/F escalation.
16
entity_parameter_scores
EPS
Vol 3 v2 (Ch 17)
Debate-proof raw MIS metrics, Yes/No checklists & evidence hashes.
17
annual_audit_plans
PLN
Vol 3 v2 (Ch 17)
ACB-approved Financial Year Annual Audit Plan & capacity budget.
18
audit_plan_items
PLI
Vol 3 v2 (Ch 17)
Individual Q1–Q4 scheduled audits enforcing 36m ceiling & BCs.
19
cause_universe (+ CRM)
CAU
Vol 4 v2 (Ch 23)
Master Cause Universe & Many-to-Many Cause-Risk bridge.
20
risk_universe (+ RCM)
RSK
Vol 4 v2 (Ch 23)
Master Risk Universe (Bow-Tie generated statement) & RCM bridge.
21
control_universe (+ CIM/CCM)
CTR
Vol 4 v2 (Ch 23)
3D Master Control Library with pgvector embeddings & bridges.
22
master_indents & checklists
IND / CHK
Vol 4 v2 (Ch 23)
Reusable Master PBC Indent & ToD/ToE/Substantive CHK templates.
23
standards_library & CSM
STD / CSM
Vol 4 v2 (Ch 23)
'Test Once, Comply Many' standards clauses & CTR crosswalk.
24
regulatory_ingestion_jobs/stg
ING
Vol 4 v2 (Ch 23)
5-step AI Regulatory-to-CRCIC Ingestion & Human staging workbench.
25
prioritisation_matrix_rules
— (P1–S4)
Vol 5 v2.1 (Ch 29)
RBI Para 51K(5)(ii) 9-cell M x F rules with Score=3 tie-breaker.
26
audits (+ ATA/ATC/ATR/ATCR)
AUD
Vol 5 v2.1 (Ch 29)
Unified Engagement & Report, 5-Role Owners & 48h Wrong-Tag revert.
27
audit_kickoff_nominations & co_spocs
KNF
Vol 5 v2.1 (Ch 29)
Dept Head Kickoff (Hour-73 DEEMED_FALLBACK) & Primary/Co-SPOCs.
28
audit_indents, checklists & files
IND / CHK
Vol 5 v2.1 (Ch 29)
Fieldwork with SPOC Safe-Harbor, Data Quality Rejections & SHA-256 Vault.
29
observations, action_plans, rca
OBS/ACT/RCA
Vol 6 v2.1 (Ch 35)
30/60/90 OBS (5-Day Deemed Accepted), Fallback ACT-001, 100% Lock & Dual WPs.
30
blocker_escalations & hr_scorecards
BLK / KRA
Vol 6 v2.1 (Ch 35)
Universal Blocker-Shift Engine & Quarterly 5-Role HR KRA Scorecards.
31
dashboard_tabs/wgt/bkt/lyt
DSH
Vol 7 v2.1 (Ch 39)
Metadata-driven Drag-and-Drop 5-Tab ACB Governance Portal.
 
40.2 End-to-End Foreign-Key Lineage & v2.1 Accountability Spine
THE UNBROKEN ZERO-STALL SFB RBIA RELATIONAL SPINE (EDITION v2.1)
Setup & Policy Locks: MTH (ACB Lock: Weights + 30/60/90 SLAs + HR KRA Bands) + ENT → ERA / EPS (Para 22 → Cell A–I) → PLN / PLI (12/24/36 Plan).
Libraries & AI: ING (AI Circular Upload) → STD ↔ CSM ↔ CTR ↔ RSK ↔ CAU + Master IND / CHK.
Zero-Stall Kickoff & Fieldwork: PLI → AUD → KNF (Dept Head Nomination OR Hour-73 DEEMED_FALLBACK + 48h Wrong-Tag Revert) → ATR (P1–S4) → IND (24h Routing + Safe-Harbor + Rejections) → CHK (ToD / ToE / Substantive + SHA-256).
Zero-Stall Closure & Consequence: ATR (Residual Lock) → OBS (Strict 30/60/90 SLA, 5-Day OPEN_DEEMED_ACCEPTED, Dual WPs) → ACT (1-to-Many Fixers OR Day-5 Dept Head Fallback ACT-001, 100% Roll-Up, Cosmetic Rejections) + BLK (Universal Blocker-Shift) + RCA → 100-Pt Rating + Quarterly HR KRA Scorecard (KRA).
Oversight & Assurance: Live Reconciled SQL Views → 5-Tab Drag-and-Drop ACB Portal (D1–D5) + Immutably hash-chained LOG (10–100 Yr WORM).
 
40.3 Production Runbook: Zero-Stall 4-Hourly Fallback Cron & 100-Yr WORM
• Zero-Stall Automated 4-Hourly Fallback Cron (v2.1): (a) Scans PENDING_DEPT_HEAD KNF records: fires 48h reminders and at Hour 73 flips status → DEEMED_FALLBACK (auto-rolling prior owners or assigning Dept Head as SPOC/Risk/Control Owner, logging DEEMED_OWNERSHIP & alerting CXO/HIA); (b) Scans wrong_tagging_flagged = TRUE records past 48 hours and auto-reverts interim ownership to Dept Head; (c) Scans issued OBS past 5 business days without response, flips status → OPEN_DEEMED_ACCEPTED, stamps auto-comment, and spawns default fallback Child ACT-001 on the Dept Head.
• Nightly Governance & WORM Archival Jobs: 00:05 UTC — ENT 36-Month ceiling & OBS/ACT 30/60/90 aging; 01:00 UTC — LOG SHA-256 chain integrity verification; 02:00 UTC — Overdue IND/ACT reminders; Monthly — Auto-create next 3 months of LOG partitions and archive partitions > 36 months to S3 Object Lock WORM (RPO <= 5m, RTO <= 30m).

Chapter 41: End-to-End Master UAT Benchmark (AUD-2026-000000001) & Go-Live Gate
41.1 10-Stage Golden Thread: IT Change Management End-to-End Walkthrough (v2.1)
Stage
Volume
Exact Action Executed
Verified System Output
1
Vol 1 v2
HIA logs in via Whitelisted Email + 6-Digit OTP; zero passwords exist.
Session established (30m timeout); AUTH_EVENT hash-chained in LOG-000000001.
2
Vol 2 v2
Create ENT-012 (IT Change Mgmt); ACB-Lock MTH-001 (Weights, 30/60/90 SLAs & KRA Bands).
Both axes = 100.00%; DB triggers lock PRM, LKP, 30/60/90 SLAs & KRA rules.
3
Vol 3 v2
Score Para 22 Inherent (2.65 H) & Control (2.10 M); auto-generate PLN-001.
Lands in Cell B (VH, 12m); Control Increasing trend escalates to Tier 1 (100% Testing).
4
Vol 4 v2
Ingest RBI SFB Tech Directions & ISO A.8.32 via AI ING; pgvector links A.8.32 to CTR-001.
0 duplicate controls created; ISO 27001 & RBI crosswalk active via CSM.
5
Vol 5 v2.1
Launch AUD-001; send KNF-001 to Dept Head (or trigger Hour-73 DEEMED_FALLBACK if silent).
Primary/Co-SPOC, Risk & Control Owners active with zero delay; RSK-001 lands in P1 (9/9).
6
Vol 5 v2.1
SPOC routes IND-001 within 24h; Control Owner delivers CBS CSV (SHA-256); 40 CHKs tested.
Manager approves P1 workpaper; CHK-001 FAIL prompts OBS-001; AI Co-Pilot #2 flags CR-884/912/940.
7
Vol 6 v2.1
Residual Risk locked at 9 (P1); OBS-001 raised (H, Repeat, 30d SLA); OBS-002 hits 5d Deemed Accepted.
OBS-001 gets 4 Child ACTs; OBS-002 auto-spawns fallback ACT-001 on Dept Head; BLK active.
8
Vol 6 v2.1
Finalize AUD-001 (54.00/100 H) on schedule; run Quarterly 5-Role HR KRA Scorecard (KRA-001).
Param (1) auto-updated to 3; 3 AUD files exported; KRA outputs exact scores (70/55/50/30/55).
9
Vol 6 v2.1
Verify all Child ACTs closed + attach approved Closure Verification Workpaper; close OBS-001.
OBS-001 transitions to VERIFIED_CLOSED; 100% Roll-Up & Dual Workpaper triggers satisfied.
10
Vol 7 v2.1
ACB Chair opens 5-Tab Portal (Tabs 1–5) & clicks [ Export 5-Slide ACB Pack ].
Zero layout shift across #0F294A shell; 100% KPI-to-Table reconciliation verified; 5-slide pack exported.
 
41.2 Formal Volume 7 & Regression UAT Matrix (25 Test Cases)
Test ID
Module / Tab
Test Scenario & Input Action
Expected System Result (Pass Criteria)
UAT-V7-01
App Shell
Switch sequentially across Tabs 1, 2, 3, 4, and 5.
64px #0F294A header & 48px tab bar stay 100% frozen; zero layout jump.
UAT-V7-02
Single-View Tabs
Click Tab 2 (Audit Plan & Coverage).
Renders ONLY Slide 2 full-screen (never a static multi-slide collage).
UAT-V7-03
Tab 1 Reconcile
Compare KPI Total Open (42) vs. Dept Chart vs. Aging Chart vs. Table.
All four surfaces equal exactly 42 (11H + 19M + 12L), incl. OPEN_DEEMED_ACCEPTED.
UAT-V7-04
Tab 1 Deemed/BLK
Inspect Tab 1 Tracker for OPEN_DEEMED_ACCEPTED & active BLK badges.
Renders 'Deemed Accepted / Non-Cooperation' & verified Blocker badges cleanly.
UAT-V7-05
Tab 1 Drill-Down
Click 'IT & InfoSec (5H)' bar segment on Tab 1.
Bottom Accountability Tracker filters instantly to those exact 5 High IT OBS.
UAT-V7-06
Tab 2 Coverage
Verify Q1–Q4 Plan vs. Actual KPI (75%: 36/48) & 36-Month Breaches (0).
Matches live PLI and ENT database counts with 0 discrepancy.
UAT-V7-07
Tab 3 A–I Matrix
Inspect 3x3 Risk Exposure Matrix (81 entities) & click Cell C (4 entities).
Displays 2 Increasing ↗ trend badges; click filters to those 4 Cell C entities.
UAT-V7-08
Tab 3 High Audits
Verify 'Audits with High (H) Report Rating' table.
Lists AUD-00001 (54.00 H), AUD-00008 (58.50 H), AUD-00014 (56.00 H).
UAT-V7-09
Tab 4 RCA & SLA
Compare Confirmed RCAs (42) vs. Pareto sum & verify SLA Exceptions appear.
14+11+9+5+3=42 exact match; Repeat (4), Extensions & SLA Exceptions listed.
UAT-V7-10
Tab 5 Reconcile
Verify Tab 5 KPI (2 Active Escalations + 2 Pending AFI) vs. bottom table.
Bottom table displays strictly those 4 open rows; 0 VERIFIED_CLOSED rows mixed in.
UAT-V7-11
Tab 5 KRA Link
Inspect Tab 5 MTH Lock card & click Quick Link to Locked Quarterly KRA.
Displays ACB Locked v2.1 (30/60/90 + KRA Bands) and opens read-only KRA view.
UAT-V7-12
Global Filters
Select Financial Year = FY 2026–27, Quarter = Q3, Dept = IT & InfoSec.
All KPI cards, charts, and tables across Tabs 1–5 filter dynamically.
UAT-V7-13
Drag-and-Drop
HIA drags Aging Chart to left of Dept Chart & saves Personal View.
New coordinates persist in dashboard_user_layouts across browser reload.
UAT-V7-14
Official Lock
HIA locks layout as Official ACB Template; ACB member logs in.
ACB member sees HIA's locked layout; cannot overwrite Official Template.
UAT-V7-15
Read-Only Math
In Dashboard Studio Edit Mode, inspect KPI Card properties.
No manual numeric value override field exists; strictly bound to SQL view.
UAT-V7-16
Custom Bucket
Admin adds 5th Aging Bucket '> 90 Days' in dashboard_custom_buckets.
Tab 1 Overdue Aging Chart immediately renders 5 columns without code deploy.
UAT-V7-17
Add Tab 6
Admin creates Tab 6 ('HR Consequence & KRA Summary') in Dashboard Studio.
Tab 6 appears in navigation bar and includes in ACB Pack Export if toggled.
UAT-V7-18
SQLi Whitelist
Attempt to register widget pointing to arbitrary SQL / non-whitelisted table.
API rejects with HTTP 400 INVALID_DATA_SOURCE_VIEW.
UAT-V7-19
5-Slide Pack PDF
Click [ Export 5-Slide ACB Pack (PDF) ] from Top Navy Header.
Generates crisp 5-page 16:9 PDF with SHA-256 footer; EXPORT logged in LOG.
UAT-V7-20
5-Slide Pack PPTX
Click [ Export 5-Slide ACB Pack (PPTX) ].
Generates editable 5-slide widescreen PowerPoint matching live filtered numbers.
UAT-V7-21
Zero-Stall Cron
Run 4-hourly cron against expired KNF (73h), Wrong-Tag (49h) & OBS (6d).
All three auto-fallbacks execute cleanly in one pass and log DEEMED_OWNERSHIP.
UAT-V7-22
Golden Thread E2E
Execute full 10-Stage IT Change Management walkthrough v2.1 (Sec 41.1).
Every single number (2.65, 2.10, Cell B, P1 9/9, 54.00 H & 5-Role KRA) matches 100%.
UAT-V7-23
WORM Archival
Run partition archival script on a simulated 37-month-old LOG partition.
Exports signed Parquet/JSONL to WORM bucket, verifies SHA-256 chain & detaches.
UAT-V7-24
Concurrency Load
Simulate 100 simultaneous Auditors + Auditees uploading & viewing Tab 1–5.
P95 API latency < 400ms; 0 DB deadlocks; 0 ID collisions across 26 prefixes.
UAT-V7-25
VAPT & InfoSec
Run OWASP Top-10 scan on OTP, KNF/BLK Magic Links, Uploads & Dashboard APIs.
0 Critical/High vulnerabilities; zero password columns; append-only LOG intact.
 
41.3 Master Go-Live Sign-Off Gate (All 7 Volumes — 175 Total Test Cases)
Volume
Domain Covered
UAT Test Cases
Sign-Off Authority
Release Status
Volume 1 v2
Foundations, 6 Laws, 26 ID Prefixes, Passwordless Auth (KNF/BLK) & LOG
25 (UAT-V1-01 to 25)
HIA & CISO
[  ] Pending
Volume 2 v2
Day-1 Audit Universe (ENT), ACB Locks (30/60/90 SLAs & KRA Bands) & CFD
25 (UAT-V2-01 to 25)
HIA, HR & Architect
[  ] Pending
Volume 3 v2
Para 22 Scoring, A–I Matrix, Trends & Annual Audit Plan (PLN)
25 (UAT-V3-01 to 25)
HIA & QA Lead
[  ] Pending
Volume 4 v2
5 CRCIC Universes, Standards Crosswalk (STD/CSM) & AI ING
25 (UAT-V4-01 to 25)
HIA, CISO & AI Lead
[  ] Pending
Volume 5 v2.1
AUD, KNF + Hour-73 Deemed Fallback, 48h Revert, 5-Role/Co-SPOC & AI
25 (UAT-V5-01 to 25)
HIA & Eng Lead
[  ] Pending
Volume 6 v2.1
Residual Lock, 30/60/90 OBS + 5d Deemed Accepted, Fallback ACT, BLK & KRA
25 (UAT-V6-01 to 25)
HIA, HR & Rpt Lead
[  ] Pending
Volume 7 v2.1
Drag-and-Drop 5-Tab ACB Portal, Master 31-Table ERD & Zero-Stall Runbook
25 (UAT-V7-01 to 25)
HIA, CIO & ACB Chair
[  ] Pending
TOTAL
COMPLETE SFB RBIA AUDIT SOFTWARE PLATFORM (EDITION v2.1)
175 Formal UAT Cases
Production Go-Live
[  ] Pending
 

Chapter 42: Book Back Matter — Master RBIA Glossary (v2.1) & About the Author
42.1 Master Glossary of SFB RBIA, Bow-Tie, 5-Role & Deemed Fallback Terms
Term / Code
Authoritative Definition in This Platform (Edition v2.1)
ACB (Audit Committee of the Board)
Board-level oversight committee approving RBIA Policy, parameter weights, 30/60/90 SLAs, HR KRA Penalty Bands (MTH), Annual Plan (PLN), and reviewing quarterly 5-Tab Governance Packs.
ACT (Child Action Plan)
Individual remediation task (ACT-YYYY-000000001) owned by a single Action Owner under a Parent OBS. Auto-spawns fallback ACT-001 on Dept Head at Day 5 if unassigned.
AUD (Audit Engagement & Report ID)
Unified 18-character identifier (AUD-YYYY-000000001) serving as both the active fieldwork relational tag and the official Audit Report reference number (no separate RPT series).
BLK (Universal Blocker-Shift)
Verified dependency escalation record (BLK-YYYY-000000001) protecting Audit SPOCs (>=48h before IND due), Obs Owners (>=7d before SLA on external dept slippage), and Action Owners (pausing SLA clock).
Deemed Acceptance & Auto-Fallback
Zero-stall continuity guardrail ensuring audits never pause for auditee silence: Hour-73 KNF auto-fallback to prior owners/Dept Head, 48-hr Wrong-Tagging auto-revert to Dept Head, and 5-business-day OPEN_DEEMED_ACCEPTED on ignored OBS with fallback ACT-001.
Bow-Tie Risk Structure
Strict grammatical separation of Cause (vulnerability) → Risk Event (incident) → Consequence (harm) → Risk Statement (Event + Consequence scored M x F).
Chinese Wall (Functional Independence)
RBI Para 51J(1) technical segregation (is_audit_function = TRUE) preventing Internal Audit staff from holding operational, Risk, Compliance, or nominated auditee owner roles.
4-Category Gap Tracking
Objective non-TAT performance tracking across Control Design Gaps (ToD → Risk Owner), Operating Gaps (ToE → Control Owner), Data Quality Gaps (IND rejections), and Cosmetic Closure Gaps (ACT rejections).
KNF (Dept Head Kickoff Nomination)
Day-1 Scoped Magic Link (KNF-YYYY-000000001, 72h SLA) sent to the Department Head displaying Audit Scope/Objective so they authoritatively nominate Primary/Co-SPOC, Risk Owner & Control Owners.
KRA (HR Consequence Scorecard)
Quarterly pure-numeric 0–100 accountability scorecard (KRA-YYYY-000000001) combining TAT delays, 4-Category Gaps, and Blocker-Shifts mapped to ACB/HR-locked appraisal caps & bonus deductions.
Strict 30 / 60 / 90 Day SLA Lock
ACB-locked default remediation ceilings (High = 30d, Medium = 60d, Low = 90d) enforced by PostgreSQL triggers; any extension requires HIA Exception Approval logged in LOG.
WORM Archival (LOG)
Write Once, Read Many cold storage preserving 10 to 100 years of partitioned, SHA-256 hash-chained immutable audit trails for RBI inspections.
 
42.2 About the Author — Jagdeep Yadav, CISA
ABOUT THE AUTHOR
Jagdeep Yadav, CISA serves in a senior leadership role as Vice President in Information Technology and Information Systems (IT/IS) Audit within the Indian banking sector, directing regulatory assurance, cyber audit, and enterprise internal control governance across RBI, UIDAI, SEBI, NPCI, IFTAS, INFINET, and IRDAI frameworks.
Domain Expertise: A Certified Information Systems Auditor (CISA) and ISO Lead Auditor specialist across ISO/IEC 27001, ISO/IEC 42001, ISO 31000, and data privacy compliance (DPDPA / RoPA), he specializes in translating dense banking regulations into structured relational architectures, zero-subjectivity scoring engines, fair consequence governance frameworks, and end-to-end operational assurance platforms.
 
Jagdeep Yadav, CISA  |  Edition v2.1  |  23