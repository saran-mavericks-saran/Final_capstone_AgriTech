class AgriTechException(Exception):
    """Base exception for the AgriTech platform."""
    pass


class OverlappingCycleException(AgriTechException):
    """BR1: Raised when a plot has an overlapping crop cycle."""
    pass


class RestrictedPesticideWindowException(AgriTechException):
    """BR2: Raised when a restricted pesticide is applied < 14 days before harvest."""
    pass


class HarvestQuantityExceededException(AgriTechException):
    """BR3: Raised when a produce lot exceeds available harvested quantity."""
    pass


class BelowReservePriceException(AgriTechException):
    """BR4: Raised when a sale price is lower than the lot's reserve price."""
    pass


class RecordNotFoundException(AgriTechException):
    """Raised when a queried record ID does not exist."""
    pass