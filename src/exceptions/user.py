from src.exceptions.base import AuthenticationError


class InvalidCredentialsError(AuthenticationError):
    pass


class AlreadyExistsError(AuthenticationError):
    pass


class UserNotExistsError(AuthenticationError):
    pass


class WrongPasswordError(AuthenticationError):
    pass


class AccessDeniedError(AuthenticationError):
    pass
