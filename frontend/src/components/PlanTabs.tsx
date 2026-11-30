import type { KeyboardEvent } from "react";
import { useT } from "../i18n/LanguageProvider.tsx";
import { PLAN_TABS, type PlanTab } from "./planTab.ts";

const TAB = "inline-flex min-h-11 shrink-0 cursor-pointer items-center gap-2 border-b-2 px-4 font-medium whitespace-nowrap";

interface Props {
  active: PlanTab;
  hasWarnings: boolean;
  onChange(tab: PlanTab): void;
}

// The plan's section tabs; arrow keys, Home and End move between them
export function PlanTabs({ active, hasWarnings, onChange }: Props) {
  const t = useT();

  // Pick the tab a key points at, then focus it
  const handleKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const index = PLAN_TABS.indexOf(active);
    const last = PLAN_TABS.length - 1;
    const next = { ArrowLeft: index === 0 ? last : index - 1, ArrowRight: index === last ? 0 : index + 1, Home: 0, End: last }[event.key];
    const tab = next === undefined ? undefined : PLAN_TABS[next];
    if (tab === undefined) return;
    event.preventDefault();
    onChange(tab);
    document.getElementById(`plan-tab-${tab}`)?.focus();
  };

  return (
    <div role="tablist" aria-label={t("plan.tabs.label")} className="flex overflow-x-auto border-b border-border" onKeyDown={handleKeyDown}>
      {PLAN_TABS.map((tab) => {
        const isActive = tab === active;
        return (
          <button
            key={tab}
            type="button"
            role="tab"
            id={`plan-tab-${tab}`}
            aria-controls={isActive ? `plan-panel-${tab}` : undefined}
            aria-selected={isActive}
            tabIndex={isActive ? 0 : -1}
            className={`${TAB} ${isActive ? "border-primary text-primary" : "border-transparent text-muted-foreground hover:text-foreground"}`}
            onClick={() => onChange(tab)}
          >
            {t(`plan.tabs.${tab}`)}
            {tab === "overview" && hasWarnings && (
              <>
                <span className="size-2 rounded-full bg-warning" aria-hidden="true" />
                <span className="sr-only">{t("plan.tabs.hasWarnings")}</span>
              </>
            )}
          </button>
        );
      })}
    </div>
  );
}
