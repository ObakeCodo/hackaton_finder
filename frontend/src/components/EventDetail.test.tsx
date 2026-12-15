import { render, screen, fireEvent } from "@testing-library/react";
import { EventDetail } from "./EventDetail";
import type { EventView } from "../api";

const event: EventView = {
  id: 2,
  title: "Harbour Hack",
  url: "https://harbour-hack.devpost.com/",
  sources: ["devpost"],
  start_local: "2027-03-01T00:00:00+00:00",
  timezone_name: "UTC",
  days_until_start: 75,
  format: "online",
  venue_text: null,
  city_text: null,
  country_code: "RO",
  distance_km: null,
  registration_status: "unknown",
  days_to_register: null,
  prize_text: null,
};

test("detail shows the title and a registration link with noopener", () => {
  render(<EventDetail event={event} onClose={() => {}} />);
  expect(screen.getByRole("dialog")).toBeInTheDocument();
  expect(screen.getByText("Harbour Hack")).toBeInTheDocument();
  const link = screen.getByRole("link", { name: /Open registration page/ });
  expect(link).toHaveAttribute("rel", "noopener");
});

test("Escape closes the detail", () => {
  const onClose = vi.fn();
  render(<EventDetail event={event} onClose={onClose} />);
  fireEvent.keyDown(window, { key: "Escape" });
  expect(onClose).toHaveBeenCalled();
});
