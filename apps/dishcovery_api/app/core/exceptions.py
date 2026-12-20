class UserAlreadyExistsException(Exception):
    """Raised when a user attempts to register with an existing email."""

    def __init__(self, email: str = ""):
        detail = f"A user with email '{email}' already exists" if email else "A user with this email already exists"
        super().__init__(detail)
