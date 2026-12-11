from src.exceptions.base import AppError, BusinessValidationError


class InvalidWeightRangeError(BusinessValidationError):
    pass


class RequestExpiredError(BusinessValidationError):
    pass


class ImageLimitExceededError(BusinessValidationError):
    pass


class LargeImageError(AppError):
    pass


class UnsupportedImageTypeError(AppError):
    pass


class EmptyImageError(BusinessValidationError):
    pass


class InvalidReferenceError(BusinessValidationError):
    pass
