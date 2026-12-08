"""Pydantic schemas for validating API input and serializing output."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Priority = Literal["Low", "Medium", "High", "Critical"]
Status = Literal["Open", "In Progress", "Resolved"]


class TicketCreate(BaseModel):
    customer_name: str = Field(min_length=1, max_length=120)
    subject: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=5000)
    priority: Priority = "Medium"

    @field_validator("customer_name", "subject", "description")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank.")
        return value


class TicketUpdate(BaseModel):
    customer_name: str | None = Field(default=None, min_length=1, max_length=120)
    subject: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, min_length=1, max_length=5000)
    priority: Priority | None = None
    status: Status | None = None

    @field_validator("customer_name", "subject", "description")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank.")
        return value


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_name: str
    subject: str
    description: str
    priority: Priority
    status: Status
    created_at: datetime


class TicketDelete(BaseModel):
    message: str
    ticket_id: int
