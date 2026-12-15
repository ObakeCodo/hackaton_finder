import { render, screen, fireEvent } from "@testing-library/react";
import { OnlineToggle } from "./OnlineToggle";

test("unticking the online toggle calls onChange(false)", () => {
  const onChange = vi.fn();
  render(<OnlineToggle checked={true} onChange={onChange} />);
  fireEvent.click(screen.getByRole("checkbox", { name: /Online events/ }));
  expect(onChange).toHaveBeenCalledWith(false);
});
