import { Check, Copy, ExternalLink, Link, ThumbsDown, ThumbsUp } from "lucide-react";
import { useEffect, useId, useState } from "react";
import type { Message } from "../api/api.types.ts";
import { type FeedbackReason, submitFeedback } from "../api/feedback.ts";
import { copyText, hostname, sourceLabel, sourcesOf } from "../chat/citations.ts";
import { useT } from "../i18n/LanguageProvider.tsx";
import { BUTTON } from "../styles/recipes.ts";
import { FeedbackDialog } from "./FeedbackDialog.tsx";

interface Props {
  message: Message;
}

type Rating = "up" | "down" | null;

const COPIED_MS = 1500;
const ICON = { size: 20, strokeWidth: 1.75, "aria-hidden": true } as const;
const PRESSED = "aria-pressed:text-primary";

// Copy, rate and list the sources of one saved assistant answer
export function MessageActions({ message }: Props) {
  const t = useT();
  const [isCopied, setIsCopied] = useState(false);
  const [rating, setRating] = useState<Rating>(null);
  const [form, setForm] = useState<"closed" | "open" | "sent">("closed");
  const [isSourcesOpen, setIsSourcesOpen] = useState(false);
  const listId = useId();

  const sources = sourcesOf(message);
  const sourcesLabel = t("actions.sources", { count: sources.length });

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(copyText(message.content, sources, t("chat.sourcesLine")));
      setIsCopied(true);
    } catch {
      // No clipboard access (permission, insecure page): the button simply stays as it was
    }
  };

  const handleLike = () => {
    const next = rating === "up" ? null : "up";
    setRating(next);
    setForm("closed");
    if (next) void submitFeedback({ message_id: message.id, rating: "up", reason: null, note: "" });
  };

  const handleDislike = () => {
    const next = rating === "down" ? null : "down";
    setRating(next);
    setForm(next ? "open" : "closed");
  };

  const handleSend = (reason: FeedbackReason, note: string) => {
    void submitFeedback({ message_id: message.id, rating: "down", reason, note });
    setForm("sent");
  };

  useEffect(() => {
    if (!isCopied) return;
    const timer = setTimeout(() => setIsCopied(false), COPIED_MS);
    return () => clearTimeout(timer);
  }, [isCopied]);

  return (
    <div className="-mt-1 flex flex-col gap-2">
      <div role="toolbar" aria-label={t("actions.label")} className="-ml-2 flex flex-wrap items-center gap-1">
        <button type="button" className={BUTTON.icon} aria-label={t(isCopied ? "actions.copied" : "actions.copy")} title={t(isCopied ? "actions.copied" : "actions.copy")} onClick={() => void handleCopy()}>
          {isCopied ? <Check {...ICON} /> : <Copy {...ICON} />}
        </button>
        <button type="button" className={`${BUTTON.icon} ${PRESSED}`} aria-label={t("actions.like")} title={t("actions.like")} aria-pressed={rating === "up"} onClick={handleLike}>
          <ThumbsUp {...ICON} />
        </button>
        <button type="button" className={`${BUTTON.icon} ${PRESSED}`} aria-label={t("actions.dislike")} title={t("actions.dislike")} aria-pressed={rating === "down"} onClick={handleDislike}>
          <ThumbsDown {...ICON} />
        </button>
        {sources.length > 0 && (
          <button type="button" className={BUTTON.ghost} aria-expanded={isSourcesOpen} aria-controls={listId} onClick={() => setIsSourcesOpen((open) => !open)}>
            <Link {...ICON} />
            {sourcesLabel}
          </button>
        )}
      </div>

      {isSourcesOpen && (
        <ul id={listId} aria-label={sourcesLabel} className="flex flex-col gap-2 text-sm">
          {sources.map((source) => (
            <li key={source.n} className="flex flex-wrap items-baseline gap-x-2">
              <span className="text-muted-foreground tabular-nums">[{source.n}]</span>
              <a className="inline-flex min-w-0 items-center gap-1 font-medium text-primary underline underline-offset-3 wrap-anywhere" href={source.url} target="_blank" rel="noopener noreferrer">
                {sourceLabel(source)}
                <ExternalLink size={16} strokeWidth={1.75} aria-hidden="true" className="shrink-0" />
              </a>
              {source.title?.trim() && <span className="text-muted-foreground">{hostname(source.url)}</span>}
            </li>
          ))}
        </ul>
      )}

      {form === "open" && <FeedbackDialog onSubmit={handleSend} onCancel={handleDislike} />}
      {form === "sent" && (
        <p className="text-sm text-muted-foreground" role="status">
          {t("feedback.thanks")}
        </p>
      )}
    </div>
  );
}
