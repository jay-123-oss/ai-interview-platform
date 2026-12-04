"""PostgreSQL connection pool and transaction helpers using psycopg3."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from shared_python.config import get_settings

_pools: dict[str, ConnectionPool] = {}


def get_pool(database_url: str | None = None) -> ConnectionPool:
    """Return a lazily initialized ConnectionPool for the given DSN."""
    dsn = database_url or get_settings().database_url
    pool = _pools.get(dsn)
    if pool is None:
        pool = ConnectionPool(
            conninfo=dsn,
            min_size=1,
            max_size=10,
            kwargs={"row_factory": dict_row},
            open=True,
        )
        _pools[dsn] = pool
    return pool


@contextmanager
def get_conn(database_url: str | None = None) -> Iterator:
    """Yield a pooled psycopg connection with automatic commit/rollback."""
    pool = get_pool(database_url)
    with pool.connection() as conn:
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def check_db_health(database_url: str | None = None) -> bool:
    """Verify PostgreSQL connectivity."""
    try:
        with get_conn(database_url) as conn:
            row = conn.execute("SELECT 1 AS ok").fetchone()
            return bool(row and row["ok"] == 1)
    except Exception:
        return False


def close_pools() -> None:
    """Close all open connection pools (for graceful shutdown)."""
    for pool in list(_pools.values()):
        pool.close()
    _pools.clear()
