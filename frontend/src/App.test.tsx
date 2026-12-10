import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { api } from "@/api/client";
import { apiOk } from "@/api/test-responses";

import App from "./App";

vi.mock("@/api/client", () => ({
  api: { GET: vi.fn(), POST: vi.fn(), use: vi.fn(), eject: vi.fn() },
}));

describe("App", () => {
  it("opens on Clinician sign-in, with no menu around it", () => {
    const { container } = render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    );
    expect(container.firstChild).not.toBeNull();
    // The menu belongs to the screens behind sign-in, so none of its links is here.
    expect(screen.queryByRole("link", { name: "Risk-sorted worklist" })).toBeNull();
  });

  it("[AC-031] a shared case link reaches the case summary screen inside the clinician shell", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        personaId: "hero-03",
        tier: "Moderate",
        reason: null,
        criteria: [],
        topEvidence: [],
        suggestedWorkup: [],
      }),
    );
    render(
      <MemoryRouter initialEntries={["/shared/tok-123"]}>
        <App />
      </MemoryRouter>,
    );

    expect(await screen.findByText("Dana Whitfield, hero-03")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Risk-sorted worklist" })).toBeInTheDocument();
  });
});
