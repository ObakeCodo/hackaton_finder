import { render, screen, fireEvent } from "@testing-library/react";
import { ScopeSwitch } from "./ScopeSwitch";

test("choosing Country calls onChange with country", () => {
  const onChange = vi.fn();
  render(<ScopeSwitch value="region" onChange={onChange} />);
  fireEvent.click(screen.getByRole("button", { name: "Country" }));
  expect(onChange).toHaveBeenCalledWith("country");
});

test("the Region option is marked pressed when active", () => {
  render(<ScopeSwitch value="region" onChange={() => {}} />);
  expect(screen.getByRole("button", { name: /Region/ })).toHaveAttribute("aria-pressed", "true");
});
