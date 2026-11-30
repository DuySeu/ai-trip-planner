import type { MessageKey } from "../i18n/LanguageProvider.tsx";

const KNOWN = [
  "checking_message",
  "understanding_request",
  "searching_web",
  "writing_answer",
  "editing_plan",
  "suggesting_destinations",
  "searching_hotels",
  "searching_flights",
  "writing_options",
];

// The message key for a progress step code; a code this build does not know gets the generic label
export function stepKey(step: string): MessageKey {
  return (KNOWN.includes(step) ? `chat.step.${step}` : "chat.step.unknown") as MessageKey;
}
