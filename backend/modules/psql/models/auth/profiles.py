from datetime import datetime


class User:
    def __init__(self, profile_data: dict = None):
        self.id = ""
        self.unique_identifier = ""
        self.email = ""
        self.firstname = ""
        self.lastname = ""
        self.password_hash = ""
        self.status = ""
        self.created_at = ""

        if profile_data:
            self.init_properties(profile_data)

    ################################################ FUNCTIONS ################################################

    def init_properties(self, profile_data: dict):
        for key, value in profile_data.items():
            setattr(self, key, value)

    ################################################ GETTERS ################################################

    def getJSON(self):
        created_at = self.created_at
        if isinstance(created_at, datetime):
            created_at = created_at.strftime('%Y-%m-%d %H:%M:%S')
        return {
            'id': self.id,
            'unique_identifier': str(self.unique_identifier) if self.unique_identifier else "",
            'email': self.email,
            'firstname': self.firstname,
            'lastname': self.lastname,
            'status': self.status,
            'created_at': created_at,
        }
