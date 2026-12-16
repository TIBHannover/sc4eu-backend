# -*- coding: utf-8 -*-
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import Column, DateTime
from sqlalchemy.dialects.postgresql.base import UUID


class ModelMixin(object):
    """Columns shared by most tables."""

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(UTC))
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    def __repr__(self):
        return "<%s (id=%s)>" % (self.__class__.__name__, self.id)

    def __str__(self):
        return self.__repr__()
