"""Shared schema primitives and enums."""

from __future__ import annotations

from enum import Enum
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints


class CustomerTierSchema(str, Enum):
    """Public API tier values (aligns with billing_engine.CustomerTier)."""

    standard = "standard"
    premium = "premium"
    enterprise = "enterprise"


CorrelationId = Annotated[str, StringConstraints(min_length=8, max_length=128)]

RequestId = Annotated[str, StringConstraints(min_length=4, max_length=256)]


class SchemaBase(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
