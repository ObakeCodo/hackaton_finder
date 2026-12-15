interface Props {
  checked: boolean;
  onChange: (checked: boolean) => void;
}

export function OnlineToggle({ checked, onChange }: Props) {
  return (
    <label className="online-toggle">
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      Online events
    </label>
  );
}
