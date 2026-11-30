import { CalendarCheck, CalendarDays, MapPin } from "lucide-react";
import { useId } from "react";
import type { BookingChosen, BookingKind } from "../api/api.types.ts";
import { formatDateRange, formatDay, tripDays } from "../format/dates.ts";
import { useLanguage, useT } from "../i18n/LanguageProvider.tsx";
import { CARD, TITLE } from "../styles/recipes.ts";

const META = "flex items-center gap-2 text-sm text-muted-foreground [&>svg]:shrink-0";

interface Props {
  kind: BookingKind;
  chosen: BookingChosen;
}

// A dates card after Search: the place, the route and the dates the search used
export function BookingSummary({ kind, chosen }: Props) {
  const t = useT();
  const { lang } = useLanguage();
  const titleId = useId();
  const dates = chosen.dates;
  const title = chosen.destination ?? t(kind === "hotel" ? "booking.hotelTitle" : "booking.flightTitle");
  let when: string;
  if ("check_in" in dates) {
    const nights = tripDays(dates.check_in, dates.check_out) - 1;
    const count = nights === 1 ? t("booking.nightOne") : t("booking.nights", { count: nights });
    when = `${formatDateRange(dates.check_in, dates.check_out, lang)} · ${count}`;
  } else {
    when = dates.return ? formatDateRange(dates.depart, dates.return, lang) : `${formatDay(dates.depart, lang)} · ${t("booking.oneWay")}`;
  }

  return (
    <section className={`${CARD} flex w-full flex-col gap-3`} aria-labelledby={titleId}>
      <h3 id={titleId} className={TITLE.card}>
        {title}
      </h3>
      <div className="flex flex-col gap-2">
        {kind === "flight" && chosen.origin && chosen.destination && (
          <p className={META}>
            <MapPin size={16} strokeWidth={1.75} aria-hidden="true" />
            {t("chat.tripForm.route", { origin: chosen.origin, destination: chosen.destination })}
          </p>
        )}
        <p className={`${META} tabular-nums`}>
          <CalendarDays size={16} strokeWidth={1.75} aria-hidden="true" />
          {when}
        </p>
      </div>
      <p className="flex items-center gap-2 border-t border-border pt-3 text-sm text-muted-foreground">
        <CalendarCheck size={16} strokeWidth={1.75} aria-hidden="true" />
        {t("booking.searched")}
      </p>
    </section>
  );
}
