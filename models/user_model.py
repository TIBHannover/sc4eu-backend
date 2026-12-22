import os
import random
import string
from datetime import UTC, datetime
from uuid import UUID as UUID_TYPE
from uuid import uuid4

from extensions import Base
from libgravatar import Gravatar
from passlib.hash import sha256_crypt
from utils.exceptions.auth_exceptions import (
    AccountDeactivatedException,
    EmailAlreadyRegisteredException,
    EmailNotVerifiedException,
    InvalidCredentialsException,
    InvalidRegistrationParametersException,
    InvalidTokenException,
)
from utils.exceptions.user_exceptions import RoleNotFoundException, UserNotFoundException
from sqlalchemy import Boolean, Column, DateTime, Integer, String
from sqlalchemy.dialects.postgresql.base import UUID
from sqlalchemy.orm import backref, relationship

from ._base import ModelMixin
from .enums.auth_type import AuthType
from .role_model import Role
from .user_roles import UsersRoles



class UserModel(Base, ModelMixin):
    __tablename__ = "sc3_user_model"

    id = Column("hash_id", Integer, primary_key=True, unique=True)
    uuid = Column("uuid", UUID(as_uuid=True), unique=True, default=uuid4)
    display_name = Column("display_name", String)
    email_address = Column("email_address", String)
    passwd_hash = Column("passwd_hash", String)
    auth_type = Column("auth_type", String)
    email_valid = Column("email_valid", Boolean, default=False)
    active = Column("account_active", Boolean, default=True)

    anonymized_at = Column(
        "anonymized_at", DateTime(timezone=True), nullable=True
    )
    deletion_requested_at = Column(
        "deletion_requested_at", DateTime(timezone=True), nullable=True
    )
    deleted_at = Column("deleted_at", DateTime(timezone=True), nullable=True)

    terms_version = Column("terms_version", String, nullable=True)
    terms_accepted_at = Column(
        "terms_accepted_at", DateTime(timezone=True), nullable=True
    )

    # Relationships
    roles = relationship(
        "Role",
        secondary="sc3_users_roles",
        backref=backref("sc3_user_model", lazy="dynamic"),
    )
    votes = relationship(
        "VoteModel", back_populates="user", cascade="all, delete-orphan"
    )
    decisions = relationship(
        "DecisionModel", back_populates="user", cascade="all, delete-orphan"
    )
    comments = relationship(
        "CommentModel", back_populates="user", cascade="all, delete-orphan"
    )
    subscriptions = relationship(
        "PushSubscriptionModel", back_populates="user", cascade="all, delete-orphan"
    )

    def __init__(self, **kwargs):
        super(UserModel, self).__init__(**kwargs)

    @property
    def role(self) -> str | None:
        return self.roles[0].name if self.roles else None

    # Creates default admin user
    @classmethod
    def initialize_admin_user(cls, db_session):
        if os.environ["ADMIN_ADDRESS"]:
            user = (
                db_session.query(UserModel)
                .filter_by(email_address=os.environ["ADMIN_ADDRESS"])
                .first()
            )
            if user is None:
                print("there is no admin user, creating one! ")
                new_entry = UserModel()
                new_entry.auth_type = AuthType.LOCAL.value
                new_entry.display_name = "System ADMIN"
                # // assign default role
                _user_role = (
                    db_session.query(Role).filter(Role.name == "System Admin").first()
                )
                new_entry.roles = [_user_role]  # default user role
                new_entry.email_address = os.environ["ADMIN_ADDRESS"]
                new_entry.passwd_hash = sha256_crypt.encrypt(os.environ["ADMIN_SECRET"])
                new_entry.email_valid = True

                db_session.add(new_entry)
                db_session.commit()

    @classmethod
    def get_header_info_for_user(cls, db_session, user_id, token):
        if not cls._is_token_valid(user_id, token):
            raise InvalidTokenException()
        user = db_session.query(UserModel).filter_by(uuid=user_id).first()
        if user is None:
            raise InvalidTokenException()
        if not user.active:
            raise AccountDeactivatedException()
        if not user.email_valid:
            raise EmailNotVerifiedException(user.uuid, user.display_name)
        return {
            "displayName": user.display_name,
            "userEmail": user.email_address,
            "gravatarId": Gravatar(user.email_address).email_hash,
            "userId": str(user.uuid),
            "role": user.role,
        }

    @staticmethod
    def _is_token_valid(user_id, token):
        try:
            return sha256_crypt.verify(str(user_id), token)
        except ValueError:  # not a sha256_crypt hash at all
            return False

    @staticmethod
    def _auth_result(user):
        # the Express server creates the login token from it
        return {
            "user_id": str(user.uuid),
            "bToken": sha256_crypt.encrypt(str(user.uuid)),
            "terms_version": user.terms_version,
        }

    @classmethod
    def login_local_user(cls, db_session, email, password):
        user = db_session.query(UserModel).filter_by(email_address=email).first() if email else None
        # the same answer for an unknown e-mail and a wrong password: do not reveal which e-mails are registered
        if user is None or not user.passwd_hash or not password or not sha256_crypt.verify(password, user.passwd_hash):
            raise InvalidCredentialsException()
        if not user.email_valid:
            raise EmailNotVerifiedException(user.uuid, user.display_name)
        if not user.active:
            raise AccountDeactivatedException()
        return cls._auth_result(user)

    @classmethod
    def login_oauth_user(cls, db_session, email):
        """
        Login after the OAuth provider has confirmed the e-mail address. Never creates a user:
        registration needs the explicit acceptance of the terms, see create_user_oauth.
        Raises UserNotFoundException if the e-mail address is not registered yet.
        """
        user = db_session.query(UserModel).filter_by(email_address=email).first() if email else None
        if user is None:
            raise UserNotFoundException(email)
        if not user.active:
            raise AccountDeactivatedException()
        return cls._auth_result(user)

    @classmethod
    def verify_user_password(cls, db_session, user_id, password):
        user = db_session.query(UserModel).filter_by(uuid=user_id).first()
        if user is None:
            raise UserNotFoundException(user_id)
        if user.passwd_hash is None:
            return False
        return sha256_crypt.verify(password, user.passwd_hash)

    @classmethod
    def request_deletion(cls, db_session, user_uuid):
        """
        The user asked for the full deletion of the account: the account is deactivated at once (no login any more)
        and the request time is recorded; an administrator deletes the data afterwards.
        """
        user = (
            db_session.query(UserModel)
            .filter_by(uuid=user_uuid)
            .with_for_update()
            .one_or_none()
        )
        if user is None:
            raise UserNotFoundException(user_uuid)
        if user.deletion_requested_at is None:
            user.deletion_requested_at = datetime.now(UTC)
        user.active = False
        user.subscriptions.clear()  # no more push notifications
        db_session.commit()

    @classmethod
    def delete_user(cls, db_session, user_uuid):
        user = (
            db_session.query(UserModel)
            .filter_by(uuid=user_uuid)
            .with_for_update()
            .one_or_none()
        )

        if user is None:
            raise UserNotFoundException(user_uuid)
        if not user.active:
            return  # already deactivated

        try:
            unique_string = "".join(
                random.choices(string.ascii_letters + string.digits, k=8)
            )
            deleted_name = f"UserDeleted-{unique_string}"
            user.display_name = deleted_name
            user.email_address = f"{deleted_name}@deleted.invalid"
            user.passwd_hash = None
            user.active = False
            user.subscriptions.clear()
            user.anonymized_at = datetime.now(UTC)

            user_role = db_session.query(UsersRoles).filter_by(user_id=user.id).first()
            if user_role:
                user_role.role_id = 1

            db_session.commit()
        except Exception:
            db_session.rollback()
            raise

    @classmethod
    def update_user_role(cls, db_session, user_uuid, role_id):
        user = db_session.query(UserModel).filter_by(uuid=user_uuid).first()
        if user is None:
            raise UserNotFoundException(user_uuid)
        if db_session.get(Role, role_id) is None:
            raise RoleNotFoundException(role_id)
        UsersRoles.update_user_role(db_session, user.id, role_id)

    @classmethod
    def get_all_users_for_dashboard(cls, db_session):
        return db_session.query(UserModel).order_by(UserModel.created_at.desc()).all()

    @classmethod
    def get_user_role_for_id(cls, user_id, db_session):
        user = db_session.query(UserModel).filter_by(uuid=user_id).first()
        return user.roles[0].name if user and user.roles else None

    @classmethod
    def exists_in_db(cls, db_session, email):
        if not email or len(email) == 0:
            return False
        else:
            return (
                db_session.query(UserModel.email_address)
                .filter_by(email_address=email)
                .first()
                is not None
            )

    @classmethod
    def get_user_id_for_uuid(cls, db_session, uuid_user):
        user_id = db_session.query(UserModel).filter_by(uuid=uuid_user).first()
        if not user_id:
            return None
        return user_id.id

    @classmethod
    def get_user_for_uuid(cls, db_session, uuid_user):
        return db_session.query(UserModel).filter_by(uuid=uuid_user).first()

    @staticmethod
    def _accept_terms(user, terms_version):
        user.terms_version = terms_version
        user.terms_accepted_at = datetime.now(UTC)

    @classmethod
    def create_user_oauth(cls, db_session, params):
        # the e-mail address has been confirmed by the OAuth provider
        email = params.get("email")
        if not email:
            raise InvalidRegistrationParametersException("An e-mail address is required")
        if cls.exists_in_db(db_session, email):
            raise EmailAlreadyRegisteredException()

        new_entry = UserModel()
        new_entry.auth_type = params["auth_type"]
        new_entry.display_name = params.get("displayName") or email
        new_entry.email_address = email
        new_entry.email_valid = True
        _user_role = db_session.query(Role).filter(Role.name == "Public User").first()
        new_entry.roles = [_user_role]  # default user role
        cls._accept_terms(new_entry, params["terms_version"])

        db_session.add(new_entry)
        db_session.commit()
        return cls._auth_result(new_entry)

    @classmethod
    def accept_terms(cls, db_session, user_uuid, terms_version):
        """Records that an existing user explicitly accepted this version of the terms."""
        if not user_uuid or not terms_version:
            raise InvalidRegistrationParametersException()
        try:
            user_uuid = UUID_TYPE(str(user_uuid))
        except ValueError:
            raise InvalidRegistrationParametersException("Invalid user id")
        user = db_session.query(UserModel).filter_by(uuid=user_uuid).first()
        if user is None or not user.active:
            raise UserNotFoundException(user_uuid)
        cls._accept_terms(user, terms_version)
        db_session.commit()
        return user.terms_version

    @classmethod
    def create_user_from_email(cls, db_session, params):
        email = params.get("username")
        password = params.get("password")
        display_name = params.get("displayName")
        if not email or not password or not display_name:
            raise InvalidRegistrationParametersException("Username, password and display name are required")
        if cls.exists_in_db(db_session, email):
            raise EmailAlreadyRegisteredException()

        new_entry = UserModel()
        new_entry.auth_type = params["auth_type"]
        new_entry.display_name = display_name
        _user_role = db_session.query(Role).filter(Role.name == "Public User").first()
        new_entry.roles = [_user_role]  # default user role
        new_entry.email_address = email
        new_entry.passwd_hash = sha256_crypt.encrypt(password)
        cls._accept_terms(new_entry, params["terms_version"])

        db_session.add(new_entry)
        db_session.commit()
        return cls._auth_result(new_entry)

    @classmethod
    def update_user_settings(cls, db_session, user_id, token):
        # nothing is stored yet: only the identity is checked
        if not cls._is_token_valid(user_id, token):
            raise InvalidTokenException()
        if db_session.query(UserModel).filter_by(uuid=user_id).first() is None:
            raise UserNotFoundException(user_id)

    @classmethod
    def get_profile_info(cls, db_session, user_id, token):
        user = db_session.query(UserModel).filter_by(uuid=user_id).first()
        if user is None:
            raise UserNotFoundException(user_id)
        profile = {
            "name": user.display_name,
            "gravatarId": Gravatar(user.email_address).email_hash,
        }
        if token is None:
            # just the view of a profile
            return {"user": profile}

        if not cls._is_token_valid(user_id, token):
            raise InvalidTokenException()
        # todo : what does a user need in his profile????
        profile.update(
            {
                "email": user.email_address,
                "auth_type": user.auth_type,
                "valid_email": user.email_valid,
            }
        )
        return {"user": profile}

    @classmethod
    def edit_email_valid(cls, db_session, uuid):
        user = db_session.query(UserModel).filter_by(uuid=uuid).first()
        if user is None:
            raise UserNotFoundException(uuid)
        user.email_valid = True
        db_session.commit()

    @classmethod
    def update_password(cls, db_session, uuid, password):
        user = db_session.query(UserModel).filter_by(uuid=uuid).first()
        if user is None:
            raise UserNotFoundException(uuid)
        user.passwd_hash = sha256_crypt.encrypt(password)
        db_session.commit()

    @classmethod
    def find_user_by_email(cls, db_session, email):
        return db_session.query(UserModel).filter_by(email_address=email).first()

    @classmethod
    def get_user_detail_by_id(cls, db_session, user_id):
        user = db_session.query(UserModel).filter_by(id=user_id).first()
        if user:
            userDetailObject = {
                "uuid": user.uuid,
                "display_name": user.display_name,
                "email_address": user.email_address,
                "auth_type": user.auth_type,
                "email_valid": user.email_valid,
                "active": user.active,
                "role": user.role,
            }
            return userDetailObject
        return None

    @classmethod
    def get_All_System_Admin(cls, db_session):
        return (
            db_session.query(UserModel)
            .filter(UserModel.roles.any(Role.name == "System Admin"))
            .order_by(UserModel.created_at.desc())
            .all()
        )
