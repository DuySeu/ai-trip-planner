"""A hotel or ticket search needs dates: search when they are known, else save a card asking for them.

The card is a ``booking_search`` message with status ``need_dates``; the visitor's chosen dates come
back through ``POST /chat`` with the card's id and skip the orchestrator. Results go out as one
``metadata`` event and are saved in the message's metadata, so they come back on reload."""

from __future__ import annotations

import logging
from collections.abc import Iterator, Mapping
from typing import TYPE_CHECKING, Any

from agents.booking_agent import BookingAgent
from core.exceptions import ResearchFailed
from db.repositories import conversations, messages, research
from db.repositories.research import SourceInput, SourceRow
from domain.booking import BookingDates, BookingKind, dates_errors, dates_from, dates_in_text
from domain.booking_links import flight_links, fold_place, hotel_links
from domain.discovery import RequestDraft, merge_draft
from domain.flights import flight_cards_out
from domain.hotels import hotel_cards_out
from domain.trip_request import today_in_vietnam
from models.model_router import CallContext
from orchestration.events import ChatEvent, metadata_event, token_events
from orchestration.prompt_text import build_prompt, localized, sources_text
from orchestration.state_manager import ChatContext

if TYPE_CHECKING:
    # Imported for annotations only: orchestrator imports this module
    from orchestration.orchestrator import ChatDeps
    from orchestration.state_manager import ChatTurn

logger = logging.getLogger(__name__)

# The card's question, as (English, Vietnamese)
ASK_DATES: dict[BookingKind, tuple[str, str]] = {
    "hotel": ("Which dates do you want to stay?", "Bạn định nhận phòng và trả phòng ngày nào?"),
    "flight": ("When do you want to travel?", "Bạn định đi ngày nào?"),
}
# The search task and the research kind of each search
SEARCH_TASK: dict[BookingKind, Any] = {"hotel": "accommodation", "flight": "transport"}


# Search when the message, the open trip or the draft gives dates that still keep the rules; else
# save a need_dates card and send it in one metadata event. Dates from the message go in the draft
# when it has none. A ticket search always has a known origin: the open trip's, else the draft's,
# else the visitor's current city (or Hà Nội)
def run(
    data: ChatContext,
    turn: ChatTurn,
    deps: ChatDeps,
    call_ctx: CallContext,
    kind: BookingKind,
    query: str,
) -> Iterator[ChatEvent]:
    with deps.pool.connection() as conn:
        draft = conversations.get_conversation(conn, turn.conversation_id).request_draft or {}
    today = today_in_vietnam(deps.now())
    said = dates_in_text(turn.message.content, today)
    dates = dates_from(kind, draft, data.request, said)
    origin = _known_origin(data, turn, draft)
    if dates is None or dates_errors(kind, dates, today):
        yield from _ask_dates(turn, deps, kind, query)
        return
    learned = _learned_dates(kind, dates, draft) if said else {}
    if learned:
        with deps.pool.connection() as conn:
            conversations.save_draft(conn, turn.conversation_id, {**draft, **learned})
    yield from _search(data, turn, deps, call_ctx, kind, query, dates, origin, draft)


# The visitor chose dates on a card (checked and closed by prepare_message): keep the dates (and
# origin) in the draft when it has none, then run the search the card was waiting for
def run_follow_up(
    data: ChatContext, turn: ChatTurn, deps: ChatDeps, call_ctx: CallContext
) -> Iterator[ChatEvent]:
    follow_up = turn.follow_up
    assert follow_up is not None and follow_up.dates is not None
    dates = follow_up.dates
    with deps.pool.connection() as conn:
        card = messages.get_message(conn, follow_up.message_id)
        meta = card.metadata or {}
        draft = conversations.get_conversation(conn, turn.conversation_id).request_draft or {}
        kind: BookingKind = meta["kind"]
        learned = _learned_dates(kind, dates, draft)
        if follow_up.origin and not draft.get("origin"):
            learned["origin"] = follow_up.origin
        if learned:
            conversations.save_draft(conn, turn.conversation_id, {**draft, **learned})
    origin = follow_up.origin or _known_origin(data, turn, draft)
    yield from _search(data, turn, deps, call_ctx, kind, meta["query"], dates, origin, draft)


# Search the booking or ticket sites with the month, ask the model once with the dates, stream the
# reply, then send the cards and the links to booking sites for these dates (each hotel card has
# its own); the message is saved when the stream ends, fails or is closed, with the cards and links
# only when the reply was sent whole
def _search(
    data: ChatContext,
    turn: ChatTurn,
    deps: ChatDeps,
    call_ctx: CallContext,
    kind: BookingKind,
    query: str,
    dates: BookingDates,
    origin: str,
    draft: Mapping[str, Any],
) -> Iterator[ChatEvent]:
    if kind == "hotel":
        assert dates.check_in is not None and dates.check_out is not None
        month = dates.check_in
        when = f"check-in {dates.check_in.isoformat()}, check-out {dates.check_out.isoformat()}"
        shown = dates.model_dump(mode="json", include={"check_in", "check_out"})
    else:
        assert dates.depart is not None
        month = dates.depart
        back = f", return {dates.return_.isoformat()}" if dates.return_ else ""
        when = (
            f"depart {dates.depart.isoformat()}{back}, known origin {origin}; "
            "if the visitor names another origin in this message, use that one"
        )
        shown = dates.model_dump(mode="json", include={"depart", "return_"}, by_alias=True)

    task = SEARCH_TASK[kind]
    country = data.request.destination.country_code if data.request else None
    try:
        hits = deps.search(f"{query} {month:%m/%Y}", task, country)
    except ResearchFailed as exc:
        logger.warning("%s search failed: %s", kind, exc)
        hits = []
    saved: list[SourceRow] = []
    if hits:
        with deps.pool.connection() as conn:
            saved = research.save_sources(
                conn,
                trip_id=turn.trip_id,
                conversation_id=None if turn.trip_id else turn.conversation_id,
                kind=task,
                items=[SourceInput(h.title, h.url, h.content) for h in hits],
            )

    content = build_prompt(
        data, f"{turn.message.content}\n({when})", search_results=sources_text(saved)
    )
    urls = {s.id: s.url for s in saved if s.url}
    # The open trip's or the draft's place and travellers fill the links when the model names none
    known_place = (
        data.request.destination.name
        if data.request
        else str((draft.get("destination") or {}).get("name") or "")
    )
    adults = (
        data.request.travelers
        if data.request
        else int(draft.get("travelers") or (2 if kind == "hotel" else 1))
    )
    links: list[dict[str, str]] = []
    if kind == "hotel":
        hotel = BookingAgent(deps.router).hotels(content, call_ctx)
        reply, written = hotel.reply, len(hotel.cards)
        place = hotel.place.strip() or known_place
        cards = [
            {
                **card,
                "links": hotel_links(", ".join(filter(None, (card["name"], place))), dates, adults),
            }
            for card in hotel_cards_out(hotel.cards, urls)
        ]
        if place:
            links = hotel_links(place, dates, adults)
    else:
        flight = BookingAgent(deps.router).flights(content, call_ctx)
        reply, written = flight.reply, len(flight.cards)
        cards = flight_cards_out(flight.cards, urls)
        # An origin the visitor named in the message beats the known one, so it goes in the draft.
        # The model may echo the known origin in another spelling, so code checks the message
        named = (flight.origin or "").strip()
        is_said = (
            bool(named)
            and fold_place(named) != fold_place(origin)
            and fold_place(named) in fold_place(turn.message.content)
        )
        if is_said:
            with deps.pool.connection() as conn:
                saved_draft = conversations.get_conversation(
                    conn, turn.conversation_id
                ).request_draft
                learned = RequestDraft(origin=named)
                conversations.save_draft(
                    conn, turn.conversation_id, merge_draft(saved_draft or {}, learned)
                )
        destination = (flight.destination or "").strip() or known_place
        if destination:
            links = flight_links(named if is_said else origin, destination, dates, adults)
    logger.info(
        "%s options: %d results, model wrote %d cards, %d kept",
        kind,
        len(hits),
        written,
        len(cards),
    )

    metadata: dict[str, Any] = {
        "kind": kind,
        "status": "results",
        "query": query,
        "dates": shown,
        "cards": [],
        "links": [],
    }
    spoken: list[str] = []
    try:
        for event in token_events(reply):
            spoken.append(event.data["text"])
            yield event
        metadata["cards"] = cards
        metadata["links"] = links
        yield metadata_event(None, metadata)
    finally:
        if spoken:
            with deps.pool.connection() as conn:
                messages.add_message(
                    conn,
                    turn.conversation_id,
                    "assistant",
                    "".join(spoken),
                    "booking_search",
                    metadata,
                )


# The origin of a ticket search when the visitor names none: the open trip's, the draft's, else
# the visitor's current city; the last one is never written to the draft
def _known_origin(data: ChatContext, turn: ChatTurn, draft: Mapping[str, Any]) -> str:
    if data.request is not None:
        return data.request.origin
    return str(draft.get("origin") or turn.default_origin)


# The dates to keep in the draft: none when it already has a start date
def _learned_dates(
    kind: BookingKind, dates: BookingDates, draft: Mapping[str, Any]
) -> dict[str, Any]:
    start, end = (
        (dates.check_in, dates.check_out) if kind == "hotel" else (dates.depart, dates.return_)
    )
    if draft.get("start_date") or start is None:
        return {}
    learned = {"start_date": start.isoformat()}
    if end is not None:
        learned["end_date"] = end.isoformat()
    return learned


# Save the card asking for dates, then send its question and the card with its id
def _ask_dates(
    turn: ChatTurn, deps: ChatDeps, kind: BookingKind, query: str
) -> Iterator[ChatEvent]:
    metadata = {"kind": kind, "status": "need_dates", "query": query}
    text = localized(turn.message.content, ASK_DATES[kind])
    with deps.pool.connection() as conn:
        card = messages.add_message(
            conn, turn.conversation_id, "assistant", text, "booking_search", metadata
        )
    logger.info("booking search %s: no dates yet, card %s", kind, card.id)
    yield from token_events(text)
    yield metadata_event(card.id, metadata)
