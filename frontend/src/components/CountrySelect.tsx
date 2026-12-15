import type { Country } from "../api";

interface Props {
  countries: Country[];
  value: string | null;
  onChange: (code: string) => void;
}

export function CountrySelect({ countries, value, onChange }: Props) {
  return (
    <select aria-label="Country of events" value={value ?? ""} onChange={(e) => onChange(e.target.value)}>
      {countries.map((c) => (
        <option key={c.code} value={c.code}>
          {c.name} ({c.count})
        </option>
      ))}
    </select>
  );
}
