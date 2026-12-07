# Standard imports
import functools

# Custom imports
from psql.operations import database
from psql.models.auth import profiles


def _hash_password(password: str) -> str:
    if not password:
        return ""
    from django.contrib.auth.hashers import make_password
    return make_password(password)


@functools.cache
def _dummy_hash() -> str:
    from django.contrib.auth.hashers import make_password
    from django.utils.crypto import get_random_string
    return make_password(get_random_string(32))


# A missing profile or an empty hash still runs the hasher on the submitted
# password, so a failed sign-in takes as long whether or not the email exists.
def _password_matches(password: str, encoded: str) -> bool:
    from django.contrib.auth.hashers import check_password
    dummy = _dummy_hash()
    if not encoded:
        check_password(password, dummy)
        return False
    return check_password(password, encoded)


###################################################################### AUTHENTICATION ######################################################################

class AuthRequests:
    def __init__(self, psql_connection):
        self.psql_database = database.Database(psql_connection.conn)

    ################################################ PROFILES ################################################

    def getProfile(self, unique_identifier: str = None, email: str = None):
        result = None
        if unique_identifier:
            result = self.psql_database.selectOne(
                "SELECT * FROM profiles WHERE unique_identifier = %s",
                [str(unique_identifier)],
            )
        elif email:
            result = self.psql_database.selectOne(
                "SELECT * FROM profiles WHERE LOWER(email) = LOWER(%s)",
                [email],
            )
        if result:
            return profiles.User(result)
        return None

    def getProfiles(self):
        results = self.psql_database.execute("SELECT * FROM profiles ORDER BY id")
        return [profiles.User(row) for row in results]

    def createProfile(self, email: str, firstname: str, lastname: str, status: str = "active", password: str = ""):
        query = """
            INSERT INTO profiles (email, firstname, lastname, status, password_hash)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING *
        """
        result = self.psql_database.execute(query, [
            email,
            firstname,
            lastname,
            status,
            _hash_password(password),
        ])
        if result:
            return profiles.User(result[0])
        return None

    def authenticate(self, email: str, password: str):
        profile = self.getProfile(email=email)
        encoded = profile.password_hash if profile else ""
        if _password_matches(password, encoded):
            return profile
        return None

    def ensureTemplateProfile(self):
        existing = self.getProfile(email="hello@localhost")
        if existing:
            return existing
        created = self.createProfile("hello@localhost", "Hello", "World", password="hello")
        if created:
            return created
        return None

    def updateProfile(self, profileUser: profiles.User):
        query = """
            UPDATE profiles
            SET email = %s,
                firstname = %s,
                lastname = %s,
                status = %s
            WHERE unique_identifier = %s
            RETURNING *
        """
        result = self.psql_database.execute(query, [
            profileUser.email,
            profileUser.firstname,
            profileUser.lastname,
            profileUser.status,
            str(profileUser.unique_identifier),
        ])
        if result:
            return profiles.User(result[0])
        return None

    def deleteProfile(self, profileUser: profiles.User):
        removed = self.psql_database.delete(
            "DELETE FROM profiles WHERE unique_identifier = %s",
            [str(profileUser.unique_identifier)],
        )
        if removed:
            return True
        return None
