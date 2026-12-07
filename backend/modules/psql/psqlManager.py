# Standard imports
from contextlib import contextmanager

# Custom imports
from psql.config import Logging, connection
from psql.models.auth import profiles
from psql.requests import psqlAuthReq, psqlSigninReq


class Manager:
    def __init__(self, schema_name: str = "public"):
        self.logger = Logging.Logger(__name__).get()
        self.schema_name = schema_name

        self.db_connection = connection.PsqlConnection()
        self.db_connection.connect(schema_name)

        self.auth_manager = psqlAuthReq.AuthRequests(self.db_connection)
        self.signin_manager = psqlSigninReq.SigninRequests(self.db_connection)

        self.logger.debug(f"PsqlManager initialized with schema: {schema_name}")

    def close(self):
        self.db_connection.close()

    def _databases(self):
        return (self.auth_manager.psql_database, self.signin_manager.psql_database)

    @contextmanager
    def transaction(self):
        databases = self._databases()
        others = databases[1:]
        for db in others:
            db._transaction_depth += 1
        try:
            with databases[0].transaction():
                yield
        finally:
            for db in others:
                db._transaction_depth -= 1

    ################################################ PROFILES ################################################

    def getProfile(self, unique_identifier: str = None, email: str = None):
        return self.auth_manager.getProfile(unique_identifier, email)

    def getProfiles(self):
        return self.auth_manager.getProfiles()

    def ping(self):
        return self.auth_manager.psql_database.selectOne(
            "SELECT current_user AS db_user, current_database() AS database"
        )

    def createProfile(self, email: str, firstname: str, lastname: str, status: str = "active", password: str = ""):
        return self.auth_manager.createProfile(email, firstname, lastname, status, password)

    def authenticate(self, email: str, password: str):
        return self.auth_manager.authenticate(email, password)

    def ensureTemplateProfile(self):
        return self.auth_manager.ensureTemplateProfile()

    ################################################ SIGN-IN ATTEMPTS ################################################

    def reserveEmailAttempt(self, email: str, window_seconds: int):
        return self.signin_manager.reserveEmailAttempt(email, window_seconds)

    def reserveClientAttempt(self, client_address: str, window_seconds: int):
        return self.signin_manager.reserveClientAttempt(client_address, window_seconds)

    def releaseAttempt(self, attempt):
        return self.signin_manager.releaseAttempt(attempt)

    def deleteExpiredAttempts(self, window_seconds: int):
        return self.signin_manager.deleteExpiredAttempts(window_seconds)

    ################################################ UPDATES ################################################

    def update(self, model_object):
        if isinstance(model_object, profiles.User):
            return self.auth_manager.updateProfile(model_object)
        return None

    ################################################ DELETES ################################################

    def delete(self, model_object):
        if isinstance(model_object, profiles.User):
            return self.auth_manager.deleteProfile(model_object)
        return None
