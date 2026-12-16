"""
Errors with a fixed response format that clients can recognise by their "code".

    {"success": false, "code": "ACCOUNT_DEACTIVATED", "error": "This account has been deactivated"}

The FastAPI exception handler (app_fastapi_factory.api_error_handler) turns them into that response with their HTTP status.
"""


class ApiError(Exception):
    """Base class: subclasses set code, message and status."""

    code = "ERROR"
    message = "Something went wrong"
    status = 400

    def to_dict(self):
        return {"success": False, "code": self.code, "error": self.message}


class AccountDeactivatedError(ApiError):
    """The account was deactivated (deletion requested or anonymized): no login, no session."""

    code = "ACCOUNT_DEACTIVATED"
    message = "This account has been deactivated"
    status = 403
