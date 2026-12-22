from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import Optional

class Decision(BaseModel):
    vote_id: int
    user_id: int
    user_uuid: UUID
    user_name: str
    comment: Optional[str] = None
    choice: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class EmptyResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")


class VoteStatusResponse(BaseModel):
    uuid: UUID
    status: str
    model_config = ConfigDict(from_attributes=True)


class Comment(BaseModel):
    discussion_id: int
    user_id: int
    text: str


class Discussion(BaseModel):
    vote_id: int
    comments: Optional[list[Comment]] = None
    
class Vote(BaseModel):
    uuid: UUID
    term_uuid: UUID
    user_id: int
    assignee: str
    assignee_uuid: UUID
    status: str
    type: str
    reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    decisions: list[Decision]
    discussion: Optional[Discussion] = None
    model_config = ConfigDict(from_attributes=True)


class NonActiveConsensus(BaseModel):
    type: str
    status: str
    assignee: str
    assignee_uuid: UUID
    reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    decisions: list[Decision]
    approved_decisions: int
    rejected_decisions: int
    total_decisions: int
    model_config = ConfigDict(from_attributes=True)


class ConsensusOfWeek(BaseModel):
    term_uuid: UUID
    vote_uuid: UUID
    choice_count: int


class VoteUpdateRequest(BaseModel):
    user_name: str
    choice: str
    comment: Optional[str] = None


class NewVoteRequest(BaseModel):
    assignee: str
    type: str
    reason: Optional[str] = None