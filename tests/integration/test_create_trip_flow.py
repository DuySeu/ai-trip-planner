from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

import pytest
from psycopg_pool import ConnectionPool

from core.constants import ModelId
from core.exceptions import QuotaExhausted, ResearchFailed
from core.settings import load_settings
from db.repositories.conversations import create_conversation, get_conversation, save_draft
from db.repositories.messages import recent_messages
from db.repositories.users import claim_user
from domain.trip_request import Language
from models.model_router import ModelRouter
from orchestration.events import ChatEvent
from orchestration.orchestrator import ChatDeps, stream_reply
from orchestration.state_manager import prepare_message
from research.places import Place
from tests.fakes import FakeProvider, FakeSearch, FakeSink

MODEL = ModelId.LING_3_2_FLASH
NOW = datetime(2026, 11, 17, 10, 0, tzinfo=UTC)
ENV = {
    "DB_USER": "u",
    "DB_PASSWORD": "p",
    "DB_NAME": "n",
    "OPENROUTER_API_KEY": "k",
    "TAVILY_API_KEY": "k",
    "GUARD_MODEL": MODEL,
    "ORCHESTRATOR_MODEL": MODEL,
    "CHAT_MODEL": MODEL,
    "DAILY_LLM_CEILING_NEW_TRIPS": "10",
    "DAILY_LLM_CEILING_CHAT": "20",
    "DAILY_TAVILY_CEILING": "10",
}
PURPOSES = ("orchestrate", "repair")
HAI_PHONG = Place("Hải Phòng", "Hải Phòng", "VN", 20.86, 106.68)
PARAMS = {"destination_name": "Hải Phòng", "length_days": 3, "origin": "Hà Nội"}


# The classifier's JSON for a message routed to create_trip with these params
def route_to_create_trip(params: dict[str, Any]) -> str:
    step = {"id": "s1", "agent": "create_trip", "task": "plan", "params": params}
    return json.dumps(
        {
            "status": "routed",
            "architecture": "router",
            "steps": [step],
            "aggregation": None,
            "clarification": None,
            "reasoning": "fits",
        }
    )


# The deps, the provider script and the places double of one test
class Rig:
    def __init__(
        self,
        pool: ConnectionPool,
        params: dict[str, Any] | Exception,
        found: Sequence[Place] | Exception = (HAI_PHONG,),
    ) -> None:
        route = params if isinstance(params, Exception) else route_to_create_trip(params)
        self.provider = FakeProvider([route])
        self.sink = FakeSink()
        self.places_calls: list[tuple[str, Language]] = []
        self.steps: list[tuple[str, str | None]] = []
        self.pool = pool

        def places(query: str, language: Language) -> list[Place]:
            self.places_calls.append((query, language))
            if isinstance(found, Exception):
                raise found
            return list(found)

        router = ModelRouter(
            llm=self.provider,
            models={purpose: [MODEL] for purpose in PURPOSES},  # type: ignore[misc]
            sink=self.sink,
            reset_hour_utc=0,
            now=lambda: NOW,
        )
        self.deps = ChatDeps(pool, router, FakeSearch(), load_settings(ENV), lambda: NOW, places)

    # Save the visitor's message and stream the reply to the end; the progress steps are kept
    # in self.steps and left out of the events
    def say(
        self, conversation_id: Any, content: str, default_origin: str | None = None
    ) -> list[ChatEvent]:
        with self.pool.connection() as conn:
            turn = prepare_message(
                conn, conversation_id, content, None, None, default_origin=default_origin
            )
        events = list(stream_reply(turn, self.deps))
        self.steps = [(e.data["step"], e.data["detail"]) for e in events if e.type == "progress"]
        return [e for e in events if e.type != "progress"]


@pytest.fixture
def conversation(db_conn):
    return create_conversation(db_conn, claim_user(db_conn, "Duy").id, None)


def test_create_trip_turn_saves_form_metadata_and_emits_metadata_event(
    db_pool, db_conn, conversation
):
    rig = Rig(db_pool, PARAMS)
    events = rig.say(conversation.id, "tạo plan trip cho tôi")

    expected = {
        "destination": {"name": "Hải Phòng", "country_code": "VN", "lat": 20.86, "lon": 106.68},
        "origin": "Hà Nội",
        "length_days": 3,
    }
    assert [e.type for e in events] == ["metadata", "done"]
    form = {"status": "open", "draft": expected, "trip_id": None}
    assert events[0].data["metadata"] == form
    last = recent_messages(db_conn, conversation.id, 2)[-1]
    assert (last.role, last.intent, last.content) == ("assistant", "create_trip", "")
    assert last.metadata == form
    assert events[0].data["message_id"] == str(last.id)
    assert get_conversation(db_conn, conversation.id).request_draft == expected
    assert [log.purpose for log in rig.sink.logs] == ["orchestrate"]


def test_unknown_destination_leaves_destination_out(db_pool, db_conn, conversation):
    rig = Rig(db_pool, PARAMS, found=[])
    events = rig.say(conversation.id, "plan a trip")
    assert events[0].type == "metadata"
    assert events[0].data["metadata"]["draft"] == {"origin": "Hà Nội", "length_days": 3}


def test_geocoder_failure_leaves_destination_out(db_pool, db_conn, conversation):
    rig = Rig(db_pool, PARAMS, found=ResearchFailed("geocoder down"))
    events = rig.say(conversation.id, "plan a trip")
    assert events[0].type == "metadata"
    assert "destination" not in events[0].data["metadata"]["draft"]


def test_routing_without_params_still_gives_form_from_old_draft(db_pool, db_conn, conversation):
    save_draft(db_conn, conversation.id, {"travelers": 4})
    rig = Rig(db_pool, {})
    events = rig.say(conversation.id, "plan a trip")
    assert [e.type for e in events] == ["metadata", "done"]
    assert events[0].data["metadata"]["draft"] == {"travelers": 4, "origin": "Hà Nội"}
    assert rig.places_calls == []


def test_quota_exhausted_sends_error_and_saves_no_message(db_pool, db_conn, conversation):
    rig = Rig(db_pool, QuotaExhausted(NOW))
    events = rig.say(conversation.id, "plan a trip")
    assert [e.type for e in events] == ["error", "done"]
    assert events[0].data["code"] == "quota_exhausted"
    assert [m.role for m in recent_messages(db_conn, conversation.id, 5)] == ["user"]


def test_vietnamese_message_searches_places_in_vietnamese(db_pool, db_conn, conversation):
    rig = Rig(db_pool, PARAMS)
    rig.say(conversation.id, "tạo plan trip cho tôi")
    assert rig.places_calls == [("Hải Phòng", "vi")]


def test_english_message_searches_places_in_english(db_pool, db_conn, conversation):
    rig = Rig(db_pool, PARAMS)
    rig.say(conversation.id, "plan a trip for me")
    assert rig.places_calls == [("Hải Phòng", "en")]


def test_past_dates_from_params_are_not_kept(db_pool, db_conn, conversation):
    rig = Rig(db_pool, {"start_date": "2026-11-01", "end_date": "2026-11-03", "length_days": 3})
    events = rig.say(conversation.id, "plan a 3 day trip")
    assert events[0].data["metadata"]["draft"] == {"length_days": 3, "origin": "Hà Nội"}


def test_trip_form_metadata_gets_default_origin_but_draft_does_not(db_pool, db_conn, conversation):
    params = {"destination_name": "Hải Phòng", "length_days": 3}
    events = Rig(db_pool, params).say(conversation.id, "tạo plan", default_origin="Đà Nẵng")
    assert events[0].data["metadata"]["draft"]["origin"] == "Đà Nẵng"
    assert "origin" not in get_conversation(db_conn, conversation.id).request_draft
    assert recent_messages(db_conn, conversation.id, 1)[-1].metadata["draft"]["origin"] == (
        "Đà Nẵng"
    )


def test_trip_form_without_any_origin_falls_back_to_hanoi(db_pool, conversation):
    events = Rig(db_pool, {"destination_name": "Hải Phòng"}).say(conversation.id, "tạo plan")
    assert events[0].data["metadata"]["draft"]["origin"] == "Hà Nội"


def test_trip_form_keeps_origin_from_chat_over_default(db_pool, db_conn, conversation):
    params = {"destination_name": "Hải Phòng", "origin": "Huế"}
    events = Rig(db_pool, params).say(conversation.id, "tạo plan từ Huế", default_origin="Đà Nẵng")
    assert events[0].data["metadata"]["draft"]["origin"] == "Huế"
    assert get_conversation(db_conn, conversation.id).request_draft["origin"] == "Huế"


def test_trip_form_keeps_draft_origin_over_default(db_pool, db_conn, conversation):
    save_draft(db_conn, conversation.id, {"origin": "Cần Thơ"})
    events = Rig(db_pool, {"destination_name": "Hải Phòng"}).say(
        conversation.id, "tạo plan", default_origin="Đà Nẵng"
    )
    assert events[0].data["metadata"]["draft"]["origin"] == "Cần Thơ"


def test_create_trip_reports_no_step_after_understanding(db_pool, conversation):
    rig = Rig(db_pool, {"destination_name": "Hải Phòng"})
    rig.say(conversation.id, "Tạo chuyến đi Hải Phòng")
    assert rig.steps == [("understanding_request", None)]
