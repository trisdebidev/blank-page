# Standard imports
from contextlib import contextmanager
from typing import Any, List

import psycopg2

# Custom imports
from psql.config import Logging


class Database:
    def __init__(self, psql_connection):
        self.logger = Logging.Logger(__name__).get()
        self.psql_connection = psql_connection
        self._transaction_depth = 0

    ################################################ TRANSACTION ################################################

    @contextmanager
    def transaction(self):
        """Wrap multiple statements in one transaction.

        Per-statement auto-commits are suppressed inside the block. Nested
        transaction() calls raise RuntimeError.
        """
        if self._transaction_depth > 0:
            raise RuntimeError(
                "Nested transactions are not supported. "
                "Ensure transaction() blocks are not called from within another transaction() block."
            )
        self._transaction_depth += 1
        try:
            yield
            self.psql_connection.commit()
        except Exception:
            self.psql_connection.rollback()
            raise
        finally:
            self._transaction_depth -= 1

    ################################################ GENERAL ################################################

    def execute(self, query: str, queryData: List[Any] = None, suppress_logging: bool = False):
        cursor = None
        results = []
        self.rowcount = 0
        try:
            cursor = self.psql_connection.cursor()
            if queryData:
                cursor.execute(query, queryData)
            else:
                cursor.execute(query)
            self.rowcount = cursor.rowcount
            if cursor.description:
                columns = [desc[0] for desc in cursor.description]
                results = [dict(zip(columns, row)) for row in cursor.fetchall()]
            if not self._transaction_depth:
                self.psql_connection.commit()
        except psycopg2.Error as e:
            if not suppress_logging:
                self.logger.error(f"Failed to execute query: {query}")
                self.logger.error(f"Error: {e}")
            self.psql_connection.rollback()
            raise
        finally:
            if cursor is not None:
                cursor.close()
        return results

    ################################################ BASIC FUNCTIONS ################################################

    def select(self, query: str, suppress_logging: bool = False):
        return self.execute(query, suppress_logging=suppress_logging)

    def selectOne(self, query: str, queryData: List[Any] = None, suppress_logging: bool = False):
        results = self.execute(query, queryData, suppress_logging)
        if results:
            return results[0]
        return None

    def insert(self, sql: str, sqlData: List[Any] = None, suppress_logging: bool = False):
        return self.execute(sql, sqlData, suppress_logging)

    def delete(self, sql: str, sqlData: List[Any] = None, suppress_logging: bool = False):
        self.execute(sql, sqlData, suppress_logging)
        if self.rowcount > 0:
            return True
        return None
