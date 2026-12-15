import { useEffect } from "react";
import type { EventView } from "../api";
import { formatStart } from "../format";
import { StatusBadge } from "./StatusBadge";

interface Props {
  event: EventView;
  onClose: () => void;
}

export function EventDetail({ event, onClose }: Props) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="overlay" onClick={onClose}>
      <div
        className="dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="event-detail-title"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 id="event-detail-title">{event.title}</h2>
        <dl>
          <dt>Starts</dt>
          <dd>{formatStart(event)}</dd>
          <dt>Format</dt>
          <dd>{event.format === "online" ? "Online" : "In person"}</dd>
          <dt>City</dt>
          <dd>{event.city_text ?? event.country_code ?? "Not listed"}</dd>
          <dt>Registration</dt>
          <dd>
            <StatusBadge status={event.registration_status} daysToRegister={event.days_to_register} />
          </dd>
          <dt>Sources</dt>
          <dd>{event.sources.join(", ")}</dd>
        </dl>
        <div className="dialog-actions">
          <a href={event.url} target="_blank" rel="noopener">
            Open registration page
          </a>
          <button type="button" onClick={onClose}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
