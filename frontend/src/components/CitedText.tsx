import type { CitedSource } from "../api/api.types.ts";
import { sourceLabel, splitCitations } from "../chat/citations.ts";
import { useT } from "../i18n/LanguageProvider.tsx";

interface Props {
  text: string;
  sources: readonly CitedSource[];
}

const CITE = "font-medium text-primary no-underline hover:underline underline-offset-3";

// An answer with each [n] linked to its source; the list of sources lives in the action bar
export function CitedText({ text, sources }: Props) {
  const t = useT();
  const cite = (source: CitedSource, key: string) => (
    <a
      key={key}
      className={CITE}
      href={source.url}
      target="_blank"
      rel="noopener noreferrer"
      aria-label={t("chat.citeLabel", { n: source.n, label: sourceLabel(source) })}
      title={sourceLabel(source)}
    >
      [{source.n}]
    </a>
  );

  return (
    <p className="whitespace-pre-wrap wrap-anywhere">
      {splitCitations(text, sources).map((part, i) => (part.kind === "text" ? part.text : cite(part.source, `c${i}`)))}
    </p>
  );
}
