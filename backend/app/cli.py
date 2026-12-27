"""Production CLI bootstrap script (Day-1 zero demo data).

Usage:
  python -m app.cli bootstrap-hia --email hia@yourbank.com --domain yourbank.com --name "Head of Internal Audit"
"""
import argparse
import asyncio

from sqlalchemy import select

from app.core.audit_logger import write_audit_log
from app.core.database import AsyncSessionLocal
from app.core.ids import generate_display_id
from app.core.time_utils import ist_today
from app.models.foundation import DomainWhitelist, User


async def bootstrap_hia(email: str, domain: str, full_name: str) -> None:
    clean_email = email.strip().lower()
    clean_domain = domain.strip().lower().lstrip("@")
    clean_name = full_name.strip()
    if "@" not in clean_email or "." not in clean_domain or not clean_name:
        raise ValueError("Valid email, domain, and non-empty full_name are required.")

    async with AsyncSessionLocal() as session:
        dom = (
            await session.execute(select(DomainWhitelist).where(DomainWhitelist.domain == clean_domain))
        ).scalar_one_or_none()
        if not dom:
            session.add(
                DomainWhitelist(
                    domain=clean_domain,
                    is_external_vendor_override=False,
                    updated_by_email=clean_email,
                )
            )
            await write_audit_log(
                session,
                actor_email=clean_email,
                actor_role="CLI_BOOTSTRAP",
                module_name="USR",
                action_type="CREATE",
                record_id=clean_domain,
                new_value_json={"domain": clean_domain, "source": "bootstrap-hia"},
            )
            print(f"[OK] Whitelisted bank domain: @{clean_domain}")
        else:
            print(f"[SKIP] Domain already whitelisted: @{clean_domain}")

        existing = (await session.execute(select(User).where(User.email == clean_email))).scalar_one_or_none()
        if existing:
            print(f"[SKIP] User already exists: {existing.display_id} ({existing.email})")
            await session.commit()
            return

        display_id = await generate_display_id(session, "USR")
        user = User(
            display_id=display_id,
            email=clean_email,
            full_name=clean_name,
            role="HIA_CAE",
            department="Internal Audit",
            is_audit_function=True,
            audit_tenure_start_date=ist_today(),
            is_active=True,
        )
        session.add(user)
        await write_audit_log(
            session,
            actor_email=clean_email,
            actor_role="CLI_BOOTSTRAP",
            module_name="USR",
            action_type="CREATE",
            record_id=display_id,
            new_value_json={"email": clean_email, "role": "HIA_CAE", "source": "bootstrap-hia"},
        )
        await session.commit()
        print(f"[OK] Bootstrapped first HIA_CAE user: {display_id} ({clean_email})")


def main() -> None:
    parser = argparse.ArgumentParser(description="SFB RBIA Administrative CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    b = sub.add_parser("bootstrap-hia", help="Register the bank's first HIA_CAE user and official domain")
    b.add_argument("--email", required=True, help="Official HIA_CAE email address")
    b.add_argument("--domain", required=True, help="Official bank email domain (e.g. yourbank.com)")
    b.add_argument("--name", default="Head of Internal Audit", help="Full name of HIA_CAE")

    args = parser.parse_args()
    if args.command == "bootstrap-hia":
        asyncio.run(bootstrap_hia(args.email, args.domain, args.name))


if __name__ == "__main__":
    main()
