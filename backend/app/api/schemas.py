"""API request and response models."""
from datetime import datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from app.agent.state import BookingSummary, ConversationState
from app.mcp_servers.contracts import Booking, PassengerDetail, TicketDetails, ToolError, TravelOption

MAX_MESSAGE_LENGTH = 2000


class TicketReceipt(TicketDetails):
    passengers: list[PassengerDetail] | None = None

    @classmethod
    def for_session(cls, booking: Booking, session_id: str | None) -> "TicketReceipt":
        return cls(**booking.model_dump(exclude={"session_id", "passengers"}),
                   passengers=booking.passengers if session_id == booking.session_id else None)


class ToolReceiptResponse(BaseModel):
    ok: bool
    error: ToolError | None = None
    booking: TicketReceipt | None = None
    duplicate: bool = False


class MessageIn(BaseModel):
    message: str = Field(max_length=MAX_MESSAGE_LENGTH)

    @field_validator("message")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("message must not be empty")
        return v


class ChatRequest(MessageIn):
    session_id: str | None = Field(default=None, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    expected_version: int | None = Field(default=None, ge=0, strict=True)

    def resolved_session_id(self) -> str:
        return self.session_id or uuid4().hex


class ChatResponse(BaseModel):
    session_id: str
    version: int
    message: str
    workflow_status: str
    travel_request: dict[str, Any] | None = None
    missing_fields: list[str] | None = None
    results: list[TravelOption] | None = None
    selected_option: TravelOption | None = None
    booking_summary: BookingSummary | None = None
    booking_confirmation: Booking | None = None


class SessionResponse(BaseModel):
    session_id: str
    version: int
    created_at: datetime
    updated_at: datetime
    workflow_status: str
    state: ConversationState


class HealthResponse(BaseModel):
    status: str
    database: str
    version: str
    environment: str
    llm_provider: str
    llm_configured: bool
