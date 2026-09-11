"""Domain exceptions.

Services raise these; the API layer never has to think about HTTP status codes,
and the handlers in `app/core/handlers.py` translate them into a single,
consistent error envelope.
"""

from typing import Any


class AppException(Exception):
    """Base class for every expected (i.e. non-bug) failure."""

    status_code: int = 500
    error_code: str = "internal_server_error"
    message: str = "An unexpected error occurred."

    headers: dict[str, str] | None = None

    def __init__(
        self,
        message: str | None = None,
        details: Any = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        """Initialize the app exception."""
        self.message = message or self.message
        self.details = details
        self.headers = headers or self.__class__.headers
        super().__init__(self.message)


class NotFoundError(AppException):
    """Represent a not found application error."""
    status_code = 404
    error_code = "not_found"
    message = "Resource not found."


class EmployeeNotFoundError(NotFoundError):
    """Report that a requested employee does not exist."""
    error_code = "employee_not_found"

    def __init__(self, employee_id: int | str) -> None:
        """Initialize the employee not found error."""
        super().__init__(f"Employee with id '{employee_id}' was not found.")


class ConflictError(AppException):
    """Represent a conflict application error."""
    status_code = 409
    error_code = "conflict"
    message = "Resource conflict."


class DuplicateEmployeeError(ConflictError):
    """Represent a duplicate employee application error."""
    error_code = "duplicate_employee"

    def __init__(self, field: str, value: str) -> None:
        """Initialize the duplicate employee error."""
        super().__init__(f"An employee with {field} '{value}' already exists.")


class BadRequestError(AppException):
    """Represent a bad request application error."""
    status_code = 400
    error_code = "bad_request"
    message = "The request could not be processed."


class InvalidSortFieldError(BadRequestError):
    """Report that a requested sort field is not allowed."""
    error_code = "invalid_sort_field"

    def __init__(self, field: str, allowed: list[str]) -> None:
        """Initialize the invalid sort field error."""
        super().__init__(
            f"Cannot sort by '{field}'.",
            details={"allowed_sort_fields": sorted(allowed)},
        )


class BusinessRuleViolationError(AppException):
    """Represent a business rule violation application error."""
    status_code = 422
    error_code = "business_rule_violation"
    message = "The request violates a business rule."


# --------------------------------------------------------------------------- #
#  Authentication & authorisation
# --------------------------------------------------------------------------- #
class AuthenticationError(AppException):
    """401 - we do not know who you are (or your proof expired)."""

    status_code = 401
    error_code = "not_authenticated"
    message = "Authentication credentials were missing or invalid."
    headers = {"WWW-Authenticate": "Bearer"}


class InvalidCredentialsError(AuthenticationError):
    """Report that the supplied login credentials are invalid."""
    error_code = "invalid_credentials"
    message = "Incorrect email or password."


class InvalidTokenError(AuthenticationError):
    """Report that an authentication token is invalid."""
    error_code = "invalid_token"

    def __init__(self, reason: str | None = None) -> None:
        """Initialize the invalid token error."""
        super().__init__("The token is invalid." + (f" ({reason})" if reason else ""))


class TokenExpiredError(AuthenticationError):
    """Report that an authentication token has expired."""
    error_code = "token_expired"
    message = "The token has expired. Use your refresh token to obtain a new one."


class TokenRevokedError(AuthenticationError):
    """Report that a refresh token was revoked or reused."""
    error_code = "token_revoked"
    message = "This refresh token has already been used or was revoked."


class InactiveUserError(AuthenticationError):
    """Report that a user account is inactive."""
    status_code = 403
    error_code = "inactive_user"
    message = "This account has been deactivated."
    headers = None


class PermissionDeniedError(AppException):
    """403 - we know who you are; you are just not allowed to do this."""

    status_code = 403
    error_code = "permission_denied"
    message = "You do not have permission to perform this action."

    def __init__(self, required: list[str] | None = None) -> None:
        """Initialize the permission denied error."""
        super().__init__(details={"required_roles": required} if required else None)


class DuplicateUserError(ConflictError):
    """Represent a duplicate user application error."""
    error_code = "duplicate_user"

    def __init__(self, email: str) -> None:
        """Initialize the duplicate user error."""
        super().__init__(f"A user with email '{email}' already exists.")
