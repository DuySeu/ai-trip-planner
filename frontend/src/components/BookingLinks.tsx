import { ExternalLink } from "lucide-react";
import type { BookingLink } from "../api/api.types.ts";
import { useT } from "../i18n/LanguageProvider.tsx";

// Links to booking or ticket sites, where the visitor sees the live price for the searched dates
export function BookingLinks({ links }: { links: BookingLink[] }) {
  const t = useT();
  if (links.length === 0) return null;

  return (
    <ul className="flex flex-wrap gap-2">
      {links.map((link) => (
        <li key={link.url}>
          <a
            className="inline-flex min-h-9 items-center gap-1 rounded-sm border border-border px-3 text-sm font-medium text-primary transition duration-120 ease-standard hover:bg-accent active:scale-[0.97]"
            href={link.url}
            target="_blank"
            rel="noopener noreferrer"
          >
            {t("booking.priceOn", { site: link.site })}
            <ExternalLink size={14} strokeWidth={1.75} aria-hidden="true" />
          </a>
        </li>
      ))}
    </ul>
  );
}
