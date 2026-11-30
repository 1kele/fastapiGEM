from src.exceptions.base import BusinessValidationError


class InvalidWeightRangeError(BusinessValidationError):
    pass


class RequestExpiredError(BusinessValidationError):
    pass
