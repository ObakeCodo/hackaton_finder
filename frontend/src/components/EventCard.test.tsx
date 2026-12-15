import { render, screen } from "@testing-library/react";
import { EventCard } from "./EventCard";
import type { EventView } from "../api";

const event: EventView = {
  id: 1,
  title: "Northwind AI Build Weekend",
  url: "https://northwind-ai.devpost.com/",
  sources: ["devpost"],
  start_local: "2027-02-10T09:00:00+02:00",
  timezone_name: "Europe/Bucharest",
  days_until_start: 58,
  format: "in_person",
  venue_text: null,
  city_text: "Bucharest",
  country_code: "RO",
  distance_km: 0,
  registration_status: "open",
  days_to_register: 23,
  prize_text: "€5,000",
};

test("card shows title and links to the official page with noopener", () => {
  render(<EventCard event={event} />);
  expect(screen.getByText("Northwind AI Build Weekend")).toBeInTheDocument();
  const link = screen.getByRole("link", { name: /Register/ });
  expect(link).toHaveAttribute("href", "https://northwind-ai.devpost.com/");
  expect(link).toHaveAttribute("rel", "noopener");
});
