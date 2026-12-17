"""Load the last checkpoint, run one graph turn, and persist its outcome."""
from collections.abc import Callable
from datetime import datetime

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel

from app.agent.state import ConversationState
from app.agent.workflow import TurnContext, workflow
from app.db.repository import SessionRepository
from app.errors import SessionConflictError
from app.mcp_client import TravelToolClient


class TurnResult(BaseModel):
    state: ConversationState
    message: str
    version: int


class ConversationService:
    def __init__(
        self,
        make_llm: Callable[[], BaseChatModel],
        repo: SessionRepository,
        clock: Callable[[], datetime],
        tools: TravelToolClient,
    ):
        self._make_llm = make_llm
        self._repo = repo
        self._clock = clock
        self._tools = tools

    def handle_message(self, session_id: str, message: str, expected_version: int | None = None) -> TurnResult:
        stored = self._repo.get(session_id)
        if expected_version is not None and expected_version != (stored.version if stored else 0):
            raise SessionConflictError("This trip has changed. Refresh it to see the current details before continuing.")
        state = stored.state if stored else ConversationState(session_id=session_id)
        result = workflow.invoke(
            {"state": state, "message": message, "version": stored.version if stored else None,
             "expected_version": expected_version},
            context=TurnContext(self._make_llm, self._tools, self._repo, self._clock()),
        )
        state, version = result["state"], result["version"]
        if stored is None or result.get("save", True):
            state = state.model_copy(update={"user_message": message})
            saved = self._repo.save(state, expected_version=version)
            state, version = saved.state, saved.version
        assert version is not None
        return TurnResult(state=state, message=result["reply"], version=version)
