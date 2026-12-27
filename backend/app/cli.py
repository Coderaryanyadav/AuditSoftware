"""Production CLI bootstrap script (Day-1 zero demo data).

Usage:
  python -m app.cli bootstrap-hia --email hia@yourbank.com --domain yourbank.com --name "Head of Internal Audit"
"""
import argparse
import asyncio
from datetime import date

from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.core.ids import generate_display_id
from app.core.time_utils import utc_now
from app.models.foundation import DomainWhitelist, User


async def bootstrap_hia(email: str, domain: str, full_name: str) -> None:
    clean_email = email.strip().lower()
    clean_domain = domain.strip().lower().lstrip("@")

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
            full_name=full_name.strip(),
            role="HIA_CAE",
            department="Internal Audit",
            is_audit_function=True,
            audit_tenure_start_date=utc_now().date(),
            is_active=True,
        )
        session.add(user)
        await session.commit()
        print(f"[OK] Bootstrapped first HIA_CAE user: {display_id} ({clean_email})")


def main() -> None:
    parser = argparse.ArgumentParser(description="SFB RBIA Administrative CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    b = sub.add_parser("bootstrap-hia", help="Register the bank's first HIA_CAE user and official domain")
    b.add_argument("--email", required=True, help="Official HIA_CAE email address")
    b.add_argument("--domain", required=True, help="Official bank email domain (e.g. yourbank.com)")
    b.add_argument("--name", default="Head of Internal Audit", help="Full name of HIA_CAE")

    s = sub.add_parser("seed-jana-demo", help="Opt-in seed of Jana Small Finance Bank demo data")
    s.add_argument("--confirm-demo", action="store_true", required=True, help="Explicitly confirm loading demo data")

    r = sub.add_parser("reset-demo", help="Clear demo records while keeping primary HIA user")
    r.add_argument("--confirm-reset", action="store_true", required=True, help="Explicitly confirm clearing demo data")
    r.add_argument("--keep-email", default="hia@yourbank.com", help="Primary HIA email to retain")

    args = parser.parse_args()
    if args.command == "bootstrap-hia":
        asyncio.run(bootstrap_hia(args.email, args.domain, args.name))
    elif args.command == "seed-jana-demo":
        if get_settings().app_env.strip().lower() == "production":
            raise SystemExit("[BLOCKED] seed-jana-demo is strictly prohibited when APP_ENV=production.")
        from app.demo_seed import seed_jana_demo
        asyncio.run(seed_jana_demo())
    elif args.command == "reset-demo":
        if get_settings().app_env.strip().lower() == "production":
            raise SystemExit("[BLOCKED] reset-demo is strictly prohibited when APP_ENV=production.")
        from app.demo_seed import reset_demo_data
        asyncio.run(reset_demo_data(args.keep_email))


if __name__ == "__main__":
    main()
