from sqlalchemy.orm import DeclarativeBase, MappedColumn, mapped_column
from sqlalchemy import String


class Base(DeclarativeBase):
    """All ORM models inherit from this base."""
    pass


class TimestampMixin:
    """
    Adds created_at / updated_at audit columns to any model.
    Using String(50) for ISO 8601 timestamps to ensure compatibility with
    both SQLite (development) and PostgreSQL (production) without dialect issues.
    In production with PostgreSQL, migrate to DateTime(timezone=True) via Alembic.
    """
    created_at: MappedColumn[str] = mapped_column(
        String(50), nullable=False, default=""
    )
    updated_at: MappedColumn[str] = mapped_column(
        String(50), nullable=False, default=""
    )
