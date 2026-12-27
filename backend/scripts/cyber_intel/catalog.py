"""Chapter V (Sections A-Z) Baseline Cybersecurity & Resilience domain catalog.

Every domain A-Z defines 10 authentic banking cybersecurity asset/control scopes
combined with 5 domain-specific failure/control engineering facets -> 50 distinct
causes, risks, controls, finding scenarios, and checklist questions per domain
(26 * 50 * 5 = 6,500 unique, relationally linked records).

Regulatory note: Exact circular clause/page wording is marked
REGULATORY_REVIEW_REQUIRED / DERIVED_GUIDANCE — no citations are fabricated.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DomainSpec:
    code: str
    title: str
    description: str
    owner_role: str
    standards: dict[str, str]
    scopes: tuple[str, ...]        # 10 concrete banking technical scopes
    facets: tuple[tuple[str, str, str, str, str, str, int, int], ...]
    # (facet_key, root_cause_cat, ctl_nature, ctl_cat, threat_actor, freq, likelihood, impact)


DOMAINS: tuple[DomainSpec, ...] = (
    DomainSpec(
        "A", "Inventory Management of Information Assets",
        "Maintain accurate, owned, and classified inventories of hardware, software, APIs, cloud resources, and data repositories.",
        "IT Asset Management Lead",
        {"ISO_27001": "Annex A Asset Management", "NIST_CSF": "ID.AM", "CIS": "CIS 1 & 2"},
        ("CBS Production Servers", "Branch Workstations & ATMs", "Database & Data Warehouse Nodes", "Public & Internal API Gateways", "Cloud & Container Workloads", "Network Firewalls & Core Switches", "HSM & Payment Switch Appliances", "Third-Party SaaS Integrations", "Backup & DR Storage Arrays", "Mobile & Internet Banking Binaries"),
        (
            ("unregistered shadow deployment", "Process failure", "DETECTIVE", "TECHNICAL", "External opportunistic attacker", "Monthly", 3, 3),
            ("missing business/IT ownership assignment", "Governance failure", "PREVENTIVE", "ADMINISTRATIVE", "Insider threat / negligent custodian", "Quarterly", 2, 2),
            ("stale data sensitivity classification", "Human error", "PREVENTIVE", "ADMINISTRATIVE", "Data exfiltration actor", "Quarterly", 2, 3),
            ("untracked decommission or lifecycle expiry", "Configuration weakness", "CORRECTIVE", "TECHNICAL", "Automated vulnerability scanner", "Monthly", 2, 2),
            ("unreconciled discovery-to-CMDB drift", "Technology failure", "DETECTIVE", "TECHNICAL", "Lateral movement adversary", "Monthly", 3, 2),
        ),
    ),
    DomainSpec(
        "B", "Data Leak Prevention Strategy",
        "Prevent unauthorised disclosure of sensitive customer, card, PII, and banking data across endpoints, email, cloud, and networks.",
        "DLP & Data Protection Officer",
        {"ISO_27001": "Data Leakage Prevention", "NIST_CSF": "PR.DS", "CIS": "CIS 3"},
        ("Customer PII & KYC Repositories", "Core Banking Extract & MIS Exports", "Corporate Email Outbound Gateways", "Endpoint Clipboard & Print Channels", "Cloud Object Storage & Collaboration Shares", "API Response Payloads & Logs", "Payment Card PAN & CVV Buffers", "Source Code & Secrets Repositories", "Vendor SFTP & Data Exchange Feeds", "Browser Upload & Shadow AI Prompts"),
        (
            ("missing content inspection policy rule", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "Malicious insider", "Continuous", 3, 3),
            ("unencrypted outbound transfer channel", "Technology failure", "PREVENTIVE", "TECHNICAL", "Network eavesdropper", "Continuous", 2, 3),
            ("overly broad exception or bypass allowlist", "Governance failure", "DETECTIVE", "ADMINISTRATIVE", "Privileged insider", "Monthly", 2, 3),
            ("unclassified sensitive data store", "Process failure", "DETECTIVE", "TECHNICAL", "External extortion group", "Quarterly", 3, 2),
            ("delayed DLP incident triage and containment", "Human error", "CORRECTIVE", "ADMINISTRATIVE", "Data broker threat actor", "Daily", 2, 2),
        ),
    ),
    DomainSpec(
        "C", "Data Migration Controls",
        "Preserve confidentiality, integrity, completeness, and auditability during database, CBS, cloud, and system data migrations.",
        "Data Migration & Release Manager",
        {"ISO_27001": "Information Integrity", "NIST_CSF": "PR.IP", "CIS": "CIS 3"},
        ("CBS Ledger & Account Master Tables", "Customer KYC & CKYC Migration Loads", "Loan & Collateral Schedule Transfers", "Historical Transaction Archives", "Payment Switch Routing Tables", "Identity Directory & Role Assignments", "Staging & ETL Transformation Pipelines", "Encrypted Key & Token Vault Exports", "Regulatory Reporting Mart Loads", "Legacy System Decommission Extracts"),
        (
            ("missing source-to-target hash reconciliation", "Process failure", "DETECTIVE", "TECHNICAL", "Data integrity failure / insider", "Per Migration", 2, 3),
            ("unmasked sensitive data in staging", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "Non-prod compromise actor", "Per Migration", 3, 3),
            ("absent rollback and checkpoint procedure", "Governance failure", "CORRECTIVE", "ADMINISTRATIVE", "Operational outage event", "Per Migration", 2, 3),
            ("unauthorised direct schema/ETL manipulation", "Insider threats", "PREVENTIVE", "TECHNICAL", "Malicious DBA / developer", "Per Migration", 2, 3),
            ("incomplete residual staging data purge", "Human error", "CORRECTIVE", "TECHNICAL", "Post-migration data thief", "Per Migration", 2, 2),
        ),
    ),
    DomainSpec(
        "D", "Preventing Execution of Unauthorised Software",
        "Restrict endpoint and server execution strictly to approved, signed, and inventoried applications and scripts.",
        "Endpoint Security Lead",
        {"ISO_27001": "Malware Protection", "NIST_CSF": "PR.PT", "CIS": "CIS 2 & 10"},
        ("Branch Teller Workstations", "Treasury & Dealing Room Terminals", "CBS Application & Batch Servers", "Domain Controllers & Jump Hosts", "Developer Build & CI/CD Runners", "ATM / Kiosk Embedded Operating Systems", "PowerShell / Bash Scripting Engines", "Browser Extensions & Add-ons", "Remote Admin & Support Tools", "Container Images & Serverless Packages"),
        (
            ("missing application allowlisting enforcement", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "Ransomware operator", "Continuous", 3, 3),
            ("unsigned or tampered binary execution", "Technology failure", "PREVENTIVE", "TECHNICAL", "Supply-chain attacker", "Continuous", 2, 3),
            ("unrestricted local administrator privilege", "Insider threats", "PREVENTIVE", "ADMINISTRATIVE", "Compromised endpoint user", "Monthly", 3, 3),
            ("unmonitored script interpreter invocation", "Process failure", "DETECTIVE", "TECHNICAL", "Fileless malware actor", "Daily", 2, 2),
            ("delayed quarantine of rogue executables", "Human error", "CORRECTIVE", "TECHNICAL", "Trojan / dropper campaign", "Daily", 2, 2),
        ),
    ),
    DomainSpec(
        "E", "Physical and Environmental Controls",
        "Protect data centres, server rooms, branches, vaults, and telecom closets from unauthorised physical access and environmental hazards.",
        "Physical Security & Facilities Head",
        {"ISO_27001": "Physical Security", "NIST_CSF": "PR.AC", "CIS": "CIS 1"},
        ("Primary Data Centre Server Halls", "Disaster Recovery Site Cages", "Branch Back-Office Server Closets", "Network IDF / MDF Wiring Rooms", "Biometric & Badge Access Control Panels", "CCTV Surveillance & NVR Recorders", "UPS, Generator & Power Distribution", "Precision Cooling & Humidity Sensors", "Fire Suppression & Smoke Detection", "Visitor Escort & Maintenance Bays"),
        (
            ("unauthorised tailgating or badge sharing", "Physical security weakness", "PREVENTIVE", "PHYSICAL", "Physical intruder", "Daily", 2, 3),
            ("missing visitor log or escort verification", "Process failure", "DETECTIVE", "ADMINISTRATIVE", "Malicious vendor technician", "Daily", 2, 2),
            ("unmonitored temperature or power anomaly", "Environmental factors", "DETECTIVE", "PHYSICAL", "Environmental outage hazard", "Continuous", 2, 3),
            ("stale physical access badge after exit", "Human error", "CORRECTIVE", "PHYSICAL", "Former employee / contractor", "Monthly", 2, 2),
            ("unprotected exposed cabling or hardware ports", "Configuration weakness", "PREVENTIVE", "PHYSICAL", "On-site tampering actor", "Quarterly", 2, 2),
        ),
    ),
    DomainSpec(
        "F", "Capacity Management",
        "Ensure compute, memory, storage, bandwidth, and payment-switch capacity scale safely under peak banking demand and attack surges.",
        "Infrastructure & SRE Lead",
        {"ISO_27001": "Capacity Management", "NIST_CSF": "PR.DS", "CIS": "CIS 12"},
        ("CBS Transaction Processing Cluster", "UPI / IMPS Switch Throughput", "Internet & Mobile Banking Frontends", "PostgreSQL / Oracle Primary Databases", "SIEM Log Ingestion Pipeline", "Firewall & DDoS Scrubbing Bandwidth", "Backup Window & Replication Links", "Cloud Auto-Scaling Node Groups", "SAN / NVMe Storage Pools", "Batch EOD / Month-End Processing"),
        (
            ("absent predictive peak-load threshold alerting", "Process failure", "DETECTIVE", "TECHNICAL", "Peak-hour surge / DDoS", "Daily", 2, 3),
            ("unbounded log or temp table exhaustion", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "Resource exhaustion DoS", "Continuous", 3, 2),
            ("single-node bottleneck without failover headroom", "Technology failure", "CORRECTIVE", "TECHNICAL", "Hardware degradation event", "Quarterly", 2, 3),
            ("unreviewed growth forecast vs SLA", "Governance failure", "PREVENTIVE", "ADMINISTRATIVE", "Quarter-end business spike", "Quarterly", 2, 2),
            ("delayed capacity remediation under saturation", "Human error", "CORRECTIVE", "ADMINISTRATIVE", "Service degradation incident", "Monthly", 2, 2),
        ),
    ),
    DomainSpec(
        "G", "Secure Configuration",
        "Enforce hardened, documented, and drift-monitored baseline configurations across servers, databases, network gear, cloud, and endpoints.",
        "Infrastructure Security Engineer",
        {"ISO_27001": "Configuration Management", "NIST_CSF": "PR.IP", "CIS": "CIS 4"},
        ("Linux & Windows Production Servers", "RDBMS Engines (PostgreSQL/Oracle)", "Firewalls, Routers & Core Switches", "Kubernetes & Docker Host Nodes", "Cloud IAM, Storage & Security Groups", "Web Servers & Reverse Proxies", "Active Directory Group Policies", "Enterprise Endpoint OS Images", "TLS / Cipher Suite Profiles", "Network Time (NTP) & DNS Resolvers"),
        (
            ("unnecessary open service or port enabled", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "External scanning adversary", "Monthly", 3, 3),
            ("default or weak factory credential retained", "Human error", "PREVENTIVE", "TECHNICAL", "Automated botnet attacker", "Monthly", 3, 3),
            ("unapproved configuration drift from CIS benchmark", "Process failure", "DETECTIVE", "TECHNICAL", "Exploit-chain attacker", "Weekly", 2, 3),
            ("missing baseline exception approval record", "Governance failure", "DETECTIVE", "ADMINISTRATIVE", "Audit/compliance gap", "Quarterly", 2, 2),
            ("delayed remediation of misconfiguration finding", "Technology failure", "CORRECTIVE", "TECHNICAL", "Lateral movement actor", "Monthly", 2, 2),
        ),
    ),
    DomainSpec(
        "H", "Network Management and Security",
        "Segment banking networks, filter ingress/egress traffic, secure wireless/WAN links, and block lateral movement.",
        "Network Security Architect",
        {"ISO_27001": "Network Security", "NIST_CSF": "PR.AC", "CIS": "CIS 12 & 13"},
        ("Core Banking & Payment VLANs", "DMZ & External Ingress Perimeter", "Branch MPLS / SD-WAN Links", "Corporate & Guest Wi-Fi SSIDs", "Firewall Rulebase & NAT Tables", "East-West Micro-Segmentation", "DNS Filtering & Egress Proxies", "VPN Concentrators & Remote Gateways", "Out-of-Band Management Network", "Vendor / Partner Extranet Interconnects"),
        (
            ("overly permissive any-any firewall rule", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "External attacker / worm", "Quarterly", 3, 3),
            ("flat network lacking zone segmentation", "Governance failure", "PREVENTIVE", "TECHNICAL", "Ransomware lateral spread", "Semi-Annual", 3, 3),
            ("unauthorised rogue wireless access point", "Physical security weakness", "DETECTIVE", "TECHNICAL", "Nearby wireless attacker", "Monthly", 2, 2),
            ("unmonitored outbound C2 egress traffic", "Technology failure", "DETECTIVE", "TECHNICAL", "APT command-and-control", "Continuous", 2, 3),
            ("stale external partner tunnel left active", "Third-party failure", "CORRECTIVE", "ADMINISTRATIVE", "Compromised third party", "Quarterly", 2, 3),
        ),
    ),
    DomainSpec(
        "I", "Application Security Life Cycle",
        "Embed secure design, coding, SAST/DAST/SCA testing, secrets hygiene, and security sign-off across the SDLC.",
        "AppSec Lead",
        {"ISO_27001": "Secure Development", "NIST_CSF": "PR.IP", "OWASP": "ASVS & SAMM"},
        ("Internet Banking Web Portal", "Mobile Banking iOS / Android Apps", "Open Banking & UPI REST APIs", "Internal Staff Portals & Admin UIs", "Authentication & Session Modules", "Input Validation & SQL/ORM Layer", "CI/CD Pipelines & Build Artifacts", "Third-Party Libraries & SBOMs", "Secrets & API Key Management", "UAT / Pre-Production Environments"),
        (
            ("missing SAST/DAST security gate before release", "Process failure", "PREVENTIVE", "TECHNICAL", "Web/API exploit attacker", "Per Release", 3, 3),
            ("vulnerable open-source dependency retained", "Third-party failure", "DETECTIVE", "TECHNICAL", "Supply-chain / CVE attacker", "Weekly", 3, 3),
            ("hardcoded credential or API secret in code", "Human error", "PREVENTIVE", "TECHNICAL", "Repository-leak attacker", "Per Commit", 2, 3),
            ("absent threat modelling on major feature", "Governance failure", "PREVENTIVE", "ADMINISTRATIVE", "Business-logic abuse actor", "Per Release", 2, 2),
            ("unremediated high-severity AppSec finding", "Technology failure", "CORRECTIVE", "TECHNICAL", "Injection / auth-bypass actor", "Monthly", 3, 3),
        ),
    ),
    DomainSpec(
        "J", "Maintenance, Monitoring, and Analysis of Audit Logs",
        "Capture, synchronise, protect against tampering, retain, and continuously analyse security and system audit logs.",
        "SOC & SIEM Engineering Lead",
        {"ISO_27001": "Logging & Monitoring", "NIST_CSF": "DE.AE", "CIS": "CIS 8"},
        ("CBS Security & Transaction Logs", "Active Directory & IAM Auth Logs", "Firewall, Proxy & WAF Logs", "Database Privileged Query Logs", "Cloud Control-Plane Audit Trails", "API Gateway Access & Error Logs", "EDR / Antivirus Telemetry Feeds", "Payment Switch & HSM Event Logs", "SIEM Immutable WORM Storage", "NTP Time-Sync Infrastructure"),
        (
            ("missing critical event source onboarding", "Configuration weakness", "DETECTIVE", "TECHNICAL", "Stealthy intrusion actor", "Monthly", 3, 3),
            ("unsynchronised system clocks skewing timelines", "Technology failure", "PREVENTIVE", "TECHNICAL", "Forensic evasion actor", "Weekly", 2, 2),
            ("writable log store permitting tampering", "Insider threats", "PREVENTIVE", "TECHNICAL", "Privileged insider / attacker", "Monthly", 2, 3),
            ("unreviewed correlation alerts or backlog", "Human error", "DETECTIVE", "ADMINISTRATIVE", "Active compromise actor", "Daily", 3, 3),
            ("insufficient log retention for investigations", "Governance failure", "CORRECTIVE", "ADMINISTRATIVE", "Regulatory audit exposure", "Quarterly", 2, 2),
        ),
    ),
    DomainSpec(
        "K", "Patch, Vulnerability and Change Management",
        "Identify vulnerabilities promptly, test and deploy patches within SLA, and enforce authorised change control.",
        "Vulnerability & Change Manager",
        {"ISO_27001": "Vulnerability Management", "NIST_CSF": "PR.IP", "CIS": "CIS 7"},
        ("External Perimeter Appliances", "Operating System Fleet (Linux/Windows)", "Database & Middleware Engines", "Core Banking & Payment Apps", "Cloud Images & Base Containers", "Network Switch & Router Firmware", "End-User Browsers & Office Suites", "Emergency Zero-Day Patch Track", "Production Change Advisory Board", "Post-Change Validation & Rollback"),
        (
            ("missed critical patch SLA window", "Process failure", "CORRECTIVE", "TECHNICAL", "Known-CVE exploit actor", "Monthly", 3, 3),
            ("incomplete authenticated vulnerability scan", "Configuration weakness", "DETECTIVE", "TECHNICAL", "Unpatched host attacker", "Monthly", 2, 3),
            ("unauthorised emergency change bypassing CAB", "Insider threats", "PREVENTIVE", "ADMINISTRATIVE", "Malicious / hasty engineer", "Per Change", 2, 3),
            ("untested patch causing production regression", "Human error", "PREVENTIVE", "TECHNICAL", "Availability outage event", "Per Change", 2, 2),
            ("end-of-life unsupported software remaining", "Governance failure", "CORRECTIVE", "ADMINISTRATIVE", "Zero-day targeting actor", "Quarterly", 3, 3),
        ),
    ),
    DomainSpec(
        "L", "User Access Control / Management",
        "Enforce least privilege, segregation of duties, MFA, privileged access management, and timely joiner-mover-leaver updates.",
        "IAM & Access Governance Lead",
        {"ISO_27001": "Access Control", "NIST_CSF": "PR.AC", "CIS": "CIS 5 & 6"},
        ("Core Banking Role-Based Access", "Active Directory & SSO Federation", "Privileged Access Management Vault", "Database Admin & Service Accounts", "Cloud Root & IAM Role Policies", "VPN & Remote Admin Access", "Developer & CI/CD Repo Permissions", "Third-Party Vendor Support IDs", "HRMS Joiner-Mover-Leaver Sync", "Quarterly User Access Recertification"),
        (
            ("stale account active after employee exit", "Process failure", "CORRECTIVE", "ADMINISTRATIVE", "Former insider / attacker", "Daily", 3, 3),
            ("excessive privilege violating least privilege", "Governance failure", "PREVENTIVE", "ADMINISTRATIVE", "Privilege escalation actor", "Quarterly", 3, 3),
            ("missing MFA on privileged or remote login", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "Credential-stuffing actor", "Continuous", 3, 3),
            ("shared or unvaulted service credential", "Human error", "PREVENTIVE", "TECHNICAL", "Lateral movement adversary", "Monthly", 2, 3),
            ("segregation-of-duties toxic combination", "Insider threats", "DETECTIVE", "ADMINISTRATIVE", "Fraudulent insider", "Quarterly", 2, 3),
        ),
    ),
    DomainSpec(
        "M", "Controls on Teleworking",
        "Secure remote employee and contractor access through hardened endpoints, MFA VPN, split-tunnel bans, and session timeouts.",
        "Remote Access & Endpoint Lead",
        {"ISO_27001": "Remote Working", "NIST_CSF": "PR.AC", "CIS": "CIS 4 & 12"},
        ("Bank-Issued Remote Laptops", "IPSec / SSL VPN Remote Gateways", "Virtual Desktop Infrastructure (VDI)", "MFA & Device Posture Checks", "Home Network & Split-Tunnelling", "Remote Copy/Paste & Local Print", "Unattended Screen Lock & Idle Timeout", "Remote Patch & EDR Connectivity", "Contractor Off-Site Access Window", "Remote Incident Reporting Channel"),
        (
            ("split-tunnelling exposing corporate traffic", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "Home-network attacker", "Continuous", 2, 3),
            ("unmanaged personal BYOD endpoint access", "Governance failure", "PREVENTIVE", "TECHNICAL", "Malware-infected device", "Continuous", 3, 3),
            ("missing device posture check before VPN", "Technology failure", "PREVENTIVE", "TECHNICAL", "Outdated endpoint exploit", "Continuous", 2, 2),
            ("excessive idle session timeout allowed", "Human error", "CORRECTIVE", "TECHNICAL", "Physical shoulder-surfer", "Quarterly", 2, 2),
            ("unmonitored off-hours remote login spike", "Process failure", "DETECTIVE", "TECHNICAL", "Account takeover actor", "Daily", 2, 2),
        ),
    ),
    DomainSpec(
        "N", "Authentication Framework for Customers",
        "Protect customer banking logins and high-risk transactions using strong MFA, adaptive risk checks, and session security.",
        "Digital Banking Security Head",
        {"ISO_27001": "Authentication", "NIST_CSF": "PR.AC", "OWASP": "ASVS V2"},
        ("Internet Banking Login Flow", "Mobile Banking App Biometrics", "OTP SMS / App Authenticator", "High-Value Fund Transfer Step-Up", "Passwordless / Device Binding", "Account Lockout & Brute-Force Guard", "Session Token & Refresh Rotation", "Customer Forgot-Credential Recovery", "SIM-Swap & Fraud Velocity Checks", "API OAuth2 / Token Binding"),
        (
            ("weak brute-force lockout or rate limit", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "Credential-stuffing botnet", "Continuous", 3, 3),
            ("insecure OTP replay or predictability", "Technology failure", "PREVENTIVE", "TECHNICAL", "Fraudster / MitM actor", "Continuous", 3, 3),
            ("social-engineering bypass in recovery", "Human error", "DETECTIVE", "ADMINISTRATIVE", "Account-takeover fraudster", "Monthly", 2, 3),
            ("missing step-up MFA on beneficiary add", "Process failure", "PREVENTIVE", "TECHNICAL", "Payment fraud syndicate", "Per Release", 3, 3),
            ("long-lived unrotated session token", "Governance failure", "CORRECTIVE", "TECHNICAL", "Session-hijack attacker", "Quarterly", 2, 2),
        ),
    ),
    DomainSpec(
        "O", "Secure Mail and Messaging Systems",
        "Harden corporate email and messaging against spoofing, malware attachments, data leakage, and business email compromise.",
        "Messaging & Collaboration Security Lead",
        {"ISO_27001": "Electronic Messaging", "NIST_CSF": "PR.DS", "CIS": "CIS 9"},
        ("SPF, DKIM & DMARC Enforcement", "Inbound Malware & Sandbox Gateway", "URL Rewriting & SafeLink Scanning", "Executive Impersonation / BEC Rules", "Outbound TLS Opportunistic/Forced", "Corporate Chat & File-Share Apps", "Attachment Macro & Archive Blocking", "Mailbox Forwarding Rule Controls", "Email Archiving & Legal Hold", "Automated Suspicious Mail Reporting"),
        (
            ("missing DMARC reject policy enforcement", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "Domain-spoofing phisher", "Monthly", 3, 3),
            ("auto-forwarding rule leaking mail outside", "Insider threats", "DETECTIVE", "TECHNICAL", "Data exfiltration actor", "Daily", 2, 3),
            ("unscanned encrypted/macro attachment", "Technology failure", "PREVENTIVE", "TECHNICAL", "Malware delivery actor", "Continuous", 3, 3),
            ("unapproved shadow messaging app usage", "Human error", "PREVENTIVE", "ADMINISTRATIVE", "Data-leak / compliance gap", "Quarterly", 2, 2),
            ("delayed quarantine of reported BEC mail", "Process failure", "CORRECTIVE", "ADMINISTRATIVE", "Wire-fraud BEC group", "Daily", 2, 3),
        ),
    ),
    DomainSpec(
        "P", "Removable Media",
        "Control USB drives, external disks, and portable media to block malware introduction and unauthorised data extraction.",
        "Endpoint DLP Lead",
        {"ISO_27001": "Removable Media", "NIST_CSF": "PR.PT", "CIS": "CIS 10"},
        ("Branch & Teller USB Ports", "Data Centre Server USB Access", "Approved Encrypted USB Fleet", "Auto-Run & BadUSB Blocking", "Read-Only vs Write Exception Policy", "Temporary Exception Approval Workflow", "Pre-Use Malware Scanning Kiosk", "External Backup Tape / Disk Handling", "Secure Media Sanitisation & Disposal", "Endpoint Media Audit Logging"),
        (
            ("unblocked writable USB mass-storage port", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "Insider / physical dropper", "Continuous", 3, 3),
            ("unencrypted external drive holding PII", "Human error", "PREVENTIVE", "TECHNICAL", "Lost-device finder / thief", "Monthly", 2, 3),
            ("bypassed malware scan prior to plug-in", "Process failure", "DETECTIVE", "TECHNICAL", "Air-gap malware actor", "Daily", 2, 3),
            ("untracked lost or stolen approved media", "Physical security weakness", "CORRECTIVE", "ADMINISTRATIVE", "Data theft actor", "Quarterly", 2, 2),
            ("unlogged removable media file copy", "Technology failure", "DETECTIVE", "TECHNICAL", "Malicious insider", "Daily", 2, 2),
        ),
    ),
    DomainSpec(
        "Q", "Third-Party Arrangements",
        "Manage cybersecurity, privacy, SLA, right-to-audit, and exit risks across vendors, BCs, fintechs, and cloud providers.",
        "Third-Party Risk Manager",
        {"ISO_27001": "Supplier Relationships", "NIST_CSF": "ID.SC", "CIS": "CIS 15"},
        ("Critical IT & CBS Support Vendors", "Business Correspondent (BC) Partners", "Cloud Hosting & SaaS Providers", "Payment Aggregator & Switch Links", "Contractual Security & Audit Clauses", "Vendor Pre-Onboarding Due Diligence", "Sub-Contractor / Fourth-Party Risk", "Vendor Access & MFA Governance", "Vendor Breach Notification SLA", "Exit Strategy & Data Return Testing"),
        (
            ("missing annual security assurance review", "Third-party failure", "DETECTIVE", "ADMINISTRATIVE", "Supply-chain threat actor", "Annual", 2, 3),
            ("absent breach-notification clause in MSA", "Governance failure", "PREVENTIVE", "ADMINISTRATIVE", "Silent vendor breach", "Per Contract", 2, 3),
            ("excessive standing vendor VPN privilege", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "Compromised vendor staff", "Quarterly", 3, 3),
            ("untested vendor exit and data purge", "Process failure", "CORRECTIVE", "ADMINISTRATIVE", "Residual data exposure", "Annual", 2, 2),
            ("unmonitored vendor API error or abuse", "Technology failure", "DETECTIVE", "TECHNICAL", "API abuse actor", "Daily", 2, 2),
        ),
    ),
    DomainSpec(
        "R", "Cryptographic Controls",
        "Enforce strong, approved encryption, HSM-backed key lifecycle, certificate rotation, and secure hashing across banking systems.",
        "Cryptography & KMS Lead",
        {"ISO_27001": "Cryptography", "NIST_CSF": "PR.DS", "CIS": "CIS 3"},
        ("TLS 1.2/1.3 In-Transit Channels", "Database & Backup Data-at-Rest", "HSM Key Generation & Storage", "Customer PIN & Token Encryption", "Certificate Expiry & Rotation Vault", "Key Split-Knowledge & Dual Control", "Legacy Cipher & Protocol Deprecation", "Application Secrets & KEK/DEK Wrap", "Code & Artifact Signing Keys", "Crypto Key Backup & Recovery Drill"),
        (
            ("weak or deprecated cipher suite enabled", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "Cryptanalytic / MitM actor", "Quarterly", 2, 3),
            ("hardcoded or unrotated encryption key", "Human error", "CORRECTIVE", "TECHNICAL", "Key-compromise actor", "Semi-Annual", 3, 3),
            ("expired TLS certificate causing outage", "Process failure", "DETECTIVE", "TECHNICAL", "Service availability impact", "Daily", 2, 2),
            ("absent HSM dual-control key ceremony", "Governance failure", "PREVENTIVE", "ADMINISTRATIVE", "Privileged insider", "Annual", 2, 3),
            ("unencrypted backup or archive volume", "Technology failure", "PREVENTIVE", "TECHNICAL", "Backup theft actor", "Monthly", 3, 3),
        ),
    ),
    DomainSpec(
        "S", "Straight Through Processing",
        "Protect automated end-to-end payment and settlement pipelines against tampering, replay, injection, and unauthorised overrides.",
        "Payments & STP Security Lead",
        {"ISO_27001": "Transaction Integrity", "NIST_CSF": "PR.DS", "CIS": "CIS 3"},
        ("RTGS / NEFT / IMPS STP Gateways", "SWIFT / Cross-Border Message Flow", "Automated Reconciliation Queues", "Message Signing & Checksum Layer", "Duplicate / Replay Detection Engine", "Exception Repair & Manual Override", "Batch File Pickup & Drop Folders", "Value-Limit & Velocity Circuit Breakers", "STP Service Account Isolation", "End-of-Day Settlement Integrity"),
        (
            ("missing message-level MAC or signature check", "Technology failure", "PREVENTIVE", "TECHNICAL", "Payment-injection attacker", "Continuous", 3, 3),
            ("unmonitored manual STP exception repair", "Insider threats", "DETECTIVE", "ADMINISTRATIVE", "Fraudulent operations staff", "Daily", 3, 3),
            ("absent replay or duplicate tx rejection", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "Duplicate-payment fraudster", "Continuous", 2, 3),
            ("unsecured flat-file staging folder", "Process failure", "PREVENTIVE", "TECHNICAL", "File-tampering insider", "Daily", 2, 3),
            ("missing automated settlement variance alert", "Governance failure", "DETECTIVE", "TECHNICAL", "Silent financial loss", "Daily", 2, 3),
        ),
    ),
    DomainSpec(
        "T", "Continuous Surveillance",
        "Operate 24x7 monitoring across infrastructure, applications, fraud signals, dark-web indicators, and cyber hygiene KPIs.",
        "24x7 SOC Manager",
        {"ISO_27001": "Security Monitoring", "NIST_CSF": "DE.CM", "CIS": "CIS 8 & 13"},
        ("24x7 SIEM Alert Queue & Shift Handover", "Network IDS / IPS Packet Sensors", "Cloud Posture (CSPM) Continuous Scan", "Database Activity Monitoring (DAM)", "Privileged Session Video Recording", "External Attack Surface Monitoring", "Brand & Dark-Web Leak Surveillance", "FIM (File Integrity Monitoring)", "Automated Fraud-Cyber Signal Fusion", "Monthly SOC Mean-Time-to-Detect KPIs"),
        (
            ("unmonitored overnight alert blind spot", "Process failure", "DETECTIVE", "ADMINISTRATIVE", "After-hours intruder", "Continuous", 3, 3),
            ("silent sensor drop or broken collector", "Technology failure", "CORRECTIVE", "TECHNICAL", "Visibility outage risk", "Hourly", 2, 3),
            ("high false-positive fatigue hiding attacks", "Configuration weakness", "DETECTIVE", "TECHNICAL", "Patient APT adversary", "Weekly", 2, 3),
            ("missing external exposed-asset scan", "External threats", "DETECTIVE", "TECHNICAL", "External recon attacker", "Weekly", 3, 2),
            ("no executive escalation for stale KPIs", "Governance failure", "CORRECTIVE", "ADMINISTRATIVE", "Delayed breach discovery", "Monthly", 2, 2),
        ),
    ),
    DomainSpec(
        "U", "Advanced Real-time Threat Defence and Management",
        "Deploy EDR/XDR, threat intelligence, behavioural analytics, deception, and automated containment against advanced adversaries.",
        "Threat Defence Lead",
        {"ISO_27001": "Threat Intelligence", "NIST_CSF": "DE.DP", "CIS": "CIS 10 & 13"},
        ("EDR / XDR Agent Coverage & Tamper Guard", "Automated Endpoint Isolation Playbooks", "Threat Intelligence Feed Ingestion", "UEBA Insider Anomaly Detection", "Ransomware Canary & Honeytoken Traps", "Web Application Firewall (WAF) Bot Guard", "DNS Sinkhole & C2 Blocking", "Automated IOC Retro-Hunting", "Memory / Living-off-the-Land Detection", "SOAR Containment Automation"),
        (
            ("incomplete EDR agent coverage on servers", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "Ransomware / APT operator", "Daily", 3, 3),
            ("stale or uncurated threat intel IOCs", "External threats", "DETECTIVE", "TECHNICAL", "Emerging malware campaign", "Daily", 2, 2),
            ("disabled tamper protection on agents", "Insider threats", "PREVENTIVE", "TECHNICAL", "Privilege-escalated attacker", "Weekly", 2, 3),
            ("delayed automated host isolation response", "Technology failure", "CORRECTIVE", "TECHNICAL", "Fast-spreading worm", "Continuous", 3, 3),
            ("unvalidated SOAR containment playbook", "Process failure", "CORRECTIVE", "ADMINISTRATIVE", "Failed incident response", "Quarterly", 2, 2),
        ),
    ),
    DomainSpec(
        "V", "Anti-Phishing",
        "Prevent, detect, and rapidly take down phishing emails, spoofed domains, smishing, and fake banking apps targeting customers and staff.",
        "Anti-Phishing & Brand Protection Lead",
        {"ISO_27001": "Awareness & Messaging", "NIST_CSF": "PR.AT", "CIS": "CIS 9 & 14"},
        ("Lookalike Domain Monitoring & Takedown", "Staff Phishing Simulation Campaigns", "Fake Mobile App Store Monitoring", "Inbound Phishing Link Detonation", "Customer Phishing Report Hotline", "DNS / Proxy Phishing Blocklists", "VIP / Executive Spear-Phishing Guard", "SMS / WhatsApp Smishing Surveillance", "Credential-Leak Reset Automation", "Security Awareness Onboarding Modules"),
        (
            ("slow takedown of spoofed bank domain", "External threats", "CORRECTIVE", "ADMINISTRATIVE", "Phishing syndicate", "Daily", 3, 3),
            ("untrained staff clicking credential lure", "Human error", "PREVENTIVE", "ADMINISTRATIVE", "Spear-phishing attacker", "Quarterly", 3, 3),
            ("missing lookalike domain alert feed", "Technology failure", "DETECTIVE", "TECHNICAL", "Brand impersonation group", "Daily", 2, 3),
            ("unreported customer phishing complaints", "Process failure", "DETECTIVE", "ADMINISTRATIVE", "Retail banking fraudster", "Daily", 2, 2),
            ("lack of forced reset after phish click", "Configuration weakness", "CORRECTIVE", "TECHNICAL", "Account takeover actor", "Per Incident", 2, 3),
        ),
    ),
    DomainSpec(
        "W", "Vulnerability Assessment and Penetration Test",
        "Execute regular independent VA/PT across external, internal, web, mobile, API, and cloud assets with tracked remediation.",
        "Offensive Security & VAPT Lead",
        {"ISO_27001": "Technical Vulnerabilities", "NIST_CSF": "ID.RA", "OWASP": "WSTG & MSTG"},
        ("External Perimeter & Internet IPs", "Internal Active Directory & LAN", "Internet Banking Web Applications", "Mobile Banking Apps (iOS/Android)", "Open Banking & UPI APIs", "Cloud Infrastructure & Containers", "ATM / Branch Network Segments", "Third-Party Integrated Endpoints", "Post-Major-Change Delta PT", "Independent Re-Testing & Closure"),
        (
            ("missed annual or pre-go-live PT scope", "Governance failure", "DETECTIVE", "ADMINISTRATIVE", "Unassessed attack surface", "Annual", 2, 3),
            ("unremediated high-risk PT finding past SLA", "Process failure", "CORRECTIVE", "TECHNICAL", "Active exploit adversary", "Monthly", 3, 3),
            ("lack of independent re-test before close", "Human error", "DETECTIVE", "ADMINISTRATIVE", "Incomplete fix bypass", "Per Finding", 2, 3),
            ("excluded critical API from test scope", "Configuration weakness", "DETECTIVE", "TECHNICAL", "API logic attacker", "Semi-Annual", 3, 3),
            ("unqualified or conflicted test vendor", "Third-party failure", "PREVENTIVE", "ADMINISTRATIVE", "Missed critical flaws", "Annual", 2, 2),
        ),
    ),
    DomainSpec(
        "X", "Red Teaming Exercises",
        "Conduct adversarial goal-based Red Team exercises testing detection, response, physical, and social-engineering resilience.",
        "CISO / Red Team Lead",
        {"ISO_27001": "Security Testing", "NIST_CSF": "DE.DP", "CIS": "CIS 18"},
        ("Initial Access & Phishing Scenarios", "Privilege Escalation & AD Paths", "Lateral Movement to Crown Jewels", "Data Exfiltration Egress Testing", "Purple Team Detection Validation", "Blue Team Alert & Escalation Timing", "Physical Intrusion Simulation", "Third-Party Pivot Scenario", "Rules of Engagement & Safety Bounds", "Board-Level Debrief & Fix Tracking"),
        (
            ("exercise limited to scripted scan only", "Governance failure", "DETECTIVE", "ADMINISTRATIVE", "Realistic APT gap", "Annual", 2, 2),
            ("missed attack-path detection by SOC", "Technology failure", "DETECTIVE", "TECHNICAL", "Stealthy intrusion actor", "Per Exercise", 3, 3),
            ("unsafe scope lacking emergency kill-switch", "Process failure", "PREVENTIVE", "ADMINISTRATIVE", "Unintended outage risk", "Per Exercise", 2, 3),
            ("untracked crown-jewel exposure findings", "Human error", "CORRECTIVE", "ADMINISTRATIVE", "Repeat exploit path", "Quarterly", 2, 3),
            ("missing purple-team rule tuning handover", "Configuration weakness", "CORRECTIVE", "TECHNICAL", "Unimproved SOC posture", "Per Exercise", 2, 2),
        ),
    ),
    DomainSpec(
        "Y", "Business Continuity and Disaster Recovery",
        "Maintain tested BCP/DR plans, immutable backups, RPO/RTO compliance, and failover readiness for critical banking services.",
        "BCP / DR Head",
        {"ISO_27001": "ICT Readiness / BCP", "NIST_CSF": "RC.RP", "CIS": "CIS 11"},
        ("CBS Primary-to-DR Site Failover", "Immutable Air-Gapped Backups", "RPO & RTO Target Validation", "Payment Switch Active-Active DR", "Database Replication Lag Monitoring", "Staff Alternate Work-Site Readiness", "Crisis Communication Call Trees", "Backup Restoration Integrity Drills", "Ransomware Clean-Room Recovery", "Annual BCP/DR Board Sign-Off"),
        (
            ("untested backup restoration integrity", "Process failure", "CORRECTIVE", "TECHNICAL", "Ransomware / corruption", "Quarterly", 3, 3),
            ("online backup vulnerable to encryption", "Configuration weakness", "PREVENTIVE", "TECHNICAL", "Ransomware operator", "Monthly", 3, 3),
            ("missed RTO/RPO during failover drill", "Technology failure", "CORRECTIVE", "TECHNICAL", "Data-centre outage", "Semi-Annual", 3, 3),
            ("outdated DR runbook or call tree", "Human error", "PREVENTIVE", "ADMINISTRATIVE", "Confused crisis recovery", "Quarterly", 2, 2),
            ("single regional cloud/power dependency", "Environmental factors", "PREVENTIVE", "PHYSICAL", "Regional disaster event", "Annual", 2, 3),
        ),
    ),
    DomainSpec(
        "Z", "Cyber Incident Response and Recovery Management",
        "Detect, triage, contain, eradicate, recover from, report, and learn from cyber incidents within statutory timeframes.",
        "CERT / Incident Response Head",
        {"ISO_27001": "Incident Management", "NIST_CSF": "RS.RP", "CIS": "CIS 17"},
        ("24x7 Incident Triage & Severity Matrix", "Ransomware & Malware Playbooks", "Evidence Preservation & Chain of Custody", "Regulatory Notification Timelines", "Forensic Disk & Memory Acquisition", "War-Room Bridge & Escalation Matrix", "Stakeholder & Customer Communications", "Eradication & Hardening Verification", "Post-Incident Root Cause Review", "Annual Tabletop Crisis Simulation"),
        (
            ("delayed regulatory incident reporting", "Governance failure", "CORRECTIVE", "ADMINISTRATIVE", "Regulatory penalty exposure", "Per Incident", 2, 3),
            ("premature reboot destroying volatile RAM", "Human error", "PREVENTIVE", "TECHNICAL", "Lost forensic evidence", "Per Incident", 2, 2),
            ("unclear containment decision authority", "Process failure", "CORRECTIVE", "ADMINISTRATIVE", "Extended breach dwell time", "Per Incident", 3, 3),
            ("missing up-to-date IR contact roster", "Configuration weakness", "PREVENTIVE", "ADMINISTRATIVE", "Delayed mobilisation", "Quarterly", 2, 2),
            ("skipped lessons-learned control update", "Technology failure", "CORRECTIVE", "ADMINISTRATIVE", "Recurring incident pattern", "Per Incident", 2, 2),
        ),
    ),
)

_CAT_NORMALIZE = {
    "GOVERNANCE_ALIAS": "Governance failure",
}

_IMPACT_DESC = {
    3: ("H", "High direct regulatory/financial loss exposure", "Core banking or customer service disruption", "Potential supervisory scrutiny & penalty", "Severe customer trust erosion"),
    2: ("M", "Moderate financial or remediation cost", "Localized department or workflow slowdown", "Audit observation / regulatory follow-up", "Localized stakeholder concern"),
    1: ("L", "Low direct financial exposure", "Minor administrative inconvenience", "Low compliance exposure", "Minimal external visibility"),
}


def build_domain_records(spec: DomainSpec) -> dict:
    """Build 50 distinct causes, risks, controls, finding scenarios, and checklists for one domain."""
    causes, risks, controls, findings, checklists = [], [], [], [], []
    seq = 0
    for s_idx, scope in enumerate(spec.scopes, start=1):
        for f_idx, (facet_key, raw_cat, nature, cat, actor, freq, like, imp) in enumerate(spec.facets, start=1):
            seq += 1
            rc_cat = _CAT_NORMALIZE.get(raw_cat, raw_cat)
            tag = f"{spec.code}-{seq:03d}"
            hml, fin_imp, op_imp, reg_imp, rep_imp = _IMPACT_DESC[imp]
            cia = "H" if imp == 3 else ("M" if imp == 2 else "L")

            cause_title = f"[{spec.code}] {scope}: {facet_key.capitalize()}"
            causes.append({
                "code": f"CYC-{tag}",
                "title": cause_title,
                "description": f"In {spec.title}, {scope} experiences {facet_key}, undermining baseline resilience.",
                "root_cause_category": rc_cat,
                "technical_explanation": f"Technical breakdown in {scope} manifests as {facet_key} due to insufficient automated guardrails or enforcement.",
                "operational_explanation": f"Operations teams managing {scope} lack consistent execution checks to catch {facet_key} before exposure.",
                "contributing_conditions": f"Rapid change velocity, manual tracking, or unreviewed exceptions affecting {scope}.",
                "applicable_asset_types": scope,
                "relevant_threat_scenarios": f"{actor} exploiting {facet_key} on {scope}.",
                "source_reference": f"Chapter V Sec {spec.code} (DERIVED_GUIDANCE — regulatory clause review pending)",
            })

            risk_title = f"[{spec.code}] {scope} compromise via {facet_key}"
            risks.append({
                "code": f"CYR-{tag}",
                "cause_code": f"CYC-{tag}",
                "title": risk_title,
                "description": f"Failure to address {facet_key} on {scope} may expose the bank to {actor} activity and service/data harm.",
                "threat_actor": actor,
                "vulnerability_exploited": f"{facet_key.capitalize()} in {scope}",
                "attack_scenario": f"A {actor.lower()} identifies {facet_key} on {scope} and attempts unauthorised access, tampering, or disruption.",
                "affected_assets": scope,
                "confidentiality_impact": cia,
                "integrity_impact": cia,
                "availability_impact": "H" if (imp == 3 and spec.code in ("F", "Y", "Z", "S", "H")) else ("M" if imp >= 2 else "L"),
                "financial_impact": fin_imp,
                "operational_impact": op_imp,
                "regulatory_impact": reg_imp,
                "reputational_impact": rep_imp,
                "likelihood": like,
                "impact_severity": imp,
            })

            ctl_title = f"[{spec.code}] Enforce {nature.lower()} control on {scope} against {facet_key}"
            controls.append({
                "code": f"CTL-{tag}",
                "cause_code": f"CYC-{tag}",
                "risk_code": f"CYR-{tag}",
                "title": ctl_title,
                "description": f"Implement a documented {nature.lower()} {cat.lower()} control covering {scope} to prevent/detect/correct {facet_key}.",
                "control_objective": f"Eliminate or promptly detect {facet_key} on {scope} within approved {freq.lower()} SLA.",
                "control_nature": nature,
                "control_category": cat,
                "implementation_guidance": f"Configure enforced tooling/procedure for {scope}, assign accountable owner ({spec.owner_role}), record exceptions formally, and verify {freq.lower()}.",
                "responsible_role": spec.owner_role,
                "implementation_frequency": freq,
                "required_evidence": f"Signed {freq.lower()} report, system export/config snapshot, exception register, and owner review sign-off for {scope}.",
                "testing_methodology": f"Obtain full population export for {scope}; inspect design adequacy and sample execution records for {facet_key}; verify zero unapproved exceptions.",
                "expected_outcome": f"100% of in-scope {scope} records satisfy baseline criteria with no unapproved {facet_key}.",
                "effectiveness_criteria": f"Zero unapproved exceptions, timely evidence ({freq}), and independent verification sign-off.",
                "regulatory_reference": f"Chapter V Section {spec.code} (REGULATORY_REVIEW_REQUIRED)",
                "mapping_type": "DERIVED_GUIDANCE",
                "standards_map_json": spec.standards,
            })

            fnd_title = f"[{spec.code}] Indicator: {facet_key.capitalize()} observed on {scope}"
            findings.append({
                "code": f"CYF-{tag}",
                "cause_code": f"CYC-{tag}",
                "risk_code": f"CYR-{tag}",
                "control_code": f"CTL-{tag}",
                "title": fnd_title,
                "description": f"Audit indicator scenario (not an actual finding): {scope} shows evidence of {facet_key}.",
                "evidence_required": f"System exports, baseline standard, exception tickets, and {freq.lower()} review logs for {scope}.",
                "detection_method": f"Reconcile live telemetry/config from {scope} against approved policy baseline and sample {freq.lower()} logs.",
                "expected_condition": f"All in-scope {scope} items operate within approved baseline with zero unapproved {facet_key}.",
                "observed_condition_placeholder": f"[TO BE DOCUMENTED DURING AUDIT] Record sampled count, exceptions found, and asset IDs for {scope}.",
                "severity_hml": hml,
                "audit_recommendation": f"Remediate {facet_key} on {scope}, enforce automated checks, and institute {freq.lower()} supervisory review.",
                "remediation_guidance": f"1) Contain affected {scope} assets; 2) Apply hardened baseline; 3) Obtain {spec.owner_role} closure sign-off; 4) Attach re-test evidence.",
            })

            chk_q = f"Are all in-scope {scope} items verified {freq.lower()} to ensure no {facet_key} exists?"
            checklists.append({
                "code": f"CYK-{tag}",
                "control_code": f"CTL-{tag}",
                "risk_code": f"CYR-{tag}",
                "question": chk_q,
                "audit_objective": f"Verify operating effectiveness of {ctl_title}.",
                "verification_procedure": f"1. Obtain inventory/export for {scope}. 2. Inspect configuration and {freq.lower()} review records for {facet_key}. 3. Trace any exception to documented approval. 4. Re-test remediated items.",
                "evidence_to_collect": f"Live export, approved baseline, signed {freq.lower()} review log, and exception tickets for {scope}.",
                "acceptance_criteria": f"Complete evidence provided; zero unapproved {facet_key} across sampled {scope} items.",
                "response_type": "YES_NO_NA",
                "applicable_frequency": freq,
                "mandatory_flag": "MANDATORY" if imp >= 2 else "OPTIONAL",
            })

    return {
        "domain": spec,
        "causes": causes,
        "risks": risks,
        "controls": controls,
        "findings": findings,
        "checklists": checklists,
    }
