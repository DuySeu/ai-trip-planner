"""Links to booking and ticket sites, filled with the place, the dates and the travellers.

The sites show their live price for these dates, so the links are where the visitor checks the
real price; the cards' prices stay a guide from search results. Code builds every url."""

from __future__ import annotations

import unicodedata
from urllib.parse import quote, urlencode

from domain.booking import BookingDates

# Airport codes of places in Vietnam, keyed by folded name, for sites that need a code
# ponytail: Vietnam only; a place abroad gets Google Flights alone, add codes when asked
AIRPORTS: dict[str, str] = {
    "ha noi": "HAN",
    "hanoi": "HAN",
    "ho chi minh": "SGN",
    "hcm": "SGN",
    "tphcm": "SGN",
    "tp.hcm": "SGN",
    "sai gon": "SGN",
    "saigon": "SGN",
    "da nang": "DAD",
    "danang": "DAD",
    "hoi an": "DAD",
    "nha trang": "CXR",
    "cam ranh": "CXR",
    "phu quoc": "PQC",
    "da lat": "DLI",
    "dalat": "DLI",
    "hue": "HUI",
    "hai phong": "HPH",
    "quy nhon": "UIH",
    "con dao": "VCS",
    "vinh": "VII",
    "buon ma thuot": "BMV",
    "pleiku": "PXU",
    "dong hoi": "VDH",
    "quang binh": "VDH",
    "chu lai": "VCL",
    "tuy hoa": "TBB",
    "can tho": "VCA",
    "rach gia": "VKG",
    "ca mau": "CAH",
    "dien bien": "DIN",
    "thanh hoa": "THD",
    "ha long": "VDO",
    "van don": "VDO",
    "quang ninh": "VDO",
}


# Text for matching place names: no accents (đ as d), lower case, single spaces
def fold_place(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text.replace("đ", "d").replace("Đ", "D"))
    return " ".join("".join(c for c in plain if not unicodedata.combining(c)).casefold().split())


# Booking.com and Agoda searches for a hotel or a place, with the stay and the guests (two a room)
def hotel_links(search: str, dates: BookingDates, adults: int) -> list[dict[str, str]]:
    assert dates.check_in is not None and dates.check_out is not None
    check_in, check_out = dates.check_in.isoformat(), dates.check_out.isoformat()
    rooms = (adults + 1) // 2
    booking = {
        "ss": search,
        "checkin": check_in,
        "checkout": check_out,
        "group_adults": adults,
        "no_rooms": rooms,
        "group_children": 0,
        "selected_currency": "VND",
    }
    agoda = {
        "textToSearch": search,
        "checkIn": check_in,
        "checkOut": check_out,
        "los": (dates.check_out - dates.check_in).days,
        "rooms": rooms,
        "adults": adults,
        "children": 0,
    }
    return [
        {
            "site": "Booking.com",
            "url": f"https://www.booking.com/searchresults.html?{_query(booking)}",
        },
        {"site": "Agoda", "url": f"https://www.agoda.com/search?{_query(agoda)}"},
    ]


# Google Flights for the route and dates; Skyscanner too when both places have a known airport
def flight_links(
    origin: str, destination: str, dates: BookingDates, adults: int
) -> list[dict[str, str]]:
    assert dates.depart is not None
    back = f" through {dates.return_.isoformat()}" if dates.return_ else " oneway"
    ask = f"Flights to {destination} from {origin} on {dates.depart.isoformat()}{back}"
    links = [
        {
            "site": "Google Flights",
            "url": f"https://www.google.com/travel/flights?{_query({'q': ask, 'curr': 'VND'})}",
        }
    ]
    codes = [_airport(origin), _airport(destination)]
    if codes[0] and codes[1] and codes[0] != codes[1]:
        days = "/".join(f"{d:%y%m%d}" for d in (dates.depart, dates.return_) if d is not None)
        path = f"{codes[0].lower()}/{codes[1].lower()}/{days}/"
        links.append(
            {
                "site": "Skyscanner",
                "url": f"https://www.skyscanner.com.vn/transport/flights/{path}?adultsv2={adults}",
            }
        )
    return links


# A query string with spaces as %20, which every site above reads
def _query(params: dict[str, object]) -> str:
    return urlencode(params, quote_via=quote)


# The airport code of a place name such as "TP. Hồ Chí Minh, Việt Nam"; None when unknown
def _airport(place: str) -> str | None:
    name = fold_place(place.split(",")[0])
    for prefix in ("thanh pho ", "tp. ", "tp "):
        name = name.removeprefix(prefix)
    return AIRPORTS.get(name)
