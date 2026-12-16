from extensions import Base
from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from ._base import ModelMixin


class PushSubscriptionModel(Base, ModelMixin):
    __tablename__ = 'sc3_push_subscription_model'

    id = Column("hash_id", Integer, primary_key=True, unique=True)
    user_id = Column(
        Integer, ForeignKey("sc3_user_model.hash_id"), nullable=False
    )
    endpoint = Column(String, nullable=False)
    p256dh = Column(String, nullable=False)
    auth = Column(String, nullable=False)

    user = relationship("UserModel", back_populates="subscriptions")

    def __init__(self, **kwargs):
        super(PushSubscriptionModel, self).__init__(**kwargs)