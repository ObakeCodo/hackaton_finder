import type { EventView } from "../api";
import { formatStart } from "../format";
import { StatusBadge } from "./StatusBadge";

interface Props {
  event: EventView;
  onOpen?: (event: EventView) => void;
}

export function EventCard({ event, onOpen }: Props) {
  const source = event.sources[0] ?? "source";
  return (
    <article className="card">
      <h3>
        {onOpen ? (
          <button type="button" className="card-title" onClick={() => onOpen(event)}>
            {event.title}
          </button>
        ) : (
          event.title
        )}
      </h3>
      <p className="card-when">{formatStart(event)}</p>
      <p className="card-where">
        {event.format === "online" ? "Online" : "In person"}
        {event.city_text ? ` · ${event.city_text}` : ""}
      </p>
      <StatusBadge status={event.registration_status} daysToRegister={event.days_to_register} />
      {event.prize_text && <p className="card-prize">Prize: {event.prize_text}</p>}
      <p className="card-source">Source: {event.sources.join(", ")}</p>
      <a className="card-register" href={event.url} target="_blank" rel="noopener">
        Register on {source}
      </a>
    </article>
  );
}
