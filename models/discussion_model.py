from extensions import Base
from sqlalchemy import Column, ForeignKey, Integer
from sqlalchemy.orm import relationship


class DiscussionModel(Base):
    __tablename__ = 'sc3_discussion_model'

    vote_id = Column(Integer, ForeignKey('sc3_vote_model.hash_id'), primary_key=True)

    vote = relationship('VoteModel', back_populates='discussion')
    comments = relationship('CommentModel', back_populates='discussion', lazy='dynamic')

    def __init__(self, **kwargs):
        super(DiscussionModel, self).__init__(**kwargs)

    @classmethod
    def default_discussion(cls, vote):
        return cls(vote=vote)

    def to_dict(self):
        return {
            "vote_id": self.vote_id,
            "comments": [comment.to_dict() for comment in self.comments]
        }