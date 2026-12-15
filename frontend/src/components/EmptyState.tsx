import type { Scope } from "../api";

const LABELS: Record<Scope, string> = {
  city: "your city",
  region: "your region",
  country: "this country",
};

interface Props {
  scope: Scope;
  onWiden: () => void;
  canWiden: boolean;
}

export function EmptyState({ scope, onWiden, canWiden }: Props) {
  return (
    <div className="empty-state">
      <p>No hackathons found in {LABELS[scope]} right now.</p>
      {canWiden && (
        <button type="button" onClick={onWiden}>
          Widen the search
        </button>
      )}
    </div>
  );
}
