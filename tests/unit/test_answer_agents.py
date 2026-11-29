from __future__ import annotations

from datetime import UTC, datetime

from agents.advice_agent import AdviceAgent
from agents.booking_agent import BookingAgent
from agents.normal_answer_agent import NormalAnswerAgent
from core.constants import ModelId
from core.prompts import plan_answer_prompt, travel_advice_prompt, trip_research_answer_prompt
from models.model_router import CallContext, ModelRouter
from tests.fakes import FakeProvider, FakeSink

MODEL = ModelId.LING_3_2_FLASH
PURPOSES = ("normal_answer", "advice", "hotel_options", "flight_options", "repair")
CTX = CallContext()


# A router whose only model answers from the provider; the sink records every call
def make_router(provider: FakeProvider) -> tuple[ModelRouter, FakeSink]:
    sink = FakeSink()
    router = ModelRouter(
        llm=provider,
        models={p: [MODEL] for p in PURPOSES},  # type: ignore[misc]
        sink=sink,
        reset_hour_utc=0,
        now=lambda: datetime(2026, 11, 29, 9, 0, tzinfo=UTC),
    )
    return router, sink


def test_normal_answer_about_plan_uses_plan_answer_prompt():
    provider = FakeProvider(["Day 2 is the lake."])
    router, sink = make_router(provider)
    assert "".join(NormalAnswerAgent(router).about_plan("q", CTX)) == "Day 2 is the lake."
    assert provider.calls[0][1] == plan_answer_prompt
    assert [r.purpose for r in sink.logs] == ["normal_answer"]


def test_normal_answer_general_uses_travel_advice_prompt():
    provider = FakeProvider(["Hello!"])
    router, sink = make_router(provider)
    assert "".join(NormalAnswerAgent(router).general("hi", CTX)) == "Hello!"
    assert provider.calls[0][1] == travel_advice_prompt
    assert [r.purpose for r in sink.logs] == ["normal_answer"]


def test_advice_from_sources_uses_trip_research_answer_prompt():
    provider = FakeProvider(["Bring sunscreen [1]."])
    router, sink = make_router(provider)
    assert "".join(AdviceAgent(router).from_sources("q", CTX)) == "Bring sunscreen [1]."
    assert provider.calls[0][1] == trip_research_answer_prompt
    assert [r.purpose for r in sink.logs] == ["advice"]


def test_booking_hotels_and_flights_log_their_own_purpose():
    provider = FakeProvider(['{"reply": "Two hotels."}', '{"reply": "One flight."}'])
    router, sink = make_router(provider)
    agent = BookingAgent(router)
    assert agent.hotels("q", CTX).reply == "Two hotels."
    assert agent.flights("q", CTX).reply == "One flight."
    assert [r.purpose for r in sink.logs] == ["hotel_options", "flight_options"]
