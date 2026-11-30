import { Check, Sparkles } from "lucide-react";
import type { ProgressStep } from "../api/api.types.ts";
import { stepKey } from "../chat/stepKey.ts";
import { useT } from "../i18n/LanguageProvider.tsx";

const ICON = "flex size-7 shrink-0 items-center justify-center rounded-full bg-accent text-accent-foreground";
const DOT = "inline-grid size-4 shrink-0 place-items-center rounded-full border-2 border-primary";

interface Props {
  steps: ProgressStep[];
  // True once the reply's text or card has started
  isAnswering: boolean;
}

// What the reply is doing before its text arrives: the steps so far, the last one running;
// once the text starts, one line that counts them
export function ChatProgress({ steps, isAnswering }: Props) {
  const t = useT();

  if (isAnswering) {
    if (steps.length === 0) return null;
    return (
      <p className="flex items-center gap-2 text-sm text-muted-foreground">
        <Check size={16} strokeWidth={1.75} className="text-primary" aria-hidden="true" />
        {steps.length === 1 ? t("chat.stepsDoneOne") : t("chat.stepsDone", { count: steps.length })}
      </p>
    );
  }

  if (steps.length === 0) {
    return (
      <p className="flex min-h-9 items-center gap-2 text-sm font-medium text-muted-foreground">
        <span className={ICON}>
          <Sparkles size={16} strokeWidth={1.75} aria-hidden="true" className="animate-breathe" />
        </span>
        <span className="animate-breathe">{t("chat.thinking")}</span>
      </p>
    );
  }

  return (
    <div className="flex items-start gap-2">
      <span className={ICON}>
        <Sparkles size={16} strokeWidth={1.75} aria-hidden="true" className="animate-breathe" />
      </span>
      <ol className="flex min-w-0 flex-col gap-1.5 pt-1" aria-live="polite" aria-label={t("chat.stepsLabel")}>
        {steps.map(({ step, detail }, index) => {
          const isCurrent = index === steps.length - 1;
          return (
            <li
              key={index}
              className={`flex items-start gap-2 text-sm ${isCurrent ? "font-medium text-foreground" : "text-muted-foreground"}`}
              aria-current={isCurrent ? "step" : undefined}
            >
              <span className={`${DOT} mt-0.5 ${isCurrent ? "bg-primary animate-breathe" : "bg-primary text-primary-foreground"}`} aria-hidden="true">
                {!isCurrent && <Check size={12} strokeWidth={2.5} />}
              </span>
              <span className={`flex min-w-0 flex-col ${isCurrent ? "animate-breathe" : ""}`}>
                {t(stepKey(step))}
                {detail && <span className="truncate text-xs font-normal text-muted-foreground">{detail}</span>}
              </span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
