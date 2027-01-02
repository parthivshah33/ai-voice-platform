"""CLI: python -m voicerag.api.accounts create --tenant <id> --email <email>."""
from __future__ import annotations

import argparse
from getpass import getpass

from pydantic import TypeAdapter, ValidationError

from voicerag.core.config import load_tenant_config
from voicerag.core.errors import AccountExistsError
from voicerag.core.models import Email, Password
from voicerag.core.passwords import hash_password
from voicerag.infra.database import create_user, find_user_by_tenant, open_database


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Create a dashboard login for an existing tenant.")
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create", help="Create a login. The password is asked for, never passed.")
    create.add_argument("--tenant", required=True)
    create.add_argument("--email", required=True)
    return parser


def _ask_password() -> str:
    password = getpass("Password (at least 10 characters): ")
    if password != getpass("Repeat the password: "):
        raise SystemExit("The passwords do not match.")
    try:
        return TypeAdapter(Password).validate_python(password)
    except ValidationError as error:
        raise SystemExit("The password needs 10 to 200 characters.") from error


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    try:
        email = TypeAdapter(Email).validate_python(args.email)
    except ValidationError as error:
        raise SystemExit("That email address is not valid.") from error
    tenant_id = load_tenant_config(args.tenant).tenant_id
    engine = open_database()
    try:
        if find_user_by_tenant(engine, tenant_id):
            raise SystemExit(f"Tenant {tenant_id} already has a login.")
        try:
            user = create_user(engine, tenant_id, email, hash_password(_ask_password()))
        except AccountExistsError as error:
            raise SystemExit("That email already has an account.") from error
        print(f"Created a login for tenant {user.tenant_id}: {user.email}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
