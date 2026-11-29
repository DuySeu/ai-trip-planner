import { Check } from "lucide-react";
import { useId, useState } from "react";
import { FEEDBACK_REASONS, type FeedbackReason } from "../api/feedback.ts";
import { useT } from "../i18n/LanguageProvider.tsx";
import { CHECKBOX_CHIP, LABEL, TEXTAREA } from "../styles/recipes.ts";
import { ConfirmDialog } from "./ConfirmDialog.tsx";

interface Props {
  onSubmit: (reason: FeedbackReason, note: string) => void;
  onCancel: () => void;
}

// A modal asking what was wrong with an answer: one common reason, a note only for "Other".
// Mounted on open, so every opening starts empty
export function FeedbackDialog({ onSubmit, onCancel }: Props) {
  const t = useT();
  const [reason, setReason] = useState<FeedbackReason | null>(null);
  const [note, setNote] = useState("");
  const id = useId();

  return (
    <ConfirmDialog
      isOpen
      title={t("feedback.question")}
      confirmLabel={t("feedback.send")}
      confirmVariant="primary"
      isConfirmDisabled={reason === null}
      onConfirm={() => reason && onSubmit(reason, reason === "other" ? note.trim() : "")}
      onCancel={onCancel}
    >
      <fieldset className="flex flex-wrap gap-2">
        <legend className="sr-only">{t("feedback.question")}</legend>
        {FEEDBACK_REASONS.map((value) => (
          <label key={value} className={CHECKBOX_CHIP}>
            <input type="radio" name={`${id}-reason`} className="sr-only" checked={reason === value} onChange={() => setReason(value)} />
            <Check size={16} strokeWidth={1.75} aria-hidden="true" className="hidden group-has-checked:inline" />
            {t(`feedback.reason.${value}`)}
          </label>
        ))}
      </fieldset>
      {reason === "other" && (
        <div className="flex flex-col gap-2">
          <label htmlFor={`${id}-note`} className={LABEL}>
            {t("feedback.note")}
          </label>
          <textarea id={`${id}-note`} className={TEXTAREA} rows={3} value={note} onChange={(event) => setNote(event.target.value)} />
        </div>
      )}
    </ConfirmDialog>
  );
}
