from extensions import Base
from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from ._base import ModelMixin


class CommentModel(Base, ModelMixin):
    __tablename__ = 'sc3_comment_model'

    id = Column('hash_id', Integer, primary_key=True, unique=True)
    discussion_id = Column(Integer, ForeignKey('sc3_discussion_model.vote_id'))
    user_id = Column(Integer, ForeignKey('sc3_user_model.hash_id'))
    text = Column(String, nullable=False)

    discussion = relationship('DiscussionModel', back_populates='comments')
    user = relationship('UserModel', back_populates='comments')

    @classmethod
    def create_new_comment(cls, discussion, user, text):
        new_entry = CommentModel()
        new_entry.discussion = discussion
        new_entry.user = user
        new_entry.text = text
        return new_entry

    def to_dict(self):
        return {
            "id": self.id,
            "text": self.text,
            "user_id": self.user_id,
        }