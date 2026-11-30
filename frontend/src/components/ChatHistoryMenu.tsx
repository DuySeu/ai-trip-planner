import { History } from "lucide-react";
import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { useUserConversations } from "../api/conversations.ts";
import { formatDateTime } from "../format/dates.ts";
import { errorKey } from "../i18n/errorKey.ts";
import { useT } from "../i18n/LanguageProvider.tsx";
import { MENU_ITEM, useAnchoredMenu } from "../layout/useAnchoredMenu.ts";
import { useSession } from "../session/session.ts";
import { BUTTON } from "../styles/recipes.ts";

const NOTE = "px-2 py-1.5 text-sm text-muted-foreground";

interface Props {
  activeId: string | null;
  onPick(conversationId: string): void;
}

// A button opening the visitor's conversations, newest first, to reopen one in the trip chat
export function ChatHistoryMenu({ activeId, onPick }: Props) {
  const t = useT();
  const session = useSession();
  // Inside the modal sheet everything outside the dialog is inert, so the menu has to live in it
  const [portalTarget, setPortalTarget] = useState<HTMLElement>(document.body);
  const { isOpen, setIsOpen, position, triggerRef, menuRef } = useAnchoredMenu();
  const conversations = useUserConversations(session?.userId ?? "");

  // Move focus into the menu once it is placed, so its rows come next for the keyboard
  useEffect(() => {
    if (isOpen && position) menuRef.current?.querySelector("button")?.focus();
  }, [isOpen, position, menuRef]);

  return (
    <>
      <button
        ref={triggerRef}
        type="button"
        className={BUTTON.icon}
        aria-label={t("chat.history")}
        aria-expanded={isOpen}
        onClick={(event) => {
          setPortalTarget(event.currentTarget.closest("dialog") ?? document.body);
          setIsOpen((open) => !open);
        }}
      >
        <History size={20} strokeWidth={1.75} aria-hidden="true" />
      </button>
      {isOpen &&
        createPortal(
          <div
            ref={menuRef}
            className={`fixed z-50 flex max-h-[60vh] w-72 origin-top-right animate-pop-in flex-col overflow-y-auto rounded-md border border-border bg-popover p-1 text-popover-foreground shadow-raised ${position ? "" : "invisible"}`}
            style={position ?? undefined}
          >
            {conversations.isPending && <p className={NOTE}>{t("chat.loading")}</p>}
            {conversations.isError && <p className={NOTE}>{t(errorKey(conversations.error))}</p>}
            {conversations.data?.length === 0 && <p className={NOTE}>{t("chat.historyEmpty")}</p>}
            {conversations.data?.map((conversation) => {
              const title = conversation.title ?? t("home.untitledChat");
              return (
                <button
                  key={conversation.id}
                  type="button"
                  className={`${MENU_ITEM} h-auto flex-col items-start gap-0 py-1.5 text-foreground ${conversation.id === activeId ? "bg-accent text-accent-foreground" : ""}`}
                  onClick={() => {
                    setIsOpen(false);
                    triggerRef.current?.focus();
                    onPick(conversation.id);
                  }}
                >
                  <span className="w-full truncate" title={title}>
                    {title}
                  </span>
                  <span className="text-xs font-normal text-muted-foreground tabular-nums">{formatDateTime(conversation.updated_at)}</span>
                </button>
              );
            })}
          </div>,
          portalTarget,
        )}
    </>
  );
}
