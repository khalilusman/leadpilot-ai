"""Business errors. Plain Python exceptions: they know nothing about HTTP."""


class IdempotencyConflict(Exception):
    """The Idempotency-Key was already used for a different enquiry."""


class EnquiryNotFound(Exception):
    """No enquiry exists with the requested id."""
