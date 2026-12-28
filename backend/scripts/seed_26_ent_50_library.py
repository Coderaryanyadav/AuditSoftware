"""Replace all Entities with exact 26 Cybersecurity Chapter V entities (ENT-2026-000000001..026)
and replace all 5 Library Master Universes with exactly 50 logically linked records each
(CAU, RSK, CTR, IND, CHK = 50 each), preserving WORM audit_logs.

Run inside Docker backend container:
    docker cp backend/scripts/seed_26_ent_50_library.py sfb_rbia_backend:/tmp/seed_26_ent_50_library.py
    docker compose exec -T backend env PYTHONPATH=/app python /tmp/seed_26_ent_50_library.py
"""
from __future__ import annotations

import asyncio

from sqlalchemy import text

from app.core.database import AsyncSessionLocal
from app.core.rag_engine import index_entire_project
from app.models.modules import (
    MasterCause,
    MasterChecklistTemplate,
    MasterControl,
    MasterIndentTemplate,
    MasterRisk,
)
from app.models.rbia import AuditEntity

ENTITIES_26: list[tuple[str, str, str, str, bool]] = [
    ("Inventory Management", "IT_SYSTEM", "Information asset discovery, classification, and lifecycle inventory", "ciso@xyzbank.in", False),
    ("Data Leak Prevention", "IT_SYSTEM", "DLP policy enforcement across endpoints, email, cloud, and egress channels", "ciso@xyzbank.in", False),
    ("Data Migration Controls", "IT_SYSTEM", "Data integrity, reconciliation, and rollback governance during migrations", "it.head@xyzbank.in", False),
    ("Preventing Execution of Unauthorised Software", "IT_SYSTEM", "Application whitelisting and endpoint execution restriction", "ciso@xyzbank.in", False),
    ("Physical and Environmental Controls", "HO_DEPT", "DC/DR physical access, CCTV, biometric logs, UPS, and fire suppression", "infra.head@xyzbank.in", False),
    ("Capacity Management", "IT_SYSTEM", "Compute, storage, network bandwidth monitoring and headroom forecasting", "it.head@xyzbank.in", False),
    ("Secure Configuration", "IT_SYSTEM", "CIS/hardened baselines for servers, databases, network gear, and endpoints", "ciso@xyzbank.in", False),
    ("Network Management and Security", "IT_SYSTEM", "Segmentation, firewall rules, DMZ, VLAN isolation, and IDS/IPS", "network.head@xyzbank.in", False),
    ("Application Security Life Cycle", "IT_SYSTEM", "Secure SDLC, code review, SAST/DAST, UAT, and production release gates", "appsec@xyzbank.in", False),
    ("Maintenance, Monitoring, and Analysis of Audit Logs", "IT_SYSTEM", "Centralized SIEM ingestion, log integrity, NTP sync, and retention", "soc.head@xyzbank.in", False),
    ("Patch, Vulnerability and Change Management", "IT_SYSTEM", "Emergency/scheduled patching, vulnerability SLA tracking, and CAB controls", "it.head@xyzbank.in", False),
    ("User Access Management", "IT_SYSTEM", "IAM lifecycle, JML provisioning, MFA, PAM, and quarterly access review", "iam.head@xyzbank.in", False),
    ("Controls on Teleworking", "HO_DEPT", "VPN/ZTNA remote access, device posture checks, and session timeouts", "ciso@xyzbank.in", False),
    ("Authentication Framework for Customers", "PRODUCT", "MFA, OTP, device binding, and transaction signing on digital banking", "digital.head@xyzbank.in", False),
    ("Secure Mail and Messaging Systems", "IT_SYSTEM", "SPF/DKIM/DMARC, TLS mail relay, phishing gateway, and archiving", "it.head@xyzbank.in", False),
    ("Removable Media", "IT_SYSTEM", "USB blocking, encrypted exception workflow, and malware scanning", "ciso@xyzbank.in", False),
    ("Third-Party Arrangements", "OUTSOURCED_BC_VENDOR", "Vendor cyber due diligence, SLA monitoring, and clean-exit clauses", "vendor.risk@xyzbank.in", True),
    ("Cryptographic Controls", "IT_SYSTEM", "TLS 1.3, AES-256 at rest, HSM key lifecycle, and certificate rotation", "ciso@xyzbank.in", False),
    ("Straight Through Processing", "IT_SYSTEM", "API/payment STP reconciliation, integrity checks, and duplicate blocking", "payments.head@xyzbank.in", False),
    ("Continuous Surveillance", "IT_SYSTEM", "24x7 SOC monitoring, correlation rules, and anomaly alerting", "soc.head@xyzbank.in", False),
    ("Advanced Real-time Threat Defence and Management", "IT_SYSTEM", "EDR/XDR telemetry, threat intelligence feeds, and automated containment", "soc.head@xyzbank.in", False),
    ("Anti-Phishing", "IT_SYSTEM", "Anti-spoofing takedown, brand monitoring, and staff phishing simulations", "ciso@xyzbank.in", False),
    ("VAPT Process", "IT_SYSTEM", "Internal/external VA & PT cadence, closure SLAs, and re-validation", "appsec@xyzbank.in", False),
    ("Red Teaming ( Process Audit )", "IT_SYSTEM", "Adversary-emulation exercises, purple-team debriefs, and gap closure", "ciso@xyzbank.in", False),
    ("Business Continuity and Disaster Recovery", "HO_DEPT", "BCP/DR drills, RTO/RPO validation, failover testing, and alternate site", "bcm.head@xyzbank.in", False),
    ("Cyber Incident Response and Recovery Management", "HO_DEPT", "CERT-In/RBI reporting, IR playbook, tabletop exercises, and forensics", "soc.head@xyzbank.in", False),
]

# 50 logically paired records:
# (domain, cause_title, cause_cat, risk_event, consequence, control_title, control_type, auto_level, indent_title, indent_desc, chk_title, chk_proc, test_type)
LIBRARY_50: list[tuple[str, str, str, str, str, str, str, str, str, str, str, str, str]] = [
    ("A", "Unregistered shadow IT and cloud assets", "PROCESS", "Unmonitored servers and cloud workloads escape patching and SIEM coverage", "Undetected compromise of unknown banking systems", "Maintain automated CMDB discovery and quarterly owner sign-off", "DETECTIVE", "AUTOMATED", "CMDB Export & Discovery Scan", "Provide CMDB inventory dump and latest network discovery reconciliation.", "Verify CMDB completeness against active IPs", "Reconcile discovery scan IPs with CMDB; investigate unregistered hosts.", "TOE"),
    ("A", "Missing data classification labels on sensitive files", "GOVERNANCE", "Customer PII and financial records handled without confidentiality tags", "Regulatory penalty and improper data exposure", "Enforce mandatory data classification tagging policy and automated labels", "PREVENTIVE", "SEMI_AUTOMATED", "Data Classification Policy & Sample", "Provide approved classification policy and sample labeled files.", "Test classification tagging on sampled repositories", "Inspect 25 sampled files/tables for correct classification labels.", "TOD"),
    ("B", "Disabled DLP blocking rules on endpoint USB and email", "SYSTEM_IT", "Sensitive customer data exfiltrated via email, webmail, or removable storage", "Data breach, RBI reporting, and reputational damage", "Enable enforcing-mode DLP policies with real-time SOC alert triage", "PREVENTIVE", "AUTOMATED", "DLP Rule Export & Incident Queue", "Provide DLP policy ruleset and 90-day blocked/alerted event log.", "Verify DLP enforcement on test PII payload", "Confirm DLP blocks/alerts PAN, Aadhaar, and account dumps across channels.", "TOE"),
    ("B", "Unmonitored outbound cloud storage uploads", "SYSTEM_IT", "Staff upload internal audit or customer files to personal cloud drives", "Loss of custody over regulated bank data", "Restrict unsanctioned SaaS/file-sharing domains at proxy/CASB", "PREVENTIVE", "AUTOMATED", "Proxy/CASB Block Policy", "Provide proxy/CASB egress categories and exception approvals.", "Test proxy restriction for personal cloud storage", "Verify unauthorized cloud upload URLs are blocked and logged.", "TOE"),
    ("C", "No pre- and post-migration hash reconciliation", "PROCESS", "Silent record truncation or balance corruption during core migration", "Financial misstatement and customer balance disputes", "Mandate row-count, control-total, and checksum sign-off before cutover", "DETECTIVE", "SEMI_AUTOMATED", "Migration Reconciliation Sign-Off", "Provide source-vs-target hash, count, and financial control totals.", "Re-perform migration control total verification", "Verify zero variance between legacy source and target tables before go-live.", "TOE"),
    ("C", "Missing rollback plan during cutover", "PROCESS", "Failed data migration leaves core banking unavailable beyond RTO", "Extended banking outage and customer disruption", "Require tested rollback runbook approved by CAB prior to migration", "CORRECTIVE", "MANUAL", "Rollback Plan & Test Evidence", "Provide approved rollback procedure and mock cutover sign-off.", "Inspect rollback readiness and test logs", "Confirm rollback steps, timing, and restore validation were tested pre-cutover.", "TOD"),
    ("D", "Absence of application allowlisting on servers/endpoints", "SYSTEM_IT", "Unauthorised binaries, scripts, or ransomware execute on bank hosts", "Malware outbreak and lateral movement across CBS", "Deploy endpoint application allowlisting in enforce mode", "PREVENTIVE", "AUTOMATED", "Allowlist Console Status Report", "Provide agent coverage report and enforcement-mode policy export.", "Verify allowlisting blocks unsigned executables", "Check coverage >=98% and confirm unsigned test binary is blocked.", "TOE"),
    ("D", "Unrestricted local admin rights on staff laptops", "PEOPLE", "Employees install pirated or vulnerable software bypassing IT controls", "Endpoint compromise and credential theft", "Revoke standing local admin rights and route installs via PIM/ticket", "PREVENTIVE", "AUTOMATED", "Local Admin Membership Dump", "Provide AD/MDM report of local administrator group members.", "Sample endpoints for unauthorized local admin", "Confirm only approved break-glass accounts hold local admin privileges.", "TOE"),
    ("E", "Shared biometric/RFID cards at Data Centre", "PEOPLE", "Untraceable physical entry into critical server racks", "Insider sabotage or unauthorized hardware access", "Enforce individual MFA biometric entry with quarterly access recertification", "PREVENTIVE", "AUTOMATED", "DC Entry Logs & Access Matrix", "Provide 90-day DC biometric logs and active authorized staff list.", "Reconcile DC access list with HR active staff", "Confirm terminated/transferred staff revoked within 24 hours; zero shared badges.", "TOE"),
    ("E", "Untested UPS/DG failover and fire suppression at DC", "PROCESS", "Power outage or fire disables primary Data Centre unexpectedly", "Prolonged CBS downtime and hardware loss", "Conduct semi-annual UPS/DG load tests and FM-200 gas inspection", "DETECTIVE", "MANUAL", "UPS/DG & Fire Drill Reports", "Provide latest load test certificates and fire suppression maintenance logs.", "Inspect physical resilience test certificates", "Verify semi-annual test completion and zero overdue critical defects.", "TOE"),
    ("F", "No automated threshold alerts for CPU/storage headroom", "SYSTEM_IT", "Core banking or UPI gateway exhausts disk/CPU during peak cycles", "Transaction declines and service outage", "Configure automated 70%/85% capacity alerts with quarterly forecast", "DETECTIVE", "AUTOMATED", "Capacity Dashboard & Alert Logs", "Provide 6-month utilization graphs and alert threshold configuration.", "Review capacity alerts and remediation tickets", "Confirm peak utilization alerts fired and expansion was completed timely.", "TOE"),
    ("F", "Unreviewed transaction growth projections pre-festive season", "GOVERNANCE", "Payment switch capacity fails under sudden volume spike", "Payment settlement delay and customer complaints", "Perform semi-annual stress testing and peak capacity planning sign-off", "PREVENTIVE", "MANUAL", "Peak Load Stress Test Report", "Provide load-test results covering 2x peak TPS and sign-off minutes.", "Validate load-test headroom against peak TPS", "Confirm tested capacity exceeds projected peak volume by >=30%.", "TOD"),
    ("G", "Default vendor passwords left on network/DB appliances", "SYSTEM_IT", "Attackers gain admin access using published default credentials", "Full takeover of network or database infrastructure", "Enforce hardened baseline build checklist removing defaults pre-production", "PREVENTIVE", "SEMI_AUTOMATED", "Hardening Baseline Checklist", "Provide pre-go-live hardening sign-off and credential rotation proof.", "Sample production servers for default credentials", "Inspect baseline scan output showing zero default passwords/accounts.", "TOE"),
    ("G", "No periodic configuration drift scanning against CIS benchmarks", "SYSTEM_IT", "Post-build changes weaken TLS, SSH, or firewall hardening silently", "Expanded attack surface and compliance failure", "Run monthly automated CIS benchmark scans with 30-day drift closure", "DETECTIVE", "AUTOMATED", "CIS Benchmark Scan Summary", "Provide last 3 monthly CIS scan reports and exception register.", "Verify CIS drift remediation SLA compliance", "Check open high-severity baseline deviations aged >30 days.", "TOE"),
    ("H", "Flat network lacking segmentation between branch and CBS", "SYSTEM_IT", "Branch endpoint malware spreads laterally into core banking VLAN", "Bank-wide ransomware propagation", "Implement micro-segmentation and strict firewall ACLs between zones", "PREVENTIVE", "AUTOMATED", "Network Architecture & VLAN ACLs", "Provide current network diagram and inter-zone firewall ruleset.", "Inspect east-west segmentation rules", "Confirm branch/user VLANs cannot reach CBS/DB ports directly.", "TOD"),
    ("H", "Stale and overly permissive ANY-ANY firewall rules", "PROCESS", "Unnecessary open ports expose internal banking services", "Unauthorized access to sensitive internal systems", "Conduct semi-annual firewall rule review and remove unused/ANY rules", "DETECTIVE", "SEMI_AUTOMATED", "Firewall Rule Review Sign-Off", "Provide full firewall rule dump and latest semi-annual review log.", "Sample firewall rules for ANY-ANY or expired entries", "Identify overly broad rules lacking business justification or expiry.", "TOE"),
    ("I", "Code deployed without SAST/DAST security scans", "SYSTEM_IT", "SQL injection or broken auth flaws ship into internet banking", "Direct customer account takeover and data breach", "Enforce CI/CD SAST/DAST gates blocking releases with High findings", "PREVENTIVE", "AUTOMATED", "CI/CD Pipeline Scan Reports", "Provide scan outputs for 15 recent production releases.", "Verify security gate enforcement before prod release", "Confirm zero unresolved High/Critical SAST/DAST findings released.", "TOE"),
    ("I", "Production code pushed without independent peer review", "PEOPLE", "Logic flaws or hardcoded secrets slip into production apps", "Fraudulent transaction execution or credential leak", "Mandate dual peer code review and secret-scanning before merge", "PREVENTIVE", "AUTOMATED", "PR Approval & Secret Scan Logs", "Provide repository branch-protection settings and sample PR approvals.", "Sample 20 production commits for maker-checker review", "Confirm author != approver and branch protection prevents direct pushes.", "TOE"),
    ("J", "Critical databases and PAM logs not onboarded to SIEM", "SYSTEM_IT", "Privileged misuse or data dumps occur without SOC visibility", "Delayed detection of insider fraud or intrusion", "Maintain 100% SIEM log onboarding matrix reconciled monthly with CMDB", "DETECTIVE", "AUTOMATED", "SIEM Onboarding Reconciliation", "Provide CMDB-vs-SIEM active source count and silence alerts.", "Reconcile critical asset list against live SIEM feeds", "Verify 100% of Tier-1 apps, DBs, and firewalls actively log to SIEM.", "TOE"),
    ("J", "Audit log retention below RBI 180-day/regulatory requirement", "GOVERNANCE", "Insufficient historical logs for forensic investigation after breach", "Inability to determine breach scope or satisfy regulator", "Enforce WORM/immutable log archival with NTP time sync and >=180d online retention", "PREVENTIVE", "AUTOMATED", "SIEM Retention & NTP Config", "Provide storage retention settings and NTP sync status report.", "Verify log retention period and immutability", "Confirm oldest searchable log meets policy and timestamps match IST/UTC NTP.", "TOE"),
    ("K", "Critical CVEs left unpatched beyond SLA window", "PROCESS", "Known exploitable vulnerabilities remain open on public/internal hosts", "Remote code execution and system compromise", "Track patch SLAs (Critical 7d, High 30d) with automated patch deployment", "CORRECTIVE", "AUTOMATED", "Patch Compliance & Aging Report", "Provide WSUS/SCCM/patch tracker showing SLA aging by severity.", "Check overdue critical/high patch compliance", "Verify zero internet-facing hosts carry unpatched Critical CVEs >7 days.", "TOE"),
    ("K", "Emergency changes pushed to production without retro-CAB", "GOVERNANCE", "Unapproved changes introduce outages or security regressions", "Production instability and unreviewed control bypass", "Require emergency ticket, dual approval, and post-implementation CAB review", "DETECTIVE", "MANUAL", "Emergency Change Register", "Provide 6-month emergency change list and retro-CAB minutes.", "Sample 15 emergency changes for retro-CAB closure", "Confirm business justification, approvals, and post-change validation exist.", "TOE"),
    ("L", "Separated employee accounts remain active past exit date", "PEOPLE", "Ex-employees retain VPN, email, or CBS access after resignation", "Unauthorized access, data theft, or fraud", "Automate HRMS-to-IAM deprovisioning within 24 hours of exit", "PREVENTIVE", "AUTOMATED", "HR Separation vs AD/CBS Log", "Provide 6-month exited employee list with AD/CBS disable timestamps.", "Reconcile separated staff against active IAM accounts", "Confirm 0 active accounts belong to exited employees.", "TOE"),
    ("L", "Generic shared admin IDs used without PAM checkout", "SYSTEM_IT", "Actions performed as root/admin cannot be attributed to a person", "Loss of non-repudiation and insider abuse risk", "Vault privileged IDs in PAM with session recording and named checkout", "PREVENTIVE", "AUTOMATED", "PAM Vault Coverage & Session Logs", "Provide PAM onboarded target list and 30-day checkout logs.", "Sample privileged sessions for named attribution", "Verify direct login disabled and every session links to an individual user.", "TOE"),
    ("M", "Teleworking endpoints connect without MFA or device posture check", "SYSTEM_IT", "Compromised home laptop accesses internal network via stolen password", "Remote intrusion into corporate/banking VLAN", "Enforce MFA + MDM/EDR compliance check before VPN/ZTNA tunnel grants access", "PREVENTIVE", "AUTOMATED", "VPN/ZTNA Conditional Access Policy", "Provide VPN authentication rules and failed posture-check logs.", "Verify non-compliant device blocked by VPN", "Confirm MFA + healthy EDR required for every remote session.", "TOE"),
    ("M", "Unencrypted home network sessions lacking idle timeout", "SYSTEM_IT", "Abandoned remote sessions hijacked on shared devices", "Unauthorized transaction approval or data view", "Enforce TLS VPN encryption and 15-minute idle session termination", "PREVENTIVE", "AUTOMATED", "VPN Session Timeout Config", "Provide gateway timeout policy and sample session disconnect logs.", "Verify idle timeout configured <=15 minutes", "Inspect gateway config and test disconnect behavior.", "TOD"),
    ("N", "High-value digital transfers lack adaptive MFA/device binding", "SYSTEM_IT", "Account takeover leads to fraudulent IMPS/NEFT/UPI payouts", "Direct customer financial loss and liability claims", "Enforce SIM/device binding and out-of-band MFA for high-value transfers", "PREVENTIVE", "AUTOMATED", "Digital Auth Policy & Logs", "Provide channel authentication matrix and transaction step-up logs.", "Verify step-up MFA on high-value payment flows", "Confirm device binding + OTP/biometric enforced per RBI directions.", "TOE"),
    ("N", "Weak OTP lockout allowing brute-force verification attempts", "SYSTEM_IT", "Attackers guess 6-digit OTPs to bypass customer login", "Unauthorized digital banking access", "Cap OTP retries at 3 attempts with HMAC hashing and short TTL", "PREVENTIVE", "AUTOMATED", "OTP Rate-Limit & Lockout Config", "Provide auth gateway OTP TTL, max retry, and lockout settings.", "Test OTP lockout after 3 invalid attempts", "Confirm challenge invalidates automatically after 3 failed tries.", "TOE"),
    ("O", "Missing SPF/DKIM/DMARC enforcement on bank email domain", "SYSTEM_IT", "External attackers spoof bank domain to phish customers and staff", "Credential harvesting and payment diversion fraud", "Deploy SPF, DKIM, and DMARC with p=reject on primary banking domains", "PREVENTIVE", "AUTOMATED", "DNS Mail Auth Records", "Provide live TXT records for SPF, DKIM, and DMARC plus aggregate reports.", "Validate DMARC enforcement posture", "Confirm DMARC policy is set to p=reject with active reporting.", "TOD"),
    ("O", "Unencrypted SMTP relays transmitting sensitive customer reports", "SYSTEM_IT", "Email bodies containing PII intercepted in transit", "Confidentiality breach of customer statements", "Mandate TLS 1.2+/1.3 opportunistic/forced encryption on outbound mail", "PREVENTIVE", "AUTOMATED", "Mail Gateway TLS Policy", "Provide SMTP relay TLS configuration and delivery cipher logs.", "Inspect outbound SMTP TLS enforcement", "Confirm unencrypted relay disabled for sensitive domains.", "TOD"),
    ("P", "Open USB ports permitting unencrypted removable media", "SYSTEM_IT", "Malware introduced or customer data copied onto personal pen drives", "Data leakage and air-gap malware infection", "Block USB mass storage via MDM/EDR; allow encrypted approved exceptions only", "PREVENTIVE", "AUTOMATED", "USB Control Policy & Exceptions", "Provide endpoint USB block policy and active exception register.", "Verify USB exception approvals and expiry", "Confirm unauthorized USB drives fail to mount and exceptions expire <=90d.", "TOE"),
    ("P", "Lack of malware scanning on authorized media transfer kiosks", "PROCESS", "Infected vendor patch media enters restricted server zones", "Ransomware/trojan injection into isolated segments", "Mandate dual-engine scan kiosk with ticket log before media ingestion", "DETECTIVE", "SEMI_AUTOMATED", "Media Scan Kiosk Logs", "Provide last 90-day kiosk scan logs and signature update history.", "Review media scan records and AV signature freshness", "Confirm every transfer ticket has clean AV scan log.", "TOE"),
    ("Q", "Third-party vendors onboarded without cyber due diligence", "BC_VENDOR", "Weakly secured vendor exposes bank APIs or customer data", "Supply-chain breach and RBI outsourcing penalty", "Require pre-onboarding ISO 27001/SOC 2 review and cyber clause sign-off", "PREVENTIVE", "MANUAL", "Vendor Due Diligence Pack", "Provide vendor risk assessment checklist, SOC 2 report, and SLA contract.", "Sample critical vendors for cyber due diligence", "Confirm right-to-audit, breach SLA, and clean-exit clauses in contracts.", "TOE"),
    ("Q", "No periodic review of outsourced vendor SLA and access", "BC_VENDOR", "Dormant vendor VPN accounts remain active after contract end", "Unauthorized third-party backdoor access", "Conduct annual vendor cyber reassessment and revoke access on exit", "DETECTIVE", "MANUAL", "Vendor Review & Offboarding Log", "Provide active vendor list, last review date, and terminated vendor access dump.", "Reconcile terminated vendors against active VPN/IAM", "Confirm zero active accounts remain for offboarded vendors.", "TOE"),
    ("R", "Encryption keys hardcoded in source code or config files", "SYSTEM_IT", "Anyone reading repo/backup decrypts sensitive PII and tokens", "Mass compromise of encrypted customer data", "Store master keys in HSM/KMS with automated rotation and secret scanning", "PREVENTIVE", "AUTOMATED", "HSM/KMS Key Inventory & Rotation", "Provide KMS key rotation policy and repo secret-scan results.", "Inspect key storage and rotation evidence", "Confirm zero plaintext keys in code/env templates; rotation <=12m.", "TOE"),
    ("R", "Legacy TLS 1.0/1.1 or weak ciphers active on public portals", "SYSTEM_IT", "Man-in-the-middle downgrade exposes customer banking traffic", "Session hijacking and regulatory non-compliance", "Disable TLS <1.2 and enforce strong AEAD cipher suites across all gateways", "PREVENTIVE", "AUTOMATED", "SSL/TLS Scan Report", "Provide external SSL Labs/scanner report for all internet-facing IPs.", "Verify zero weak TLS protocols/ciphers", "Confirm every public endpoint enforces TLS 1.2/1.3 only.", "TOE"),
    ("S", "Missing automated reconciliation on payment STP feeds", "PROCESS", "Silent duplicate payouts or dropped settlement transactions", "Direct financial loss and reconciliation backlog", "Enforce automated idempotency keys and T+0 three-way STP reconciliation", "DETECTIVE", "AUTOMATED", "STP Reconciliation & Exception Log", "Provide 30-day STP reconciliation summaries and open break aging.", "Review STP break clearance TAT", "Confirm breaks aged >T+1 are escalated and resolved with root cause.", "TOE"),
    ("S", "Lack of integrity checksums on batch payment files", "SYSTEM_IT", "Tampered payment file processed straight through without detection", "Unauthorized fund transfers via altered batch files", "Sign and verify SHA-256 checksums + maker-checker totals on STP batches", "PREVENTIVE", "AUTOMATED", "Batch File Hash Verification Logs", "Provide sample batch manifest hashes and gateway rejection logs.", "Test rejection of altered batch checksum", "Confirm gateway rejects any file with mismatched hash or count.", "TOE"),
    ("T", "SOC monitoring limited to business hours instead of 24x7", "GOVERNANCE", "After-hours ransomware or fraud alerts sit unactioned until morning", "Severe blast-radius expansion during nights/weekends", "Operate 24x7 SOC triage with documented P1/P2 escalation SLAs", "DETECTIVE", "AUTOMATED", "SOC Roster & Alert Response MTTR", "Provide 90-day SOC shift roster and P1/P2 acknowledgement MTTR report.", "Verify off-hours P1 alert response SLA", "Sample 15 night/weekend P1 alerts for MTTR <=15 minutes.", "TOE"),
    ("T", "Stale SIEM correlation rules failing to detect modern TTPs", "PROCESS", "No alerts trigger for living-off-the-land or privilege escalation attacks", "Prolonged attacker dwell time inside bank network", "Review and tune SIEM use cases quarterly against MITRE ATT&CK", "DETECTIVE", "SEMI_AUTOMATED", "SIEM Use-Case Tuning Report", "Provide active correlation rule catalog and quarterly tuning minutes.", "Inspect SIEM rule coverage and false-positive tuning", "Confirm critical MITRE tactics map to tested, active rules.", "TOD"),
    ("U", "Unverified EDR deployment leaving endpoint visibility gaps", "SYSTEM_IT", "Endpoints lack real-time behavioral detection and containment", "Uncontained malware spread across branch/HO endpoints", "Enforce >=98% EDR agent health monitored weekly with auto-remediation", "DETECTIVE", "AUTOMATED", "EDR Fleet Health Dashboard", "Provide active AD host count vs healthy EDR agent count.", "Reconcile AD computers against EDR console", "Investigate missing or stale (>7d heartbeat) EDR agents.", "TOE"),
    ("U", "Threat intelligence IOCs not auto-blocked on firewall/proxy", "SYSTEM_IT", "Known malicious C2 IPs/domains remain reachable from bank network", "Command-and-control beaconing and data theft", "Automate CERT-In/ISAC IOC feed ingestion into firewall, DNS, and EDR", "PREVENTIVE", "AUTOMATED", "TI Feed Sync & Block Logs", "Provide threat feed integration status and 30-day block hit count.", "Verify IOC feed freshness and blocking action", "Confirm feeds sync daily and match alerts trigger auto-containment.", "TOE"),
    ("V", "No annual phishing simulation or targeted staff awareness", "PEOPLE", "Employees click credential-harvesting links and approve MFA fatigue", "Account takeover and initial ransomware foothold", "Run quarterly phishing simulations with mandatory retraining for repeat clickers", "PREVENTIVE", "SEMI_AUTOMATED", "Phishing Campaign Metrics", "Provide last 2 phishing drill reports, click rates, and retraining completion.", "Verify retraining completion for clickers", "Confirm >=95% staff completed cyber awareness and repeat clickers retrained.", "TOE"),
    ("V", "Slow takedown of fake banking lookalike domains/apps", "PROCESS", "Customers defrauded via spoofed websites and malicious APK clones", "Customer financial loss and brand damage", "Deploy continuous brand-monitoring service with <=48h takedown SLA", "CORRECTIVE", "SEMI_AUTOMATED", "Brand Protection Takedown Log", "Provide detected lookalike domains/apps and takedown closure timestamps.", "Check lookalike domain takedown turnaround", "Confirm average takedown SLA meets policy and alerts reach fraud team.", "TOE"),
    ("W", "Irregular VAPT cadence or unverified closure of findings", "PROCESS", "Internet-facing apps stay exposed to known exploitable flaws", "Direct public breach of digital banking channels", "Conduct semi-annual/annual VAPT via CERT-In empanelled auditor with re-test", "DETECTIVE", "MANUAL", "VAPT Report & Re-Validation Pack", "Provide latest VAPT report, closure tracker, and independent re-test proof.", "Verify High/Medium VAPT findings re-tested", "Confirm zero overdue open High findings without accepted risk waiver.", "TOE"),
    ("W", "Scope excludes APIs and mobile banking backends from PT", "GOVERNANCE", "Broken API auth/IDOR vulnerabilities miss penetration testing", "Mass PII scraping or unauthorized fund movement", "Maintain complete API/mobile inventory included in every VAPT scope", "PREVENTIVE", "MANUAL", "API Inventory vs VAPT Scope Sheet", "Provide API gateway inventory mapped against last VAPT scope letter.", "Confirm 100% public APIs covered in PT scope", "Verify shadow/external APIs are included in testing schedule.", "TOD"),
    ("X", "Red teaming findings tracked outside formal remediation SLA", "GOVERNANCE", "Adversarial attack paths discovered remain open indefinitely", "Repeat compromise via identical kill chain", "Log Red Team gaps into PRAMAAN OBS/ACT with Board ITSC tracking", "CORRECTIVE", "MANUAL", "Red Team Report & Action Tracker", "Provide executive Red Team summary and open OBS/ACT closure status.", "Track Red Team kill-chain remediation progress", "Confirm Board oversight and timely closure of critical attack paths.", "TOE"),
    ("Y", "DR drill performed only as tabletop without live failover", "PROCESS", "Bank cannot restore CBS within approved RTO/RPO during disaster", "Multi-day banking outage and RBI regulatory action", "Execute semi-annual live DC-to-DR failover drills measuring actual RTO/RPO", "CORRECTIVE", "MANUAL", "Live DR Drill Report & Timings", "Provide actual failover/failback timestamps, transaction checks, and sign-off.", "Verify actual RTO/RPO against policy targets", "Confirm live switchover achieved target RTO/RPO with zero data loss.", "TOE"),
    ("Y", "Backups stored online without immutable/air-gapped copies", "SYSTEM_IT", "Ransomware deletes production and backup snapshots simultaneously", "Unrecoverable data loss destroying bank operations", "Maintain 3-2-1 backups with immutable WORM/air-gapped copy and restore tests", "CORRECTIVE", "AUTOMATED", "Immutable Backup & Restore Proof", "Provide backup immutability config and last 3 quarterly restore test logs.", "Verify backup immutability and restore success", "Confirm offline/WORM lock enabled and restore verified checksum-clean.", "TOE"),
    ("Z", "Missing 6-hour CERT-In / RBI cyber incident reporting drill", "GOVERNANCE", "Teams miss mandatory statutory reporting deadlines during live breach", "Regulatory fine and chaotic incident escalation", "Conduct annual IR tabletop simulation validating 6-hour reporting & forensics", "CORRECTIVE", "MANUAL", "IR Playbook & Tabletop Report", "Provide updated IR playbook, escalation matrix, and tabletop lessons learned.", "Verify CERT-In/RBI reporting workflow readiness", "Confirm contact rosters current, forensics retainer active, and SLA drilled.", "TOE"),
]


async def main() -> None:
    if len(ENTITIES_26) != 26:
        raise ValueError(f"Expected 26 entities, got {len(ENTITIES_26)}")
    if len(LIBRARY_50) != 50:
        raise ValueError(f"Expected 50 library records, got {len(LIBRARY_50)}")

    async with AsyncSessionLocal() as s:
        # 1. Clear dependent child tables + audit_entities + 5 library master tables (preserve WORM audit_logs!)
        for tbl in (
            "entity_parameter_scores",
            "audit_co_spocs",
            "audit_timesheets",
            "workpaper_review_notes",
            "report_exports",
            "audit_checklists",
            "audit_indents",
            "extension_requests",
            "action_plans",
            "observation_rcas",
            "observations",
            "audit_scope_risks",
            "kickoff_nominations",
            "audits",
            "annual_audit_plans",
            "entity_risk_assessments",
            "audit_entities",
            "control_standard_mapping",
            "master_checklist_templates",
            "master_indent_templates",
            "master_controls",
            "master_risks",
            "master_causes",
        ):
            await s.execute(text(f"DELETE FROM {tbl}"))  # noqa: S608

        # 2. Reset 2026 sequences for ENT, CAU, RSK, CTR, IND, CHK
        for pref in ("ENT", "CAU", "RSK", "CTR", "IND", "CHK"):
            await s.execute(
                text(
                    "INSERT INTO id_sequences (prefix, year, last_val) VALUES (:p, 2026, 0) "
                    "ON CONFLICT (prefix, year) DO UPDATE SET last_val = 0"
                ),
                {"p": pref},
            )

        # 3. Insert exact 26 entities
        for idx, (name, etype, activity, head, outsourced) in enumerate(ENTITIES_26, start=1):
            did = f"ENT-2026-{idx:09d}"
            s.add(
                AuditEntity(
                    display_id=did,
                    entity_name=name,
                    entity_type=etype,
                    business_activity=activity,
                    department_head_email=head,
                    is_fraud_prone=etype == "PRODUCT",
                    is_aml_cft=False,
                    is_critical_it=etype == "IT_SYSTEM",
                    is_outsourced=outsourced,
                )
            )
        await s.execute(text("UPDATE id_sequences SET last_val = 26 WHERE prefix = 'ENT' AND year = 2026"))

        # 4. Insert exactly 50 logically linked CAU -> RSK -> CTR (mapped to both CAU & RSK) -> IND -> CHK
        for idx, item in enumerate(LIBRARY_50, start=1):
            (
                dom, cau_title, cau_cat, rsk_ev, rsk_conseq,
                ctr_title, ctr_type, auto_lvl,
                ind_title, ind_desc, chk_title, chk_proc, ttype,
            ) = item
            cau = MasterCause(
                display_id=f"CAU-2026-{idx:09d}",
                title=f"[{dom}] {cau_title}",
                description=f"Domain [{dom}] root vulnerability: {cau_title}.",
                category=cau_cat,
            )
            s.add(cau)
            await s.flush()

            rsk = MasterRisk(
                display_id=f"RSK-2026-{idx:09d}",
                cause_id=cau.id,
                risk_event=f"[{dom}] {rsk_ev}",
                potential_consequence=rsk_conseq,
                risk_statement=f"Risk of {rsk_conseq} due to [{dom}] {rsk_ev}",
            )
            s.add(rsk)
            await s.flush()

            ctr = MasterControl(
                display_id=f"CTR-2026-{idx:09d}",
                cause_id=cau.id,
                risk_id=rsk.id,
                control_title=f"[{dom}] {ctr_title}",
                control_description=f"Control addressing [{dom}] {cau_title}: {ctr_title}.",
                control_type=ctr_type,
                automation_level=auto_lvl,
            )
            s.add(ctr)
            await s.flush()

            s.add(
                MasterIndentTemplate(
                    display_id=f"IND-2026-{idx:09d}",
                    control_id=ctr.id,
                    title=f"[{dom}] {ind_title}",
                    request_description=ind_desc,
                )
            )
            s.add(
                MasterChecklistTemplate(
                    display_id=f"CHK-2026-{idx:09d}",
                    control_id=ctr.id,
                    step_title=f"[{dom}] {chk_title}",
                    test_procedure=chk_proc,
                    test_type=ttype,
                )
            )

        for pref in ("CAU", "RSK", "CTR", "IND", "CHK"):
            await s.execute(text("UPDATE id_sequences SET last_val = 50 WHERE prefix = :p AND year = 2026"), {"p": pref})

        await s.commit()
        stats = await index_entire_project(s)
        print("[OK] Seeded 26 Entities + 50 each of CAU, RSK, CTR, IND, CHK.")
        print("[OK] Re-indexed AI knowledge base:", stats)


if __name__ == "__main__":
    asyncio.run(main())
