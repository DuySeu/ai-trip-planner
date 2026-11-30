"""The normal_answer flow: a chat reply with no web search, from the open plan when there is one."""

from __future__ import annotations

from typing import TYPE_CHECKING

from agents.normal_answer_agent import NormalAnswerAgent
from db.repositories import conversations
from models.model_router import CallContext
from orchestration.events import ChatEvent, progress_event
from orchestration.prompt_text import build_prompt
from orchestration.state_manager import ChatContext

if TYPE_CHECKING:
    # Imported for annotations only: orchestrator imports this module
    from collections.abc import Iterator

    from orchestration.orchestrator import ChatDeps
    from orchestration.state_manager import ChatTurn


# Answer from the open plan, or without one from the conversation and the visitor's starting point
def run(
    data: ChatContext, turn: ChatTurn, deps: ChatDeps, call_ctx: CallContext
) -> Iterator[ChatEvent]:
    agent = NormalAnswerAgent(deps.router)
    yield progress_event("writing_answer")
    if data.plan is not None:
        chunks = agent.about_plan(build_prompt(data, turn.message.content), call_ctx)
    else:
        # The saved answer outranks the visitor's current city
        with deps.pool.connection() as conn:
            draft = conversations.get_conversation(conn, turn.conversation_id).request_draft or {}
        content = build_prompt(
            data,
            turn.message.content,
            trip_details=False,
            starting_point=str(draft.get("origin") or turn.default_origin),
        )
        chunks = agent.general(content, call_ctx)
    for text in chunks:
        yield ChatEvent("token", {"text": text})
