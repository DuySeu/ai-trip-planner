export const FEEDBACK_REASONS = ["wrong_info", "off_topic", "missing_details", "unreliable_source", "other"] as const;

export type FeedbackReason = (typeof FEEDBACK_REASONS)[number];

export interface Feedback {
  message_id: string;
  rating: "up" | "down";
  reason: FeedbackReason | null;
  note: string;
}

// Send a rating of an assistant answer. No backend stores feedback yet, so this does nothing;
// replace the body with the API call once the endpoint exists
export async function submitFeedback(feedback: Feedback): Promise<void> {
  void feedback;
}
