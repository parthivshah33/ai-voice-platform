"""CLI: python -m voicerag.api.keys create --tenant <id> | revoke --key-id <id>."""
from __future__ import annotations

import argparse

from voicerag.core.config import load_tenant_config
from voicerag.infra.database import create_api_key, open_database, revoke_api_key


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Create or revoke tenant API keys.")
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create", help="Create a key for an existing tenant")
    create.add_argument("--tenant", required=True)
    revoke = commands.add_parser("revoke", help="Revoke a key by its id")
    revoke.add_argument("--key-id", required=True)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    engine = open_database()
    try:
        if args.command == "create":
            created = create_api_key(engine, load_tenant_config(args.tenant).tenant_id)
            print("Save this key now. It is not stored and cannot be shown again.")
            print(f"tenant: {created.tenant_id}\nid: {created.id}\nkey: {created.key}")
            return
        revoked = revoke_api_key(engine, args.key_id)
        if revoked is None:
            raise SystemExit(f"No key with id {args.key_id}")
        print(f"Revoked key {revoked.id} for tenant {revoked.tenant_id}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
