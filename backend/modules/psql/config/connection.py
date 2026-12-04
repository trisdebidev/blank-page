# Standard imports
import threading

from decouple import config
import psycopg2
from psycopg2 import sql, pool as psycopg2_pool

# Custom imports
from psql.config import Logging

_DB_HOST = config('DB_HOST', default='postgres')
_DB_PORT = config('DB_PORT', default='5432')
_DB_NAME = config('DB_NAME')
_DB_USER = config('DB_USER')
_DB_PASSWORD = config('DB_PASSWORD')
_POOL_MIN = 1
_POOL_MAX = 5

_pool = None
_pool_lock = threading.Lock()


def _get_pool():
    global _pool
    if _pool is not None:
        return _pool
    with _pool_lock:
        if _pool is None:
            _pool = psycopg2_pool.ThreadedConnectionPool(
                _POOL_MIN,
                _POOL_MAX,
                host=_DB_HOST,
                port=_DB_PORT,
                user=_DB_USER,
                password=_DB_PASSWORD,
                database=_DB_NAME,
            )
    return _pool


def _set_schema(conn, schema_name):
    cursor = conn.cursor()
    cursor.execute(sql.SQL("SET search_path TO {}, public").format(sql.Identifier(schema_name)))
    cursor.close()
    conn.commit()


def _discard(conn):
    if conn is None:
        return
    try:
        _get_pool().putconn(conn, close=True)
    except Exception:
        return


class PsqlConnection:

    def __init__(self):
        self.logger = Logging.Logger(__name__).get()
        self.conn = None

    def connect(self, schema_name: str = "public"):
        if self.conn is not None:
            self.close()
        if not schema_name:
            raise ValueError("Schema name is required")
        self.conn = self._acquire(schema_name)

    def _acquire(self, schema_name):
        pool = _get_pool()
        error = None
        for _attempt in range(2):
            conn = None
            try:
                conn = pool.getconn()
                _set_schema(conn, schema_name)
                return conn
            except psycopg2.OperationalError as caught:
                error = caught
                _discard(conn)
            except psycopg2.Error as caught:
                self.logger.error(f"Error acquiring connection for schema '{schema_name}': {caught}")
                self._return_conn(conn)
                raise
        self.logger.error(f"Failed to acquire healthy connection for schema '{schema_name}' after retry: {error}")
        raise error

    def commit(self):
        self.conn.commit()

    def close(self):
        conn = self.conn
        self.conn = None
        if conn is None:
            return
        try:
            conn.commit()
        except Exception:
            self._rollback(conn)
        self._return_conn(conn)

    def _rollback(self, conn):
        try:
            conn.rollback()
        except Exception:
            return

    def _return_conn(self, conn):
        if conn is None:
            return
        try:
            _get_pool().putconn(conn)
        except Exception as error:
            self.logger.error(f"Failed to return connection to pool: {error}")
