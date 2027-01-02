"""SQLite store for logins, API keys and ingestion jobs. Rows leave this module as Pydantic records."""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from sqlalchemy import Index, String, create_engine, delete, event, select, text, update
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from voicerag.core.errors import AccountExistsError, ActiveJobError
from voicerag.core.models import (
    ApiKeyRecord,
    CreatedApiKey,
    IngestionJobRecord,
    JobStage,
    SessionToken,
    UserRecord,
)
from voicerag.core.paths import repo_root

SESSION_PREFIX = "vs_"


class _Base(DeclarativeBase):
    pass


class _UserRow(_Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(64), unique=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    created_at: Mapped[datetime]


class _SessionRow(_Base):
    __tablename__ = "sessions"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(32), index=True)
    created_at: Mapped[datetime]
    expires_at: Mapped[datetime]


class _ApiKeyRow(_Base):
    __tablename__ = "api_keys"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True)
    key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    prefix: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime]
    revoked_at: Mapped[datetime | None]


class _JobRow(_Base):
    __tablename__ = "ingestion_jobs"
    __table_args__ = (
        Index(
            "one_active_job_per_tenant",
            "tenant_id",
            unique=True,
            sqlite_where=text("status IN ('queued', 'running')"),
        ),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16), index=True)
    stage: Mapped[str | None] = mapped_column(String(16))
    max_pages: Mapped[int | None]
    pages: Mapped[int | None]
    chunks: Mapped[int | None]
    points: Mapped[int | None]
    error: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime]
    started_at: Mapped[datetime | None]
    finished_at: Mapped[datetime | None]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _hash(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def database_path() -> Path:
    """Return the gitignored default database file."""
    return repo_root() / "data" / "app.db"


def open_database(path: Path | None = None) -> Engine:
    """Open SQLite in WAL mode and create missing tables."""
    target = path or database_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{target.as_posix()}")

    @event.listens_for(engine, "connect")
    def configure(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()

    _Base.metadata.create_all(engine)
    return engine


def ping(engine: Engine) -> bool:
    """Return True when the database answers."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def create_api_key(engine: Engine, tenant_id: str) -> CreatedApiKey:
    """Store a new key's hash and return the plaintext once."""
    key = f"vr_{secrets.token_urlsafe(32)}"
    row = _ApiKeyRow(
        id=uuid4().hex,
        tenant_id=tenant_id,
        key_hash=_hash(key),
        prefix=key[:11],
        created_at=_now(),
        revoked_at=None,
    )
    with Session(engine) as session, session.begin():
        session.add(row)
        session.flush()
        record = ApiKeyRecord.model_validate(row)
    return CreatedApiKey(**record.model_dump(), key=key)


def verify_api_key(engine: Engine, key: str) -> ApiKeyRecord | None:
    """Return the record for a live key, or None."""
    statement = select(_ApiKeyRow).where(_ApiKeyRow.key_hash == _hash(key), _ApiKeyRow.revoked_at.is_(None))
    with Session(engine) as session:
        row = session.scalars(statement).first()
        return ApiKeyRecord.model_validate(row) if row else None


def revoke_api_key(engine: Engine, key_id: str) -> ApiKeyRecord | None:
    """Revoke a key by id. Returns None when the id is unknown."""
    with Session(engine) as session, session.begin():
        row = session.get(_ApiKeyRow, key_id)
        if row is None:
            return None
        row.revoked_at = row.revoked_at or _now()
        session.flush()
        return ApiKeyRecord.model_validate(row)


def tenant_id_in_use(engine: Engine, tenant_id: str) -> bool:
    """Return True when any stored login, key or job names this tenant id."""
    with Session(engine) as session:
        return any(
            session.scalars(select(row).where(row.tenant_id == tenant_id).limit(1)).first()
            for row in (_UserRow, _ApiKeyRow, _JobRow)
        )


def create_user(engine: Engine, tenant_id: str, email: str, password_hash: str) -> UserRecord:
    """Store a login. Raises AccountExistsError when the email or tenant has one."""
    row = _UserRow(
        id=uuid4().hex,
        tenant_id=tenant_id,
        email=email.strip().lower(),
        password_hash=password_hash,
        created_at=_now(),
    )
    try:
        with Session(engine) as session, session.begin():
            session.add(row)
            session.flush()
            return UserRecord.model_validate(row)
    except IntegrityError as error:
        raise AccountExistsError("That email or business already has a login") from error


def find_login(engine: Engine, email: str) -> tuple[UserRecord, str] | None:
    """Return the user and password hash for an email, or None."""
    statement = select(_UserRow).where(_UserRow.email == email.strip().lower())
    with Session(engine) as session:
        row = session.scalars(statement).first()
        return (UserRecord.model_validate(row), row.password_hash) if row else None


def find_user_by_tenant(engine: Engine, tenant_id: str) -> UserRecord | None:
    """Return the tenant's login, or None."""
    with Session(engine) as session:
        row = session.scalars(select(_UserRow).where(_UserRow.tenant_id == tenant_id)).first()
        return UserRecord.model_validate(row) if row else None


def create_session(engine: Engine, user_id: str, days: int) -> SessionToken:
    """Store a new session's hash and return the token once. Expired sessions are removed."""
    token = f"{SESSION_PREFIX}{secrets.token_urlsafe(32)}"
    now = _now()
    expires_at = now + timedelta(days=days)
    with Session(engine) as session, session.begin():
        session.execute(delete(_SessionRow).where(_SessionRow.expires_at <= now))
        session.add(_SessionRow(token_hash=_hash(token), user_id=user_id, created_at=now, expires_at=expires_at))
    return SessionToken(token=token, expires_at=expires_at)


def verify_session(engine: Engine, token: str) -> UserRecord | None:
    """Return the user of a live session, or None."""
    statement = (
        select(_UserRow)
        .join(_SessionRow, _SessionRow.user_id == _UserRow.id)
        .where(_SessionRow.token_hash == _hash(token), _SessionRow.expires_at > _now())
    )
    with Session(engine) as session:
        row = session.scalars(statement).first()
        return UserRecord.model_validate(row) if row else None


def delete_session(engine: Engine, token: str) -> None:
    """End one session. Unknown tokens are ignored."""
    with Session(engine) as session, session.begin():
        session.execute(delete(_SessionRow).where(_SessionRow.token_hash == _hash(token)))


def create_job(engine: Engine, tenant_id: str, max_pages: int | None) -> IngestionJobRecord:
    """Queue a job. Raises ActiveJobError when the tenant already has one."""
    row = _JobRow(id=uuid4().hex, tenant_id=tenant_id, status="queued", max_pages=max_pages, created_at=_now())
    try:
        with Session(engine) as session, session.begin():
            session.add(row)
            session.flush()
            return IngestionJobRecord.model_validate(row)
    except IntegrityError as error:
        raise ActiveJobError(f"Tenant {tenant_id} already has an active job") from error


def get_job(engine: Engine, tenant_id: str, job_id: str) -> IngestionJobRecord | None:
    """Return a job only when it belongs to the tenant."""
    statement = select(_JobRow).where(_JobRow.id == job_id, _JobRow.tenant_id == tenant_id)
    with Session(engine) as session:
        row = session.scalars(statement).first()
        return IngestionJobRecord.model_validate(row) if row else None


def list_jobs(engine: Engine, tenant_id: str, limit: int = 5) -> list[IngestionJobRecord]:
    """Return the tenant's latest jobs, newest first."""
    statement = (
        select(_JobRow)
        .where(_JobRow.tenant_id == tenant_id)
        .order_by(_JobRow.created_at.desc(), _JobRow.id)
        .limit(limit)
    )
    with Session(engine) as session:
        return [IngestionJobRecord.model_validate(row) for row in session.scalars(statement)]


def set_job_stage(engine: Engine, job_id: str, stage: JobStage) -> None:
    """Record what a running job is doing."""
    with Session(engine) as session, session.begin():
        session.execute(
            update(_JobRow).where(_JobRow.id == job_id, _JobRow.status == "running").values(stage=stage)
        )


def claim_next_job(engine: Engine) -> IngestionJobRecord | None:
    """Move the oldest queued job to running in one statement."""
    oldest = (
        select(_JobRow.id)
        .where(_JobRow.status == "queued")
        .order_by(_JobRow.created_at, _JobRow.id)
        .limit(1)
        .scalar_subquery()
    )
    statement = (
        update(_JobRow)
        .where(_JobRow.id == oldest, _JobRow.status == "queued")
        .values(status="running", started_at=_now())
        .returning(_JobRow)
    )
    with Session(engine) as session, session.begin():
        row = session.scalars(statement).first()
        return IngestionJobRecord.model_validate(row) if row else None


def _close_job(engine: Engine, job_id: str, **values) -> IngestionJobRecord:
    with Session(engine) as session, session.begin():
        row = session.get_one(_JobRow, job_id)
        for name, value in values.items():
            setattr(row, name, value)
        row.stage = None
        row.finished_at = _now()
        session.flush()
        return IngestionJobRecord.model_validate(row)


def finish_job(engine: Engine, job_id: str, *, pages: int, chunks: int, points: int) -> IngestionJobRecord:
    """Mark a job succeeded with its counts."""
    return _close_job(engine, job_id, status="succeeded", pages=pages, chunks=chunks, points=points)


def fail_job(engine: Engine, job_id: str, error: str) -> IngestionJobRecord:
    """Mark a job failed with a short message that is safe to show the tenant."""
    return _close_job(engine, job_id, status="failed", error=error[:500])


def fail_running_jobs(engine: Engine, error: str) -> int:
    """Close jobs left running by a stopped worker."""
    statement = (
        update(_JobRow)
        .where(_JobRow.status == "running")
        .values(status="failed", stage=None, error=error, finished_at=_now())
    )
    with Session(engine) as session, session.begin():
        return session.execute(statement).rowcount
