from fastapi import HTTPException, status


class InvalidTokenException(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )


class InvalidCredentialsException(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect e-mail or password",
        )


class WrongPasswordException(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Wrong current password provided",
        )


class InvalidRegistrationParametersException(HTTPException):
    def __init__(self, message: str = "Invalid parameters"):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message,
        )


class UnsupportedAuthTypeException(HTTPException):
    def __init__(self, auth_type):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Authentication type '{auth_type}' is not supported for this operation",
        )


class EmailAlreadyRegisteredException(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )


class EmailNotVerifiedException(HTTPException):
    """Login of a user whose e-mail is not verified yet. The caller needs the user to send a new verification link."""

    code = "EMAIL_NOT_VERIFIED"

    def __init__(self, user_id, display_name):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": self.code,
                "message": "Your email is not verified. Please click on the link that has just been sent to your "
                "email account to verify your email, then sign in",
                "user_id": str(user_id),
                "display_name": str(display_name),
            },
        )


class AccountDeactivatedException(HTTPException):
    """The account was deactivated (deletion requested or anonymized): no login, no session."""

    code = "ACCOUNT_DEACTIVATED"

    def __init__(self):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": self.code, "message": "This account has been deactivated"},
        )
