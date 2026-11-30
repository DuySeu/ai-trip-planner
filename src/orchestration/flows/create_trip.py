"""A visitor who wants to plan a trip now gets a form prefilled from the chat.

The orchestrator already read the chat into params, so no LLM call runs here; code finds the
destination's coordinates. The form is one assistant
message (intent ``create_trip``) with empty content whose metadata holds the draft; no text is
streamed."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import TYPE_CHECKING

from pydantic import Field

from core.exceptions import ResearchFailed
from db.repositories import conversations, messages
from domain.discovery import RequestDraft, drop_past_dates, merge_draft
from domain.trip_request import (
    VIETNAMESE_LETTER,
    Destination,
    Language,
    PlaceText,
    today_in_vietnam,
)
from orchestration.events import ChatEvent, metadata_event
from orchestration.flows.discover import DiscoverParams

if TYPE_CHECKING:
    # Imported for annotations only: orchestrator imports this module
    from orchestration.orchestrator import ChatDeps
    from orchestration.state_manager import ChatTurn

logger = logging.getLogger(__name__)


# What the orchestrator read off the chat for a trip form: the discover fields plus the place
class CreateTripParams(DiscoverParams):
    destination_name: PlaceText | None = Field(default=None, description="one city or region")
    language: Language | None = None
    notes: str | None = None


# Save a trip form message and the draft it shows, then emit one metadata event. No yield sits
# before the save: a closed stream stops at a yield, and the form must be saved anyway
def run(turn: ChatTurn, deps: ChatDeps, params: CreateTripParams) -> Iterator[ChatEvent]:
    message = turn.message.content
    with deps.pool.connection() as conn:
        known = conversations.get_conversation(conn, turn.conversation_id).request_draft or {}
    learned = drop_past_dates(
        RequestDraft.model_validate(params.model_dump(exclude={"destination_name"})),
        today_in_vietnam(deps.now()),
    )

    # The model only names the destination; the coordinates come from the place search
    destination: Destination | None = None
    if params.destination_name:
        language: Language = "vi" if VIETNAMESE_LETTER.search(message) else "en"
        try:
            found = deps.places(params.destination_name, language)
        except ResearchFailed as exc:
            logger.warning("create trip place search failed: %s", exc)
            found = []
        if found:
            place = found[0]
            destination = Destination(
                name=place.name, country_code=place.country_code, lat=place.lat, lon=place.lon
            )

    # Merge into the saved draft
    draft = merge_draft(known, learned)
    if destination is not None:
        draft["destination"] = destination.model_dump(mode="json")

    # The form starts from the visitor's current city when nothing named an origin; the saved
    # draft does not get it
    shown = draft if draft.get("origin") else {**draft, "origin": turn.default_origin}
    metadata = {"status": "open", "draft": shown, "trip_id": None}
    with deps.pool.connection() as conn:
        conversations.save_draft(conn, turn.conversation_id, draft)
        form = messages.add_message(
            conn, turn.conversation_id, "assistant", "", "create_trip", metadata
        )
    logger.info(
        "trip form %s: model named %r, place found %s, fields %s",
        form.id,
        params.destination_name,
        f"{destination.name} ({destination.country_code})" if destination else "none",
        ", ".join(sorted(draft)) or "none",
    )
    yield metadata_event(form.id, metadata)
