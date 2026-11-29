from __future__ import annotations

from datetime import datetime

import pytest

from core.config import config
from core.constants import ModelId
from core.settings import load_settings
from core.wiring import build_llm, build_router
from models.provider import BedrockProvider, OpenAIProvider, OpenRouterProvider
from tests.unit.test_settings import MIN_ENV


@pytest.mark.parametrize(
    ("value", "cls"),
    [
        ("openrouter", OpenRouterProvider),
        ("openai", OpenAIProvider),
        ("bedrock", BedrockProvider),
    ],
)
def test_build_llm_makes_the_provider_named_in_settings(value, cls, monkeypatch):
    # The keys come from core.config (the process environment), like in the app
    monkeypatch.setattr(config, "OPENAI_API_KEY", "k")
    settings = load_settings({**MIN_ENV, "LLM_PROVIDER": value, "OPENAI_API_KEY": "k"})
    llm = build_llm(settings)
    assert type(llm) is cls
    assert llm.name == value


def test_bedrock_gets_the_output_token_limit_from_settings():
    env = {**MIN_ENV, "LLM_PROVIDER": "bedrock", "MAX_OUTPUT_TOKENS": "2048"}
    llm = build_llm(load_settings(env))
    assert isinstance(llm, BedrockProvider)
    assert llm._max_tokens == 2048


def test_build_router_allows_only_the_providers_catalog_as_chat_choices():
    settings = load_settings({**MIN_ENV, "LLM_PROVIDER": "bedrock"})
    # The pool is only used when a call is logged, which models_for never does
    router = build_router(settings, pool=None, now=datetime.now)  # type: ignore[arg-type]
    assert router.models_for("normal_answer", ModelId.CLAUDE_3_HAIKU) == [
        ModelId.CLAUDE_3_HAIKU,
        "a/b:free",
    ]
    assert router.models_for("normal_answer", "gpt-x") == ["a/b:free"]


def test_build_router_gives_each_role_its_own_model():
    # Bedrock sends any id, so the made-up ids of MIN_ENV are kept
    settings = load_settings({**MIN_ENV, "LLM_PROVIDER": "bedrock"})
    router = build_router(settings, pool=None, now=datetime.now)  # type: ignore[arg-type]
    assert router.models_for("guard") == ["g/one:free"]
    assert router.models_for("orchestrate") == ["o/one:free"]
    assert router.models_for("generate_plan") == router.models_for("normal_answer") == ["a/b:free"]


def test_chosen_model_goes_first_for_plan_edits_too():
    settings = load_settings({**MIN_ENV, "LLM_PROVIDER": "bedrock"})
    router = build_router(settings, pool=None, now=datetime.now)  # type: ignore[arg-type]
    assert router.models_for("edit_plan", ModelId.CLAUDE_3_HAIKU) == [
        ModelId.CLAUDE_3_HAIKU,
        "a/b:free",
    ]
    assert router.models_for("orchestrate", ModelId.CLAUDE_3_HAIKU) == ["o/one:free"]
