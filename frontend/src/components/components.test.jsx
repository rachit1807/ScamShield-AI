import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { RiskGauge } from "./RiskGauge";
import { Highlights } from "./Result";
import { Pager } from "./Layout";

afterEach(cleanup);

describe("RiskGauge", () => {
  it("exposes score and verdict together to screen readers", () => {
    render(<RiskGauge score={79} verdict="Dangerous" />);
    expect(screen.getByRole("img", { name: "Risk score 79 out of 100, Dangerous" })).toBeTruthy();
  });
});

describe("Highlights", () => {
  it("keeps emoji offsets and marks the exact flagged words", () => {
    const { container } = render(
      <Highlights
        text="🔒 Send OTP now"
        flags={[{ start: 2, end: 10, key: "credentials", weight: 53 }]}
      />,
    );
    expect(container.querySelector("mark").textContent).toBe("Send OTP");
    expect(container.querySelector("p").textContent).toBe("🔒 Send OTP now");
  });

  it("renders scanned markup as text", () => {
    const { container } = render(<Highlights text="<img src=x>" flags={[]} />);
    expect(container.querySelector("img")).toBeNull();
    expect(screen.getByText("<img src=x>")).toBeTruthy();
  });
});

describe("Pager", () => {
  it("disables unavailable pages", () => {
    render(<Pager offset={0} pageSize={20} total={22} update={() => {}} />);
    expect(screen.getByRole("button", { name: "Previous" }).disabled).toBe(true);
    expect(screen.getByRole("button", { name: "Next" }).disabled).toBe(false);
  });
});
