import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "./App";
import { PRODUCT_NAME } from "./lib/constants";

vi.mock("./lib/api", () => ({
  default: {
    get: vi.fn().mockResolvedValue({
      data: { status: "ok", product: "CreatorLens AI", env: "test" },
    }),
  },
}));

describe("App shell", () => {
  it("renders product name and tagline", async () => {
    render(<App />);
    expect(screen.getByText(PRODUCT_NAME)).toBeInTheDocument();
    expect(
      screen.getByText("Understand your content. Grow with confidence.")
    ).toBeInTheDocument();
    expect(await screen.findByText(/API connected: CreatorLens AI/)).toBeInTheDocument();
  });
});
