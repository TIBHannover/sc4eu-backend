from typing import Optional, Union

from extensions import get_db
from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query
from fastapi.responses import JSONResponse
from loguru import logger
from models import UserModel
from models.enums.decision_choice import DecisionChoice
from models.enums.vote_status import VoteStatus
from models.enums.vote_type import VoteType
from models.vote_model import VoteModel
from schemas.votes import (
    ConsensusOfWeek,
    Decision,
    EmptyResponse,
    NewVoteRequest,
    NonActiveConsensus,
    Vote,
    VoteStatusResponse,
    VoteUpdateRequest,
)
from services.notifications import notify_close_vote, notify_new_vote
from sqlalchemy.orm import Session
from utils.exceptions.consensus_exceptions import (
    AssigneeNotFoundException,
    InvalidDecisionChoiceException,
    InvalidVoteStatusException,
    InvalidVoteTypeException,
    VoteNotFoundException,
)

term_router = APIRouter(prefix="/terms", tags=["terms"])
vote_router = APIRouter(prefix="/votes", tags=["votes"])
term_vote_router = APIRouter(prefix="/terms/{term_uuid}/votes", tags=["term_votes"])

@term_router.get("/consensus/{term_uuid}", response_model=Union[NonActiveConsensus, EmptyResponse])
async def get_consensus_term_uuid(
    term_uuid: str = Path(title="Term universally unique identifier (UUID)"),
    db_session: Session = Depends(get_db),
):

    if not term_uuid:
        raise HTTPException(status_code=400, detail="Term UUID is required")
    last_consensus = (
        db_session.query(VoteModel)
        .filter(
            VoteModel.term_uuid == term_uuid,
            VoteModel.status.notin_(
                [VoteStatus.UNDER_AGREEMENT, VoteStatus.UNDER_REVISION]
            ),
        )
        .order_by(VoteModel.created_at.desc())
        .first()
    )

    logger.error(f"last consensus: {last_consensus}")
    if not last_consensus:
        return {}

    return last_consensus


@term_router.get("/ofTheWeek", response_model=Union[ConsensusOfWeek, EmptyResponse])
async def get_consensus_of_the_week(
    db_session: Session = Depends(get_db),
):

    choices = VoteModel.consensus_with_most_choices_in_week(db_session)

    if not choices:
        return {}

    return choices[0]


@vote_router.get("", response_model=list[Vote])
async def get_all_votes(
    status: Optional[str] = Query(None, description="Filter by status"),
    db_session: Session = Depends(get_db),
):
    votes_query = VoteModel.get_votes_fastapi(db_session)

    if status:
        if not VoteStatus.is_valid(status):
            raise InvalidVoteStatusException(status, VoteStatus.to_string())
        votes_query = votes_query.filter_by(status=VoteStatus(status))

    return votes_query.order_by(VoteModel.created_at.desc()).all()


@term_vote_router.get("", response_model=Optional[list[Vote]])
async def get_votes(
    term_uuid: Optional[str] = Path(title="Term universally unique identifier (UUID)"),
    status: Optional[str] = Query(None, description="Filter by status"),
    db_session: Session = Depends(get_db),
):
    votes_query = VoteModel.get_all_votes_for_term_uuid_fastapi(db_session, term_uuid)
    if status:
        if not VoteStatus.is_valid(status):
            raise InvalidVoteStatusException(status, VoteStatus.to_string())
        votes_query = votes_query.filter_by(status=VoteStatus(status))

    return votes_query.order_by(VoteModel.created_at.desc()).all()


@term_vote_router.post("")
async def create_new_vote(
    term_uuid: str = Path(title="Term universally unique identifier (UUID)"),
    payload: NewVoteRequest = Body(
        description="Body with choice, user_name and comment (optional)"
    ),
    db_session: Session = Depends(get_db),
):

    if not payload.type or not payload.assignee:
        raise HTTPException(
            status_code=400,
            detail="Vote type and assignee is required",
        )

    if not VoteType.is_valid(payload.type):
        raise InvalidVoteTypeException(payload.type, ", ".join(VoteType.get_valid_options()))

    user = db_session.query(UserModel).filter_by(display_name=payload.assignee).first()

    if not user:
        raise AssigneeNotFoundException(payload.assignee)

    vote = VoteModel.initiate_new_vote_fastapi(
        db_session, term_uuid, user, payload.type, payload.reason
    )

    notify_new_vote(db_session, vote)

    return JSONResponse(content=str(vote.uuid), status_code=201)

@term_vote_router.put("/{vote_uuid}/close", response_model=VoteStatusResponse)
async def close_vote(
    vote_uuid: str = Path(title="Vote universally unique identifier (UUID)"),
    db_session: Session = Depends(get_db),
):

    vote = db_session.query(VoteModel).filter_by(uuid=vote_uuid).first()

    if not vote:
        raise VoteNotFoundException(vote_uuid)

    vote = VoteModel.admin_close_vote(db_session, vote)
    notify_close_vote(db_session, vote)
    return VoteStatusResponse(uuid=vote.uuid, status=vote.status.value)


@term_vote_router.put("/{vote_uuid}", response_model=Decision)
async def update_vote_decision(
    term_uuid: str = Path(title="Term universally unique identifier (UUID)"),
    vote_uuid: str = Path(title="Vote universally unique identifier (UUID)"),
    payload: VoteUpdateRequest = Body(
        description="Body with choice, user_name and comment (optional)"
    ),
    db_session: Session = Depends(get_db),
):
    logger.error(f"Received payload = {payload}")

    user = db_session.query(UserModel).filter_by(display_name=payload.user_name).first()
    if not user:
        raise AssigneeNotFoundException(payload.user_name)

    if not payload.choice or not DecisionChoice.is_valid(payload.choice):
        raise InvalidDecisionChoiceException(
            payload.choice, DecisionChoice.to_string()
        )

    vote = db_session.query(VoteModel).filter_by(uuid=vote_uuid).first()

    if not vote:
        raise VoteNotFoundException(vote_uuid)

    return VoteModel.update_vote_decision(
        db_session, vote_uuid, user, payload.choice, payload.comment
    )
