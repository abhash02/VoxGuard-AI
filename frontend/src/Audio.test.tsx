// @vitest-environment jsdom
import { it, expect, vi, afterEach } from "vitest";
import { fireEvent, render, screen, cleanup } from "@testing-library/react";
import { Picker, Tabs } from "./Audio";
import { Rows } from "./Pages";
import { score } from "./api";
afterEach(cleanup);
it("switches input mode", () => {
  const nav = vi.fn();
  render(<Tabs record={false} navigate={nav} />);
  fireEvent.click(screen.getByText("Record live"));
  expect(nav).toHaveBeenCalledWith("record");
});
it("rejects unsupported types and oversized files", () => {
  const pick = vi.fn(),
    fail = vi.fn();
  const view = render(
    <Picker pick={pick} fail={fail} seconds={300} limit={1} />,
  );
  for (const name of ["sound.exe", "sound.mp3"])
    fireEvent.change(view.container.querySelector("input")!, {
      target: { files: [new File(["xx"], name)] },
    });
  expect(fail).toHaveBeenCalledTimes(2);
  expect(pick).not.toHaveBeenCalled();
});
it("shows empty history", () => {
  render(<Rows rows={[]} />);
  expect(screen.getByText(/will appear/)).toBeDefined();
});
it("avoids rounding extreme scores to certainty", () => {
  expect(score(0.99998)).toBe(">0.999");
  expect(score(null)).toBe("—");
});
