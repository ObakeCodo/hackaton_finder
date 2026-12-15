import type { Scope } from "../api";

const OPTIONS: { value: Scope; label: string }[] = [
  { value: "city", label: "City" },
  { value: "region", label: "Region" },
  { value: "country", label: "Country" },
];

interface Props {
  value: Scope;
  onChange: (scope: Scope) => void;
}

export function ScopeSwitch({ value, onChange }: Props) {
  return (
    <div className="scope-switch" role="group" aria-label="Scope">
      {OPTIONS.map((option) => (
        <button
          key={option.value}
          type="button"
          aria-pressed={value === option.value}
          onClick={() => onChange(option.value)}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
