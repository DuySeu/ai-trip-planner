"""Advice agent: the chat reply written from web search results, citing each one as [n].

One streamed call (purpose ``advice``). The caller searches, saves and numbers the sources, and
renders them into the prompt content."""

from __future__ import annotations

from collections.abc import Iterator

from agents.base_agent import BaseAgent
from core.prompts import trip_research_answer_prompt
from models.model_router import CallContext


class AdviceAgent(BaseAgent):
    # Answer from the numbered search results
    def from_sources(self, content: str, ctx: CallContext) -> Iterator[str]:
        return self.ask_stream("advice", trip_research_answer_prompt, content, ctx)
