/** Start time in the event's own timezone, e.g. "Wed, 10 Feb 2027, 09:00 EET". */
export function formatStart(event: { start_local: string; timezone_name: string }): string {
  const start = new Date(event.start_local);
  const date = start.toLocaleDateString("en-GB", {
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: event.timezone_name,
  });
  const time = start.toLocaleTimeString("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    timeZone: event.timezone_name,
    timeZoneName: "short",
  });
  return `${date}, ${time}`;
}

export function dayCount(n: number): string {
  return `${n} ${n === 1 ? "day" : "days"}`;
}
