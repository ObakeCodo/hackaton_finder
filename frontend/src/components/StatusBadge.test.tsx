import { render, screen } from "@testing-library/react";
import { StatusBadge } from "./StatusBadge";

test("closing soon shows the days left", () => {
  render(<StatusBadge status="closing_soon" daysToRegister={3} />);
  expect(screen.getByText("Closing soon · 3 days")).toBeInTheDocument();
});

test("unknown status never shows a guessed deadline", () => {  // [RF 8]
  render(<StatusBadge status="unknown" daysToRegister={null} />);
  expect(screen.getByText("Unknown")).toBeInTheDocument();
});
