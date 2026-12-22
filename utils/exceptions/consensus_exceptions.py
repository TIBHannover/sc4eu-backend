from fastapi import HTTPException, status


class VoteNotFoundException(HTTPException):
    def __init__(self, vote_uuid: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vote with uuid {vote_uuid} not found",
        )


class AssigneeNotFoundException(HTTPException):
    def __init__(self, username: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with username {username} not found",
        )


class InvalidVoteStatusException(HTTPException):
    def __init__(self, value: str, expected: str):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status '{value}'. Expected one of: {expected}",
        )


class InvalidDecisionChoiceException(HTTPException):
    def __init__(self, value: str, expected: str):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid choice '{value}'. Expected one of: {expected}",
        )


class ActiveVoteExistsException(HTTPException):
    def __init__(self, term_uuid: str):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"There is already an ongoing consensus for {term_uuid} term",
        )


class VoteAlreadyClosedException(HTTPException):
    def __init__(self, vote_uuid):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Vote {vote_uuid} is already closed",
        )


class VoteNotActiveException(HTTPException):
    def __init__(self, vote_uuid):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Vote {vote_uuid} is not open for decisions",
        )


class InvalidVoteTypeException(HTTPException):
    def __init__(self, value: str, expected: str):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid vote type '{value}'. Expected one of: {expected}",
        )
