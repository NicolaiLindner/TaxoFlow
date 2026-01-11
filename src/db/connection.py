"""Database connection management"""
import pyodbc
from typing import Optional
from contextlib import contextmanager
from ..config.settings import settings


def get_connection_string() -> str:
    """Build SQL Server connection string"""
    if settings.db_trusted_connection:
        conn_str = (
            f"Driver={{{settings.db_driver}}};"
            f"Server={settings.db_server};"
            f"Database={settings.db_database};"
            f"Trusted_Connection=yes;"
        )
    else:
        conn_str = (
            f"Driver={{{settings.db_driver}}};"
            f"Server={settings.db_server};"
            f"Database={settings.db_database};"
            f"UID={settings.db_user};"
            f"PWD={settings.db_password};"
        )
    return conn_str


@contextmanager
def get_db_connection():
    """Context manager for database connections"""
    conn = None
    try:
        conn_str = get_connection_string()
        conn = pyodbc.connect(conn_str, autocommit=False)
        yield conn
        conn.commit()
    except Exception as e:
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            conn.close()


def execute_query(query: str, params: Optional[tuple] = None, fetch: bool = True):
    """Execute a query and return results"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        if fetch:
            columns = [column[0] for column in cursor.description] if cursor.description else []
            rows = cursor.fetchall()
            return [dict(zip(columns, row)) for row in rows]
        return None
