from src.exceptions.base import (
    AppError,
    AuthenticationError,
    ConflictError,
    PermissionDeniedError,
)


class InvalidRefreshTokenError(AuthenticationError):
    pass


class EmailNotVerifiedError(PermissionDeniedError):
    pass


class InvalidTokenSubjectError(AuthenticationError):
    pass


class InvalidEmailError(AuthenticationError):
    pass


class EmailAlreadyExistsError(ConflictError):
    pass


class InvalidOAuthStateError(AppError):
    pass
