"""Unit and integration tests for database connection pooling and helpers."""

import unittest
from unittest.mock import patch, MagicMock
from src.busboard.database import (
    get_pool,
    get_connection,
    get_db_connection,
    get_db_cursor,
    PooledConnectionWrapper,
    SQLiteConnectionWrapper,
    SQLiteCursorWrapper,
    close_pool,
    _clean_db_url,
)


class TestDatabasePooling(unittest.TestCase):
    def test_clean_db_url(self):
        self.assertIsNone(_clean_db_url(""))
        self.assertIsNone(_clean_db_url(None))
        url = "postgres://user:pass@ep-test.neon.tech/neondb?sslmode=require&channel_binding=require"
        cleaned = _clean_db_url(url)
        self.assertTrue(cleaned.startswith("postgresql://"))
        self.assertNotIn("channel_binding=", cleaned)
        self.assertIn("sslmode=require", cleaned)

    def test_get_pool_and_connection(self):
        pool = get_pool()
        if pool is not None:
            conn = get_connection()
            self.assertIsInstance(conn, PooledConnectionWrapper)
            cur = conn.cursor()
            cur.execute("SELECT 1")
            row = cur.fetchone()
            self.assertEqual(row[0], 1)
            cur.close()
            conn.close()

    def test_get_db_connection_context_manager(self):
        with get_db_connection() as conn:
            self.assertTrue(hasattr(conn, "cursor"))
            cur = conn.cursor()
            cur.execute("SELECT 1")
            self.assertEqual(cur.fetchone()[0], 1)
            cur.close()

    def test_get_db_cursor_context_manager(self):
        with get_db_cursor() as cur:
            cur.execute("SELECT 1")
            self.assertEqual(cur.fetchone()[0], 1)

    def test_pooled_connection_wrapper_return_to_pool(self):
        mock_pool = MagicMock()
        mock_raw_conn = MagicMock()
        mock_raw_conn.closed = False
        
        wrapper = PooledConnectionWrapper(mock_raw_conn, mock_pool)
        self.assertFalse(wrapper._closed)
        wrapper.close()
        self.assertTrue(wrapper._closed)
        mock_pool.putconn.assert_called_once_with(mock_raw_conn)
        
        # Second close should be no-op
        wrapper.close()
        self.assertEqual(mock_pool.putconn.call_count, 1)

    def test_sqlite_wrapper_context_managers(self):
        import sqlite3
        raw = sqlite3.connect(":memory:")
        wrapper = SQLiteConnectionWrapper(raw)
        with wrapper as conn:
            cur = conn.cursor()
            with cur as c:
                c.execute("CREATE TABLE test (id INTEGER PRIMARY KEY, val TEXT)")
                c.execute("INSERT INTO test (val) VALUES (%s)", ("alpha",))
            conn.commit()
            
            with conn.cursor() as c:
                c.execute("SELECT val FROM test WHERE id = %s", (1,))
                row = c.fetchone()
                self.assertEqual(row[0], "alpha")
