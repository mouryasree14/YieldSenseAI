from contextlib import contextmanager
import os
import sqlite3

from app.core.config import DATABASE_URL
from app.database.init_db import initialize_database  # noqa: F401
from app.database.session import using_sqlite  # noqa: F401


def _sqlite_path() -> str:
    return DATABASE_URL.replace("sqlite:///", "", 1)


@contextmanager
def get_connection():
    if using_sqlite():
        conn = sqlite3.connect(_sqlite_path())
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()
    else:
        import psycopg2

        conn = psycopg2.connect(DATABASE_URL)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()


def fetch_one(query: str, params: tuple = ()):
    with get_connection() as conn:
        if using_sqlite():
            row = conn.execute(query, params).fetchone()
            return dict(row) if row else None
        with conn.cursor() as cursor:
            cursor.execute(query.replace("?", "%s"), params)
            if cursor.description is None:
                return None
            columns = [desc[0] for desc in cursor.description]
            row = cursor.fetchone()
            return dict(zip(columns, row)) if row else None


def fetch_all(query: str, params: tuple = ()):
    with get_connection() as conn:
        if using_sqlite():
            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]
        with conn.cursor() as cursor:
            cursor.execute(query.replace("?", "%s"), params)
            if cursor.description is None:
                return []
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
            return [dict(zip(columns, row)) for row in rows]


def execute(query: str, params: tuple = ()):
    with get_connection() as conn:
        if using_sqlite():
            cursor = conn.execute(query, params)
            return cursor.lastrowid
        with conn.cursor() as cursor:
            postgres_query = query.replace("?", "%s")
            if postgres_query.lstrip().upper().startswith("INSERT") and "RETURNING" not in postgres_query.upper():
                postgres_query = f"{postgres_query} RETURNING id"
            cursor.execute(postgres_query, params)
            if cursor.description:
                return cursor.fetchone()[0]
            return None
