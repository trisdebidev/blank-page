class SigninAttempt:
    def __init__(self, attempt_data: dict = None):
        self.bucket = ""
        self.attempts = 0
        self.window_start = None

        if attempt_data:
            self.init_properties(attempt_data)

    ################################################ FUNCTIONS ################################################

    def init_properties(self, attempt_data: dict):
        for key, value in attempt_data.items():
            setattr(self, key, value)
