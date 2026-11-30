import { CalendarCheck } from "lucide-react";
import { type FormEvent, useState } from "react";
import type { BookingMeta, FlightDates, HotelDates } from "../api/api.types.ts";
import { addDays, todayInVietnam, tripDays } from "../format/dates.ts";
import { type MessageKey, useT } from "../i18n/LanguageProvider.tsx";
import { BUTTON, FIELD, FIELD_ERROR, INPUT, LABEL } from "../styles/recipes.ts";
import { BookingSummary } from "./BookingSummary.tsx";

const MAX_NIGHTS = 30;
const PAIR = "grid grid-cols-1 gap-4 sm:grid-cols-2";
const TRACK = "relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors duration-120 ease-standard";
const THUMB = "inline-block size-5 rounded-full bg-card shadow-surface transition-transform duration-120 ease-standard";

type CardMeta = Extract<BookingMeta, { status: "need_dates" | "done" }>;

interface Props {
  messageId: string;
  meta: CardMeta;
  isBusy: boolean;
  // The origin for a card saved before cards carried a prefill; a prefilled card ignores it
  defaultOrigin: string | null;
  // Origin and destination are null unless the visitor edited them, so the server keeps its own
  onSearch(dates: HotelDates | FlightDates, origin: string | null, destination: string | null): void;
}

// The dates a hotel or ticket search waits for, with the place and, for tickets, round trip or one way;
// checked here first so a bad pick never reaches the server
export function BookingDates({ messageId, meta, isBusy, defaultOrigin, onSearch }: Props) {
  const t = useT();
  const prefill = meta.prefill ?? {};
  const isHotel = meta.kind === "hotel";
  const known = prefill.dates;
  const [start, setStart] = useState(known ? ("check_in" in known ? known.check_in : known.depart) : "");
  const [end, setEnd] = useState(known ? ("check_out" in known ? known.check_out : (known.return ?? "")) : "");
  const [isRoundTrip, setIsRoundTrip] = useState(prefill.trip_type !== "one_way");
  // null until the visitor types: the field then shows the prefill (or defaultOrigin as it changes)
  const [origin, setOrigin] = useState<string | null>(null);
  const [destination, setDestination] = useState<string | null>(null);
  const [error, setError] = useState<MessageKey | null>(null);
  const today = todayInVietnam();
  const hasEnd = isHotel || isRoundTrip;
  const id = (name: string) => `booking-${messageId}-${name}`;

  // What is wrong with the picked dates, by the same rules as the server, plus a round trip's return
  const problem = (): MessageKey | null => {
    if (!start || (isHotel && !end)) return "booking.errorRequired";
    if (start < today) return "booking.errorPast";
    if (isHotel && end <= start) return "booking.errorOrder";
    if (isHotel && tripDays(start, end) - 1 > MAX_NIGHTS) return "booking.errorTooLong";
    if (!isHotel && isRoundTrip && !end) return "booking.errorReturnRequired";
    if (!isHotel && isRoundTrip && end < start) return "booking.errorReturn";
    return null;
  };

  // Send the dates and any edited place, or show why they cannot be sent
  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    const found = problem();
    setError(found);
    if (found) return;
    const dates = isHotel ? { check_in: start, check_out: end } : { depart: start, return: isRoundTrip ? end : null };
    const sentOrigin = isHotel ? null : origin?.trim() || null;
    onSearch(dates, sentOrigin, destination?.trim() || null);
  };

  // Switching to one way drops the return date
  const handleToggle = () => {
    if (isRoundTrip) setEnd("");
    setIsRoundTrip(!isRoundTrip);
  };

  if (meta.status === "done") {
    if (meta.chosen) return <BookingSummary kind={meta.kind} chosen={meta.chosen} />;
    // A card closed before cards kept their choices
    return (
      <p className="flex items-center gap-2 text-sm text-muted-foreground">
        <CalendarCheck size={16} strokeWidth={1.75} aria-hidden="true" />
        {t("booking.done")}
      </p>
    );
  }

  return (
    <form className="flex w-full flex-col gap-4 rounded-md border border-border bg-card p-4" noValidate onSubmit={handleSubmit}>
      {!isHotel && (
        <button type="button" role="switch" aria-checked={isRoundTrip} className="flex min-h-11 items-center gap-3 self-start text-sm font-medium" onClick={handleToggle}>
          <span className={`${TRACK} ${isRoundTrip ? "bg-primary" : "border border-input bg-muted"}`} aria-hidden="true">
            <span className={`${THUMB} ${isRoundTrip ? "translate-x-5.5" : "translate-x-0.5"}`} />
          </span>
          {t("booking.roundTrip")}
        </button>
      )}
      <div className={PAIR}>
        {!isHotel && (
          <div className={FIELD}>
            <label className={LABEL} htmlFor={id("origin")}>
              {t("booking.origin")}
            </label>
            <input id={id("origin")} className={INPUT} value={origin ?? prefill.origin ?? defaultOrigin ?? ""} onChange={(event) => setOrigin(event.target.value)} />
          </div>
        )}
        <div className={FIELD}>
          <label className={LABEL} htmlFor={id("destination")}>
            {t(isHotel ? "booking.stayPlace" : "booking.destination")}
          </label>
          <input id={id("destination")} className={INPUT} value={destination ?? prefill.destination ?? ""} onChange={(event) => setDestination(event.target.value)} />
        </div>
      </div>
      <div className={PAIR}>
        <div className={FIELD}>
          <label className={LABEL} htmlFor={id("start")}>
            {t(isHotel ? "booking.checkIn" : "booking.depart")}
          </label>
          <input
            id={id("start")}
            type="date"
            className={`${INPUT} tabular-nums`}
            min={today}
            value={start}
            aria-invalid={error !== null}
            onChange={(event) => setStart(event.target.value)}
          />
        </div>
        {hasEnd && (
          <div className={FIELD}>
            <label className={LABEL} htmlFor={id("end")}>
              {t(isHotel ? "booking.checkOut" : "booking.return")}
            </label>
            <input
              id={id("end")}
              type="date"
              className={`${INPUT} tabular-nums`}
              min={start || today}
              max={isHotel && start ? addDays(start, MAX_NIGHTS) : undefined}
              value={end}
              aria-invalid={error !== null}
              onChange={(event) => setEnd(event.target.value)}
            />
          </div>
        )}
      </div>
      {error && (
        <p className={FIELD_ERROR} role="alert">
          {t(error)}
        </p>
      )}
      <button type="submit" className={`${BUTTON.primary} self-start`} disabled={isBusy}>
        {t("booking.search")}
      </button>
    </form>
  );
}
