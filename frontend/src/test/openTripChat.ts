import { screen } from "@testing-library/react";
import type userEvent from "@testing-library/user-event";

// Open the trip chat from its floating button
export async function openTripChat(user: ReturnType<typeof userEvent.setup>): Promise<void> {
  await user.click(await screen.findByRole("button", { name: "Ask about this plan" }));
}
