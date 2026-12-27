from __future__ import annotations

import json
import re
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_admin_or_audit_function, require_audit_function
from app.core.audit_logger import write_audit_log
from app.core.database import get_db
from app.core.ids import generate_display_id
from app.core.time_utils import format_ist, utc_now
from app.models.foundation import AuditLog, DomainWhitelist, IdSequence, User
from app.models.rbia import CustomFieldDefinition

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/foundation-summary")
async def foundation_summary(
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    active_users = (await session.execute(select(func.count(User.id)).where(User.is_active.is_(True)))).scalar_one()
    log_events = (await session.execute(select(func.count(AuditLog.id)))).scalar_one()
    blocked_events = (
        await session.execute(select(func.count(AuditLog.id)).where(AuditLog.action_type.in_(["LOGIN_FAIL", "ACCESS_BLOCKED"])))
    ).scalar_one()
    custom_fields = (
        await session.execute(select(func.count(CustomFieldDefinition.id)).where(CustomFieldDefinition.is_active.is_(True)))
    ).scalar_one()
    seq_rows = (
        await session.execute(
            select(IdSequence)
            .where(IdSequence.year == utc_now().year)
            .order_by(IdSequence.prefix)
        )
    ).scalars().all()
    return {
        "active_tier1_users": int(active_users),
        "immutable_log_events": int(log_events),
        "blocked_access_events": int(blocked_events),
        "custom_fields_active": int(custom_fields),
        "sequences": [
            {
                "prefix": s.prefix.strip(),
                "year": s.year,
                "last_val": int(s.last_val),
                "next_display_id": f"{s.prefix.strip()}-{s.year}-{int(s.last_val) + 1:09d}",
            }
            for s in seq_rows
        ],
    }


class UserCreateIn(BaseModel):
    email: EmailStr
    full_name: str
    role: str
    department: str
    is_audit_function: bool = True
    audit_tenure_start_date: date | None = None


class DomainIn(BaseModel):
    domain: str
    is_external_vendor_override: bool = False


class CustomFieldIn(BaseModel):
    target_module: str
    field_key: str
    label: str
    field_type: str
    options_json: list[str] | None = None
    is_required: bool = False


@router.get("/users")
async def list_users(
    principal: Principal = Depends(require_admin_or_audit_function),
    session: AsyncSession = Depends(get_db),
):
    rows = (await session.execute(select(User).order_by(User.id.desc()))).scalars().all()
    return [
        {
            "id": u.id,
            "display_id": u.display_id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "department": u.department,
            "is_audit_function": u.is_audit_function,
            "audit_tenure_start_date": u.audit_tenure_start_date.isoformat() if u.audit_tenure_start_date else None,
            "is_active": u.is_active,
            "created_at_ist": format_ist(u.created_at_utc),
        }
        for u in rows
    ]


@router.post("/users", status_code=201)
async def create_user(
    payload: UserCreateIn,
    request: Request,
    principal: Principal = Depends(require_admin_or_audit_function),
    session: AsyncSession = Depends(get_db),
):
    if principal.role not in ("HIA_CAE", "Sys_Admin"):
        raise HTTPException(status_code=403, detail="Only HIA_CAE or Sys_Admin may register users.")
    if principal.role == "Sys_Admin" and (payload.role in {"HIA_CAE", "Audit_Manager", "Auditor"} or payload.is_audit_function):
        raise HTTPException(
            status_code=403,
            detail="Sys_Admin may only provision non-audit roles (is_audit_function=false).",
        )
    if not payload.full_name.strip() or not payload.department.strip():
        raise HTTPException(status_code=422, detail="full_name and department cannot be empty.")
    valid_roles = {"HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly", "Sys_Admin"}
    if payload.role not in valid_roles:
        raise HTTPException(status_code=422, detail=f"Invalid role '{payload.role}'. Must be one of: {', '.join(sorted(valid_roles))}.")
    clean_email = payload.email.strip().lower()
    email_domain = clean_email.split("@")[-1]
    if not (await session.execute(select(DomainWhitelist.id).where(DomainWhitelist.domain == email_domain))).scalar_one_or_none():
        raise HTTPException(status_code=422, detail=f"Email domain '@{email_domain}' is not whitelisted.")
    existing_user = (await session.execute(select(User).where(User.email == clean_email))).scalar_one_or_none()
    if existing_user:
        raise HTTPException(status_code=409, detail="A user with this email already exists.")
    display_id = await generate_display_id(session, "USR", year=utc_now().year)
    user = User(
        display_id=display_id,
        email=clean_email,
        full_name=payload.full_name.strip(),
        role=payload.role,
        department=payload.department.strip(),
        is_audit_function=False if payload.role == "Sys_Admin" else payload.is_audit_function,
        audit_tenure_start_date=payload.audit_tenure_start_date,
        is_active=True,
    )
    session.add(user)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="USR",
        action_type="CREATE",
        record_id=display_id,
        new_value_json={"email": user.email, "role": user.role},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"display_id": display_id, "email": user.email, "role": user.role}


@router.get("/domains")
async def list_domains(
    principal: Principal = Depends(require_admin_or_audit_function),
    session: AsyncSession = Depends(get_db),
):
    rows = (await session.execute(select(DomainWhitelist).order_by(DomainWhitelist.domain))).scalars().all()
    return [
        {
            "id": d.id,
            "domain": d.domain,
            "is_external_vendor_override": d.is_external_vendor_override,
            "updated_by_email": d.updated_by_email,
        }
        for d in rows
    ]


@router.post("/domains", status_code=201)
async def add_domain(
    payload: DomainIn,
    request: Request,
    principal: Principal = Depends(require_admin_or_audit_function),
    session: AsyncSession = Depends(get_db),
):
    import re

    if payload.is_external_vendor_override and principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE may enable external vendor domain overrides.")
    if principal.role not in ("HIA_CAE", "Sys_Admin"):
        raise HTTPException(status_code=403, detail="Only HIA_CAE or Sys_Admin may manage domain whitelist.")
    clean_domain = payload.domain.strip().lower().lstrip("@")
    if not clean_domain or not re.match(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$", clean_domain):
        raise HTTPException(status_code=422, detail="Invalid domain format (e.g. yourbank.com or bank.in).")
    existing_domain = (
        await session.execute(select(DomainWhitelist).where(DomainWhitelist.domain == clean_domain))
    ).scalar_one_or_none()
    if existing_domain:
        raise HTTPException(status_code=409, detail="This domain is already whitelisted.")
    dom = DomainWhitelist(
        domain=clean_domain,
        is_external_vendor_override=payload.is_external_vendor_override,
        updated_by_email=principal.email,
    )
    session.add(dom)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="USR",
        action_type="OVERRIDE" if dom.is_external_vendor_override else "CREATE",
        record_id=dom.domain,
        new_value_json={"external_override": dom.is_external_vendor_override},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"domain": dom.domain, "is_external_vendor_override": dom.is_external_vendor_override}


@router.get("/custom-fields")
async def list_custom_fields(
    target_module: str | None = None,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    stmt = select(CustomFieldDefinition).where(CustomFieldDefinition.is_active.is_(True))
    if target_module:
        stmt = stmt.where(CustomFieldDefinition.target_module == target_module.upper())
    rows = (await session.execute(stmt.order_by(CustomFieldDefinition.target_module, CustomFieldDefinition.id))).scalars().all()
    return [
        {
            "id": f.id,
            "target_module": f.target_module,
            "field_key": f.field_key,
            "label": f.label,
            "field_type": f.field_type,
            "options_json": f.options_json,
            "is_required": f.is_required,
        }
        for f in rows
    ]


@router.post("/custom-fields", status_code=201)
async def create_custom_field(
    payload: CustomFieldIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    if principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE may add custom field definitions.")
    clean_module = payload.target_module.strip().upper()
    clean_field_type = payload.field_type.strip().upper()
    clean_field_key = payload.field_key.strip().lower()
    if clean_module not in {"ENT", "AUD", "OBS"}:
        raise HTTPException(status_code=422, detail="target_module must be ENT, AUD, or OBS.")
    if clean_field_type not in {"TEXT", "NUMBER", "DROPDOWN", "DATE", "FILE"}:
        raise HTTPException(status_code=422, detail="field_type must be TEXT, NUMBER, DROPDOWN, DATE, or FILE.")
    if not re.match(r"^[a-z_][a-z0-9_]{1,79}$", clean_field_key):
        raise HTTPException(status_code=422, detail="field_key must match ^[a-z_][a-z0-9_]{1,79}$.")
    if not payload.label.strip():
        raise HTTPException(status_code=422, detail="label cannot be empty.")
    if clean_field_type == "DROPDOWN" and not payload.options_json:
        raise HTTPException(status_code=422, detail="DROPDOWN custom fields require non-empty options_json.")
    existing_field = (
        await session.execute(
            select(CustomFieldDefinition).where(
                CustomFieldDefinition.target_module == clean_module,
                CustomFieldDefinition.field_key == clean_field_key,
            )
        )
    ).scalar_one_or_none()
    if existing_field:
        raise HTTPException(status_code=409, detail="This custom field key already exists for the selected module.")
    field = CustomFieldDefinition(
        target_module=clean_module,
        field_key=clean_field_key,
        label=payload.label.strip(),
        field_type=clean_field_type,
        options_json=payload.options_json,
        is_required=payload.is_required,
    )
    session.add(field)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name=field.target_module,
        action_type="CREATE",
        record_id=field.field_key,
        new_value_json={"label": field.label, "field_type": field.field_type},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"id": field.id, "target_module": field.target_module, "field_key": field.field_key}


@router.post("/full-bank-export")
async def full_bank_export(
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """RBI Outsourcing Clean-Exit: HIA_CAE-only full bank data export as ZIP (JSON tables + manifest)."""
    import json
    import re
    import zipfile

    from fastapi.responses import StreamingResponse
    from sqlalchemy import text

    if principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE may execute full bank data export.")

    # Exclude ephemeral auth secrets (session token hashes, magic link hashes & OTP challenges) from clean-exit export
    excluded_tables = {"auth_sessions", "otp_challenges", "magic_links", "alembic_version"}
    ident_re = re.compile(r"^[a-z_][a-z0-9_]*$")

    tables_res = await session.execute(
        text("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename")
    )
    table_names = [
        row[0] for row in tables_res.fetchall()
        if row[0] not in excluded_tables
        and not row[0].startswith("audit_logs_")
        and ident_re.match(row[0])
    ]

    import hashlib
    import tempfile

    buf = tempfile.SpooledTemporaryFile(max_size=16 * 1024 * 1024)
    manifest: dict[str, dict[str, object]] = {}
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for tbl in table_names:
            rows = (await session.execute(text(f'SELECT * FROM "{tbl}"'))).mappings().all()  # noqa: S608
            data = [dict(r) for r in rows]
            payload_bytes = json.dumps(data, indent=2, default=str).encode("utf-8")
            manifest[tbl] = {"rows": len(data), "sha256": hashlib.sha256(payload_bytes).hexdigest()}
            zf.writestr(f"tables/{tbl}.json", payload_bytes)
        zf.writestr("manifest.json", json.dumps({"exported_by": principal.email, "excluded_ephemeral": sorted(excluded_tables), "tables": manifest}, indent=2))

    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ADMIN",
        action_type="EXPORT",
        record_id="FULL_BANK_EXPORT",
        new_value_json={"table_count": len(table_names), "manifest": manifest},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    buf.seek(0)

    def _iter_zip():
        try:
            while chunk := buf.read(65536):
                yield chunk
        finally:
            buf.close()

    return StreamingResponse(
        _iter_zip(),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="pramaan_full_bank_export.zip"'},
    )


class PolicyConfigUpdateIn(BaseModel):
    bank_name: str = "Small Finance Bank"
    primary_domain: str = "yourbank.com"
    financial_year_start_month: int = 4
    currency_symbol: str = "₹"
    low_max: str = "1.66"
    medium_max: str = "2.33"
    high_max: str = "3.00"
    freq_eh_vh_h_months: int = 12
    freq_medium_months: int = 24
    freq_low_months: int = 36
    regulatory_ceiling_months: int = 36
    ceiling_watch_months: int = 30
    ceiling_warn_months: int = 33
    fin_low_max_inr: str = "1000000.00"
    fin_med_max_inr: str = "10000000.00"
    rbi_fmr_threshold_inr: str = "100000.00"
    customer_high_threshold: int = 100
    deduct_high_obs: str = "15.00"
    deduct_med_obs: str = "5.00"
    deduct_low_obs: str = "1.00"
    deduct_repeat_obs: str = "5.00"
    deduct_chk_fail_per_pct: str = "0.50"
    high_obs_anti_dilution_cap: str = "69.99"
    extension_abuse_threshold: int = 2
    staff_tenure_min_years: int = 3
    otp_ttl_minutes: int = 5
    otp_max_attempts: int = 3
    session_timeout_minutes: int = 30
    magic_link_expiry_days: int = 7
    acb_resolution_note: str | None = None


@router.get("/policy-config")
async def get_policy_config(
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    from sqlalchemy import text

    row = (
        await session.execute(
            text("SELECT * FROM bank_policy_config ORDER BY version DESC LIMIT 1")
        )
    ).mappings().first()
    if not row:
        return {
            "id": None,
            "version": 0,
            "policy_configured": False,
            "bank_name": "Small Finance Bank",
            "primary_domain": "yourbank.com",
            "financial_year_start_month": 4,
            "currency_symbol": "₹",
            "low_max": "1.66",
            "medium_max": "2.33",
            "high_max": "3.00",
            "freq_eh_vh_h_months": 12,
            "freq_medium_months": 24,
            "freq_low_months": 36,
            "regulatory_ceiling_months": 36,
            "ceiling_watch_months": 30,
            "ceiling_warn_months": 33,
            "fin_low_max_inr": "1000000.00",
            "fin_med_max_inr": "10000000.00",
            "rbi_fmr_threshold_inr": "100000.00",
            "customer_high_threshold": 100,
            "sample_size_map": {"P1": 100, "P2": 60, "P3": 100, "P4": 100, "P5": 30, "S1": 15, "S2": 10, "S3": 5, "S4": 5},
            "overdue_buckets_days": [30, 60],
            "deduct_high_obs": "15.00",
            "deduct_med_obs": "5.00",
            "deduct_low_obs": "1.00",
            "deduct_repeat_obs": "5.00",
            "deduct_chk_fail_per_pct": "0.50",
            "high_obs_anti_dilution_cap": "69.99",
            "extension_abuse_threshold": 2,
            "staff_tenure_min_years": 3,
            "otp_ttl_minutes": 5,
            "otp_max_attempts": 3,
            "session_timeout_minutes": 30,
            "magic_link_expiry_days": 7,
            "acb_resolution_note": None,
            "updated_by_email": None,
            "updated_at_utc": None,
        }
    return {k: (str(v) if v is not None and not isinstance(v, (bool, int, str, list, dict)) else v) for k, v in dict(row).items()}


@router.put("/policy-config")
async def save_policy_config(
    payload: PolicyConfigUpdateIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    from decimal import Decimal, InvalidOperation

    from sqlalchemy import text

    if principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE may modify Bank Policy configuration.")
    try:
        d_low_max = Decimal(payload.low_max)
        d_med_max = Decimal(payload.medium_max)
        d_high_max = Decimal(payload.high_max)
        d_fin_l = Decimal(payload.fin_low_max_inr)
        d_fin_m = Decimal(payload.fin_med_max_inr)
        d_fmr = Decimal(payload.rbi_fmr_threshold_inr)
        d_h = Decimal(payload.deduct_high_obs)
        d_m = Decimal(payload.deduct_med_obs)
        d_l = Decimal(payload.deduct_low_obs)
        d_rep = Decimal(payload.deduct_repeat_obs)
        d_chk = Decimal(payload.deduct_chk_fail_per_pct)
        d_cap = Decimal(payload.high_obs_anti_dilution_cap)
    except InvalidOperation as exc:
        raise HTTPException(status_code=422, detail="One or more numeric policy fields contain an invalid decimal value.") from exc
    for _dec in (d_low_max, d_med_max, d_high_max, d_fin_l, d_fin_m, d_fmr, d_h, d_m, d_l, d_rep, d_chk, d_cap):
        if not _dec.is_finite():
            raise HTTPException(status_code=422, detail="Numeric policy fields must be finite decimals (no NaN/Infinity).")
    if d_h < 0 or d_m < 0 or d_l < 0 or d_rep < 0 or d_chk < 0 or d_cap < 0:
        raise HTTPException(status_code=422, detail="Deduction and cap policy values cannot be negative.")
    if not (Decimal("1.00") <= d_low_max < d_med_max < d_high_max <= Decimal("3.00")):
        raise HTTPException(status_code=422, detail="Scoring cutoffs must satisfy 1.00 <= low_max < medium_max < high_max <= 3.00.")
    if not payload.bank_name.strip() or not payload.primary_domain.strip() or not payload.currency_symbol.strip():
        raise HTTPException(status_code=422, detail="bank_name, primary_domain, and currency_symbol cannot be empty.")
    if payload.extension_abuse_threshold < 1 or payload.staff_tenure_min_years < 1 or payload.customer_high_threshold < 1:
        raise HTTPException(status_code=422, detail="extension_abuse_threshold, staff_tenure_min_years, and customer_high_threshold must be >= 1.")
    if not (d_fin_l < d_fin_m):
        raise HTTPException(status_code=422, detail="Financial tiers must satisfy fin_low_max_inr < fin_med_max_inr.")
    if not (payload.ceiling_watch_months < payload.ceiling_warn_months <= payload.regulatory_ceiling_months):
        raise HTTPException(status_code=422, detail="Ceiling thresholds must satisfy watch < warn <= regulatory_ceiling_months.")
    if not (
        1 <= payload.freq_eh_vh_h_months <= 36
        and 1 <= payload.freq_medium_months <= 36
        and 1 <= payload.freq_low_months <= 36
        and 1 <= payload.regulatory_ceiling_months <= 36
    ):
        raise HTTPException(status_code=422, detail="All audit cycle frequencies must be between 1 and 36 months.")
    if not (1 <= payload.financial_year_start_month <= 12):
        raise HTTPException(status_code=422, detail="financial_year_start_month must be between 1 and 12.")
    if (
        payload.otp_ttl_minutes <= 0
        or payload.otp_max_attempts <= 0
        or payload.session_timeout_minutes <= 0
        or payload.magic_link_expiry_days <= 0
    ):
        raise HTTPException(
            status_code=422,
            detail="otp_ttl_minutes, otp_max_attempts, session_timeout_minutes, and magic_link_expiry_days must all be > 0.",
        )
    if not (payload.acb_resolution_note and payload.acb_resolution_note.strip()):
        raise HTTPException(
            status_code=422,
            detail="A non-empty acb_resolution_note is required when saving policy configuration.",
        )
    await session.execute(text("SELECT pg_advisory_xact_lock(724091)"))
    prev_row = (
        await session.execute(
            text("SELECT * FROM bank_policy_config ORDER BY version DESC LIMIT 1")
        )
    ).mappings().first()
    cur_ver = int(prev_row["version"]) if prev_row else 0
    next_ver = cur_ver + 1
    prev_sample_map = prev_row["sample_size_map"] if prev_row and prev_row["sample_size_map"] else {"P1": 100, "P2": 60, "P3": 100, "P4": 100, "P5": 30, "S1": 15, "S2": 10, "S3": 5, "S4": 5}
    prev_overdue = prev_row["overdue_buckets_days"] if prev_row and prev_row["overdue_buckets_days"] else [30, 60]

    await session.execute(
        text(
            """
            INSERT INTO bank_policy_config (
                version, policy_configured, bank_name, primary_domain, financial_year_start_month, currency_symbol,
                low_max, medium_max, high_max,
                freq_eh_vh_h_months, freq_medium_months, freq_low_months,
                regulatory_ceiling_months, ceiling_watch_months, ceiling_warn_months,
                fin_low_max_inr, fin_med_max_inr, rbi_fmr_threshold_inr, customer_high_threshold,
                sample_size_map, overdue_buckets_days,
                deduct_high_obs, deduct_med_obs, deduct_low_obs, deduct_repeat_obs, deduct_chk_fail_per_pct, high_obs_anti_dilution_cap,
                extension_abuse_threshold, staff_tenure_min_years,
                otp_ttl_minutes, otp_max_attempts, session_timeout_minutes, magic_link_expiry_days,
                acb_resolution_note, updated_by_email
            ) VALUES (
                :ver, true, :bank_name, :primary_domain, :fy_m, :curr,
                :low_max, :med_max, :high_max,
                :f_h, :f_m, :f_l,
                :f_ceil, :f_watch, :f_warn,
                :fin_l, :fin_m, :fmr, :cust_h,
                CAST(:sample_map AS jsonb), CAST(:overdue AS jsonb),
                :d_h, :d_m, :d_l, :d_rep, :d_chk, :cap,
                :ext_t, :ten_y,
                :otp_t, :otp_m, :sess_m, :ml_d,
                :note, :actor
            )
            """
        ),
        {
            "ver": next_ver,
            "sample_map": json.dumps(prev_sample_map),
            "overdue": json.dumps(prev_overdue),
            "bank_name": payload.bank_name.strip(),
            "primary_domain": payload.primary_domain.strip().lower().lstrip("@"),
            "fy_m": payload.financial_year_start_month,
            "curr": payload.currency_symbol.strip(),
            "low_max": d_low_max,
            "med_max": d_med_max,
            "high_max": d_high_max,
            "f_h": payload.freq_eh_vh_h_months,
            "f_m": payload.freq_medium_months,
            "f_l": payload.freq_low_months,
            "f_ceil": payload.regulatory_ceiling_months,
            "f_watch": payload.ceiling_watch_months,
            "f_warn": payload.ceiling_warn_months,
            "fin_l": d_fin_l,
            "fin_m": d_fin_m,
            "fmr": d_fmr,
            "cust_h": payload.customer_high_threshold,
            "d_h": d_h,
            "d_m": d_m,
            "d_l": d_l,
            "d_rep": d_rep,
            "d_chk": d_chk,
            "cap": d_cap,
            "ext_t": payload.extension_abuse_threshold,
            "ten_y": payload.staff_tenure_min_years,
            "otp_t": payload.otp_ttl_minutes,
            "otp_m": payload.otp_max_attempts,
            "sess_m": payload.session_timeout_minutes,
            "ml_d": payload.magic_link_expiry_days,
            "note": payload.acb_resolution_note,
            "actor": principal.email,
        },
    )
    old_diff = (
        {
            k: str(v) if v is not None else None
            for k, v in dict(prev_row).items()
            if k not in {"id", "updated_at_utc"}
        }
        if prev_row
        else None
    )
    new_diff = {
        "version": next_ver,
        "bank_name": payload.bank_name.strip(),
        "primary_domain": payload.primary_domain.strip().lower().lstrip("@"),
        "low_max": str(d_low_max),
        "medium_max": str(d_med_max),
        "high_max": str(d_high_max),
        "freq_eh_vh_h_months": payload.freq_eh_vh_h_months,
        "freq_medium_months": payload.freq_medium_months,
        "freq_low_months": payload.freq_low_months,
        "regulatory_ceiling_months": payload.regulatory_ceiling_months,
        "ceiling_watch_months": payload.ceiling_watch_months,
        "ceiling_warn_months": payload.ceiling_warn_months,
        "otp_ttl_minutes": payload.otp_ttl_minutes,
        "otp_max_attempts": payload.otp_max_attempts,
        "session_timeout_minutes": payload.session_timeout_minutes,
        "magic_link_expiry_days": payload.magic_link_expiry_days,
        "acb_resolution_note": payload.acb_resolution_note,
    }
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ADMIN",
        action_type="UPDATE",
        record_id=f"POLICY-v{next_ver}",
        old_value_json=old_diff,
        new_value_json=new_diff,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    from app.core.policy import invalidate_policy_cache
    invalidate_policy_cache()
    return {"ok": True, "version": next_ver, "policy_configured": True}
