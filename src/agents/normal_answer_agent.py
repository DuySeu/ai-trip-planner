"""Normal answer agent: the chat reply that needs no web search.

One streamed call (purpose ``normal_answer``). The caller renders the prompt content: the open
trip and its plan for about_plan, the visitor's starting point for general."""

from __future__ import annotations

from collections.abc import Iterator

from agents.base_agent import BaseAgent
from core.prompts import plan_answer_prompt, travel_advice_prompt
from models.model_router import CallContext


class NormalAnswerAgent(BaseAgent):
    # Answer a question about the plan of the open trip
    def about_plan(self, content: str, ctx: CallContext) -> Iterator[str]:
        return self.ask_stream("normal_answer", plan_answer_prompt, content, ctx)

    # Answer a greeting, small talk or a question with no plan open
    def general(self, content: str, ctx: CallContext) -> Iterator[str]:
        return self.ask_stream("normal_answer", travel_advice_prompt, content, ctx)
