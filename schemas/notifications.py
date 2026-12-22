from typing import List, Optional
from uuid import UUID

from models.enums.term_update_type import TermUpdateType
from pydantic import BaseModel


class PushSubscriptionKeys(BaseModel):
    p256dh: str
    auth: str

class SubscribeRequest(BaseModel):
    user_uuid: UUID
    endpoint: str
    keys: PushSubscriptionKeys
    reason: Optional[List[str]] = None

class UnsubscribeRequest(BaseModel):
    endpoint: str

class UpdateTermRequest(BaseModel):
    title: str
    body: str
    update_type: TermUpdateType
    term_uuids: List[UUID]
class NewMentionCommentRequest(BaseModel):
    title: str
    term_uuid: UUID
    mentioned_user_uuids: List[UUID]