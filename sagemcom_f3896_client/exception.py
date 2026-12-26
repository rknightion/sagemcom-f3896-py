class LoginFailedException(Exception):
    """An exception while logging in."""

    def __init__(self, message: str) -> None:
        super().__init__(message)


class UnexpectedStatusException(Exception):
    """A modem response had a different status from the one the endpoint requires."""

    def __init__(self, expected_status: int, status: int) -> None:
        self.expected_status = expected_status
        self.status = status
        super().__init__(f"Expected HTTP status {expected_status}, got {status}")
