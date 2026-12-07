# Custom imports
from psql.operations import database
from psql.models.auth import signinAttempts

# The email key lowers in SQL so it matches the profile lookup's LOWER(email).
_EMAIL_BUCKET = "encode(sha256(convert_to('email:' || LOWER(%s), 'UTF8')), 'hex')"
_CLIENT_BUCKET = "encode(sha256(convert_to('client:' || %s, 'UTF8')), 'hex')"


###################################################################### SIGN-IN ATTEMPTS ######################################################################

class SigninRequests:
    def __init__(self, psql_connection):
        self.psql_database = database.Database(psql_connection.conn)

    ################################################ RESERVE ################################################

    def reserveEmailAttempt(self, email: str, window_seconds: int):
        return self._reserve(_EMAIL_BUCKET, email, window_seconds)

    def reserveClientAttempt(self, client_address: str, window_seconds: int):
        return self._reserve(_CLIENT_BUCKET, client_address, window_seconds)

    def _reserve(self, bucket_sql: str, value: str, window_seconds: int):
        query = f"""
            INSERT INTO signin_attempts AS attempt (bucket, attempts, window_start)
            VALUES ({bucket_sql}, 1, now())
            ON CONFLICT (bucket) DO UPDATE SET
                attempts = CASE
                    WHEN attempt.window_start <= now() - make_interval(secs => %s) THEN 1
                    ELSE attempt.attempts + 1
                END,
                window_start = CASE
                    WHEN attempt.window_start <= now() - make_interval(secs => %s) THEN now()
                    ELSE attempt.window_start
                END
            RETURNING *
        """
        result = self.psql_database.execute(query, [value, window_seconds, window_seconds])
        if result:
            return signinAttempts.SigninAttempt(result[0])
        return None

    ################################################ RELEASE ################################################

    def releaseAttempt(self, attempt: signinAttempts.SigninAttempt):
        released = self.psql_database.execute(
            """
            UPDATE signin_attempts
            SET attempts = attempts - 1
            WHERE bucket = %s AND window_start = %s AND attempts > 0
            RETURNING bucket
            """,
            [attempt.bucket, attempt.window_start],
        )
        if released:
            return True
        return None

    ################################################ EXPIRE ################################################

    def deleteExpiredAttempts(self, window_seconds: int, batch: int = 100):
        # SKIP LOCKED leaves rows a concurrent reserve holds, so cleanup never waits on a sign-in.
        return self.psql_database.delete(
            """
            DELETE FROM signin_attempts
            WHERE bucket IN (
                SELECT bucket FROM signin_attempts
                WHERE window_start <= now() - make_interval(secs => %s)
                ORDER BY window_start
                LIMIT %s
                FOR UPDATE SKIP LOCKED
            )
            """,
            [window_seconds, batch],
        )
