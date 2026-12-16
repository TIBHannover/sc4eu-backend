import os
import random
import string
from datetime import UTC, datetime
from uuid import UUID as UUID_TYPE
from uuid import uuid4

from errors import AccountDeactivatedError
from extensions import Base
from libgravatar import Gravatar
from passlib.hash import sha256_crypt
from sqlalchemy import Boolean, Column, DateTime, Integer, String
from sqlalchemy.dialects.postgresql.base import UUID
from sqlalchemy.orm import backref, relationship

from ._base import ModelMixin
from .role_model import Role
from .user_roles import UsersRoles

AUTH_GITHUB = "AUTH_GITHUB"
AUTH_LOCAL = "AUTH_LOCAL"
AUTH_TOKEN = "AUTH_TOKEN"
AUTH_GITLAB = "AUTH_GITLAB"
AUTH_GOOGLE = "AUTH_GOOGLE"
AUTH_SAP = "AUTH_SAP"
AUTH_LINKEDIN = "AUTH_LINKEDIN"

OAUTH_AUTH_TYPES = {AUTH_GITHUB, AUTH_GITLAB, AUTH_GOOGLE, AUTH_SAP, AUTH_LINKEDIN}

TERMS_NOT_ACCEPTED = "The terms and conditions must be accepted"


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
                new_entry.auth_type = AUTH_LOCAL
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
        token_valid = sha256_crypt.verify(user_id, token)
        if token_valid:
            user = db_session.query(UserModel).filter_by(uuid=user_id).first()
            if user and not user.active:
                raise AccountDeactivatedError()
            if user:
                is_email_valid = cls.is_email_valid(db_session, user.email_address)
                if is_email_valid:
                    name = user.display_name
                    email = user.email_address
                    g = Gravatar(email)
                    gravatar_id = g.email_hash
                    role = cls.get_user_role_for_id(user_id, db_session)
                    return {
                        "displayName": name,
                        "userEmail": email,
                        "gravatarId": gravatar_id,
                        "userId": str(user.uuid),
                        "role": role,
                    }
                else:
                    return {"error": "User is not verified"}
            else:
                return {"error": "Invalid Token or User"}
        else:
            return {"error": "Invalid Token"}

    @classmethod
    def find_or_login_user(cls, db_session, params):
        if params["auth_type"] == AUTH_LOCAL or params["auth_type"] == AUTH_TOKEN:
            exists = cls.exists_in_db(db_session, params["email"])
            is_email_valid = cls.is_email_valid(db_session, params["email"])

            if exists:
                user = (
                    db_session.query(UserModel)
                    .filter_by(email_address=params["email"])
                    .first()
                )
                if is_email_valid:
                    res = cls.getUser(db_session, params)
                    if res["success"] and not user.active:
                        raise AccountDeactivatedError()
                    # create a bToken
                    # we create an ssh encryption using the user id
                    if res["success"]:
                        res["bToken"] = sha256_crypt.encrypt(res["user_id"])
                        res["terms_version"] = user.terms_version
                    return res
                else:
                    return {
                        "is_email_valid": False,
                        "user_id": str(user.uuid),
                        "displayName": str(user.display_name),
                        "success": False,
                        "error": "Your email is not verified. Please Click on the link that has just been sent your "
                        "email account to verify your email than Sign In",
                    }
            else:
                return {"success": False, "error": "Error: No such user exists"}

    @classmethod
    def login_oauth_user(cls, db_session, email):
        """
        Login after the OAuth provider has confirmed the e-mail address. Never creates a user:
        registration needs the explicit acceptance of the terms, see create_user.
        """
        user = (
            db_session.query(UserModel).filter_by(email_address=email).first()
            if email
            else None
        )
        if user is None:
            return {"success": False, "registered": False}
        if not user.active:
            raise AccountDeactivatedError()
        return {
            "success": True,
            "registered": True,
            "user_id": str(user.uuid),
            "bToken": sha256_crypt.encrypt(str(user.uuid)),
            "terms_version": user.terms_version,
        }

    @classmethod
    def verify_user_password(cls, db_session, user_id, password):
        password_hash = (
            db_session.query(UserModel.passwd_hash).filter_by(uuid=user_id).scalar()
        )
        if password_hash is None:
            return False
        return sha256_crypt.verify(password, password_hash)

    @classmethod
    def getUser(cls, db_session, params):
        email = params.get("email")
        auth_type = params.get("auth_type")
        if auth_type == AUTH_LOCAL:
            passwd = params.get("passwd")
            pass_hash = (
                db_session.query(UserModel.passwd_hash)
                .filter_by(email_address=email)
                .first()
            )
            if not pass_hash:  # Access the first element of the tuple
                return {"success": False, "error": "Incorrect Password"}
            correct_credentials = sha256_crypt.verify(passwd, pass_hash[0])
            if correct_credentials:
                # returning an object for the express server to create the jwt token
                user = (
                    db_session.query(UserModel).filter_by(email_address=email).first()
                )
                return {"success": True, "user_id": str(user.uuid)}
            else:
                return {"success": False, "error": "Incorrect Password"}

        # OAuth users log in with login_oauth_user
        return False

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
            return {"success": False, "reason": "User not found"}
        if user.deletion_requested_at is None:
            user.deletion_requested_at = datetime.now(UTC)
        user.active = False
        user.subscriptions.clear()  # no more push notifications
        db_session.commit()
        return {"success": True}

    @classmethod
    def delete_user(cls, db_session, user_uuid):
        user = (
            db_session.query(UserModel)
            .filter_by(uuid=user_uuid)
            .with_for_update()
            .one_or_none()
        )

        if user is None:
            return {"success": False, "reason": "User not found"}
        if not user.active:
            return {"success": True, "reason": "User already deactivate"}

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
            return {"success": True}
        except:
            db_session.rollback()
            raise

    @classmethod
    def update_user_role(cls, db_session, user_uuid, user_role):

        user_to_update_exists = (
            db_session.query(UserModel.uuid).filter_by(uuid=user_uuid).first()
            is not None
        )

        if user_to_update_exists:
            to_delete_entry = (
                db_session.query(UserModel).filter_by(uuid=user_uuid).first()
            )
            user_id = to_delete_entry.id
            UsersRoles.update_user_role(db_session, user_id, user_role)
            return "true"
        return "false"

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
    def is_email_valid(cls, db_session, email):
        is_email_exists = (
            db_session.query(UserModel).filter_by(email_address=email).first()
            is not None
        )

        if is_email_exists:
            user_email_valid = (
                db_session.query(UserModel).filter_by(email_address=email).first()
            )
            if not user_email_valid.email_valid:
                return False
            else:
                return (
                    db_session.query(UserModel.email_address)
                    .filter_by(email_address=email)
                    .first()
                    is not None
                )

    # This method should only be allowed to be used for users with role ADMIN!
    @classmethod
    def getAllUsers(cls, db_session):
        result = db_session.query(UserModel).order_by(UserModel.created_at.desc()).all()
        if len(result) == 0:
            return False
        else:
            return result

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
            return {
                "task": "create user",
                "success": False,
                "error": "Invalid Parameters",
            }
        if cls.exists_in_db(db_session, email):
            return {
                "task": "create user",
                "success": False,
                "error": "Email already registered",
            }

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
        return {
            "task": "create user",
            "success": True,
            "user_id": str(new_entry.uuid),
            "bToken": sha256_crypt.encrypt(str(new_entry.uuid)),
            "terms_version": new_entry.terms_version,
        }

    @classmethod
    def accept_terms(cls, db_session, user_uuid, terms_version):
        """Records that an existing user explicitly accepted this version of the terms."""
        if not user_uuid or not terms_version:
            return {"success": False, "error": "Invalid Parameters"}
        try:
            user_uuid = UUID_TYPE(str(user_uuid))
        except ValueError:
            return {"success": False, "error": "Invalid Parameters"}
        user = db_session.query(UserModel).filter_by(uuid=user_uuid).first()
        if user is None or not user.active:
            return {"success": False, "error": "No user found"}
        cls._accept_terms(user, terms_version)
        db_session.commit()
        return {"success": True, "terms_version": user.terms_version}

    @classmethod
    def create_user_from_email(cls, db_session, params):
        # validate email params:
        valid = False
        if "username" in params.keys():
            if "password" in params.keys():
                valid = True

        if valid:
            # check if user already exists
            if cls.exists_in_db(db_session, params["username"]):
                return {
                    "task": "create user from email",
                    "success": False,
                    "error": "Email already registered",
                }

            new_entry = UserModel()
            new_entry.auth_type = params["auth_type"]
            new_entry.display_name = params["displayName"]
            # // assign default role
            _user_role = (
                db_session.query(Role).filter(Role.name == "Public User").first()
            )
            new_entry.roles = [_user_role]  # default user role

            new_entry.email_address = params["username"]
            passwd = params["password"]
            if len(passwd) == 0:
                return {
                    "task": "create user from email",
                    "success": False,
                    "error": "Something Went wrong",
                }

            new_entry.passwd_hash = sha256_crypt.encrypt(passwd)
            cls._accept_terms(new_entry, params["terms_version"])

            # add to db
            db_session.add(new_entry)
            db_session.commit()
            return {
                "task": "create user from email",
                "success": True,
                "user_id": str(new_entry.uuid),
                "bToken": sha256_crypt.encrypt(str(new_entry.uuid)),
                "terms_version": new_entry.terms_version,
            }
        else:
            return {
                "task": "create user from email",
                "success": False,
                "error": "Invalid Parameters",
            }

    @classmethod
    def update_user_settings(cls, db_session, user_id, token):
        if token:
            try:
                token_valid = sha256_crypt.verify(user_id, token)
                if token_valid:
                    db_session.query(UserModel).filter_by(uuid=user_id).first()
                    db_session.commit()

                    return {"success": True}

            except:
                return {"error": "You dont have permission on this page"}

    @classmethod
    def get_profile_info(cls, db_session, user_id, token):
        user = db_session.query(UserModel).filter_by(uuid=user_id).first()
        g = Gravatar(user.email_address)
        gravatar_id = g.email_hash
        if token:
            try:
                token_valid = sha256_crypt.verify(user_id, token)

                if token_valid:
                    # todo : what does a user need in his profile????
                    res = {
                        "user": {
                            "name": user.display_name,
                            "email": user.email_address,
                            "auth_type": user.auth_type,
                            "valid_email": user.email_valid,
                            "gravatarId": gravatar_id,
                        }
                    }
                    return res
                    # todo: request project information
                else:
                    return {"error": "You dont have permission on this page"}
            except:
                return {"error": "You dont have permission on this page"}

        else:
            # just the view of a profile

            res = {"user": {"name": user.display_name, "gravatarId": gravatar_id}}
            # todo: request project information
            return res

    @classmethod
    def edit_email_valid(cls, db_session, uuid):
        user_to_update_exists = (
            db_session.query(UserModel).filter_by(uuid=uuid).first() is not None
        )

        if user_to_update_exists:
            user_email_valid = db_session.query(UserModel).filter_by(uuid=uuid).first()
            user_email_valid.email_valid = True

            db_session.commit()

    @classmethod
    def update_password(cls, db_session, uuid, password):
        user_to_update_exists = (
            db_session.query(UserModel).filter_by(uuid=uuid).first() is not None
        )

        if user_to_update_exists:
            user_password = db_session.query(UserModel).filter_by(uuid=uuid).first()
            user_password.passwd_hash = sha256_crypt.encrypt(password)

            db_session.commit()
            return {"success": True, "message": "Password changed successfully "}

        return {
            "success": False,
            "reason": "User not found",
            "message": "something went wrong please try again after some time",
        }

    @classmethod
    def is_email_exists(cls, db_session, email):
        email_exists = (
            db_session.query(UserModel).filter_by(email_address=email).first()
            is not None
        )
        if email_exists:
            user = db_session.query(UserModel).filter_by(email_address=email).first()
            return {
                "success": True,
                "message": "Email is exist",
                "user_id": str(user.uuid),
                "display_name": str(user.display_name),
            }

        return {"success": False, "message": "Email does not exist"}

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
