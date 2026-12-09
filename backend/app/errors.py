"""Domain errors raised by services and translated to HTTP responses in app.main."""


class AppError(Exception):
    status_code = 400
    default_message = "Request could not be completed."

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.default_message
        super().__init__(self.message)


class AuthenticationError(AppError):
    status_code = 401
    default_message = "Authentication required."


class PermissionDeniedError(AppError):
    status_code = 403
    default_message = "You do not have permission to perform this action."


class NotFoundError(AppError):
    status_code = 404
    default_message = "Resource not found."


class DomainValidationError(AppError):
    status_code = 422
    default_message = "The request contains invalid data."
