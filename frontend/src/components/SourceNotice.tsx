import type { FailedSource } from "../api";

interface Props {
  failed: FailedSource[];
}

export function SourceNotice({ failed }: Props) {
  if (failed.length === 0) return null;
  return (
    <div className="source-notice" role="status">
      {failed.map((f) => (
        <p key={f.source}>
          Could not load {f.source} (last tried {new Date(f.ran_at).toLocaleString()}). Other sources are still shown.
        </p>
      ))}
    </div>
  );
}
