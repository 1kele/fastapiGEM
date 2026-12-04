from src.exceptions.base import AuthenticationError


class InvalidRefreshTokenError(AuthenticationError):
    pass
