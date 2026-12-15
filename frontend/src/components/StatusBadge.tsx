import type { RegistrationStatus } from "../api";
import { dayCount } from "../format";

interface Props {
  status: RegistrationStatus;
  daysToRegister: number | null;
}

export function StatusBadge({ status, daysToRegister }: Props) {
  let label: string;
  if (status === "closing_soon" && daysToRegister !== null) {
    label = `Closing soon · ${dayCount(daysToRegister)}`;
  } else if (status === "open" && daysToRegister !== null) {
    label = `Open · ${dayCount(daysToRegister)} left`;
  } else if (status === "open") {
    label = "Open";
  } else if (status === "closed") {
    label = "Closed";
  } else {
    label = "Unknown";
  }
  return <span className={`badge badge-${status}`}>{label}</span>;
}
