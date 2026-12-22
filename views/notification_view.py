from extensions import get_db
from fastapi import APIRouter, Body, Depends, status
from loguru import logger
from models.push_subscription_model import PushSubscriptionModel
from models.user_model import UserModel
from schemas.notifications import (
    NewMentionCommentRequest,
    SubscribeRequest,
    UnsubscribeRequest,
    UpdateTermRequest,
)
from services.notifications import notify_new_comment, notify_term_update
from sqlalchemy.orm import Session
from utils.exceptions.user_exceptions import UserNotFoundException

notification_router = APIRouter(prefix="/api/push", tags=["notifications"])

@notification_router.post("/subscribe", status_code=status.HTTP_204_NO_CONTENT)
async def create_new_push(
    payload: SubscribeRequest = Body(
        description="Body with choice, user_name and comment (optional)"
    ),
    db_session: Session = Depends(get_db),
):
    logger.debug(f"Endpoint called with {payload.endpoint}")

    user = db_session.query(UserModel).filter_by(uuid=payload.user_uuid).first()
    
    if not user:
        raise UserNotFoundException(payload.user_uuid)

    existing_sub = db_session.query(PushSubscriptionModel).filter_by(endpoint=payload.endpoint).first()

    if existing_sub:
        existing_sub.p256dh = payload.keys.p256dh
        existing_sub.auth = payload.keys.auth
    else:
        subscription = PushSubscriptionModel(
            user_id=user.id,
            endpoint=payload.endpoint,
            p256dh=payload.keys.p256dh,
            auth=payload.keys.auth,
        )
        db_session.add(subscription)

    db_session.commit()

@notification_router.post("/unsubscribe", status_code=status.HTTP_204_NO_CONTENT)
async def remove_existing_push(
    payload: UnsubscribeRequest = Body(description="Endpoint associated with push subscription"),
    db_session: Session = Depends(get_db),
):
    logger.debug(f"Endpoint called with {payload.endpoint}")

    db_session.query(PushSubscriptionModel).filter_by(endpoint=payload.endpoint).delete()
    db_session.commit()

@notification_router.post("/notifyTerms", status_code=status.HTTP_204_NO_CONTENT)
async def notify_existing_terms(
    payload: UpdateTermRequest = Body(description="Update that happened with terms in vocabualary"),
    db_session: Session = Depends(get_db),
):
    logger.debug(f"Endpoint called with {payload.title}")

    notify_term_update(db_session, payload.title, payload.body, payload.update_type)

@notification_router.post("/notifyComments", status_code=status.HTTP_204_NO_CONTENT)
async def notify_new_comments(
    payload: NewMentionCommentRequest = Body(description="New comment update object"),
    db_session: Session = Depends(get_db),
):
    logger.debug(f"Endpoint called with {payload.title}")

    notify_new_comment(db_session, payload.title, payload.term_uuid, payload.mentioned_user_uuids)