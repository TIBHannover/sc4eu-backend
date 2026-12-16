from enum import Enum


class AuthType(str, Enum):
    """How a user authenticates. Being a str enum, members compare equal to their plain string value."""

    LOCAL = "AUTH_LOCAL"
    TOKEN = "AUTH_TOKEN"
    GITHUB = "AUTH_GITHUB"
    GITLAB = "AUTH_GITLAB"
    GOOGLE = "AUTH_GOOGLE"
    SAP = "AUTH_SAP"
    LINKEDIN = "AUTH_LINKEDIN"

    def __str__(self):
        return self.value

    @property
    def is_oauth(self) -> bool:
        return self in OAUTH_AUTH_TYPES


# the e-mail address of these users is confirmed by the provider
OAUTH_AUTH_TYPES = frozenset(
    {
        AuthType.GITHUB,
        AuthType.GITLAB,
        AuthType.GOOGLE,
        AuthType.SAP,
        AuthType.LINKEDIN,
    }
)
