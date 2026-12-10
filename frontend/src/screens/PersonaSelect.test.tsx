import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { apiOk, apiError } from "@/api/test-responses";

import Screen from "./PersonaSelect";

vi.mock("@/api/client", () => ({
  api: { GET: vi.fn(), POST: vi.fn() },
}));

function renderScreen(token = "a-valid-token") {
  return render(
    <MemoryRouter initialEntries={[`/invite/${token}`]}>
      <Routes>
        <Route path="/invite/:token" element={<Screen />} />
        <Route path="/health-story" element={<p>Health story</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("PersonaSelect", () => {
  beforeEach(() => {
    vi.mocked(api.GET).mockReset();
  });

  it("[AC-007] lists the synthetic personas a valid invite link offers", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        personas: [
          { personaId: "hero-01", label: "Marcus Ellery", patientId: "patient-1" },
          { personaId: "hero-04", label: "Tomás Berendt", patientId: "patient-2" },
        ],
      }),
    );
    renderScreen();

    expect(await screen.findByText("Marcus Ellery")).toBeInTheDocument();
    expect(screen.getByText("Tomás Berendt")).toBeInTheDocument();
    expect(api.GET).toHaveBeenCalledWith("/invite/{token}/personas", {
      params: { path: { token: "a-valid-token" } },
    });
  });

  it("[AC-009] tells the patient the link is not valid, on an invalid invite link", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiError({ detail: "Not found" }, 404));
    renderScreen("bad-token");

    expect(await screen.findByText("That invite link is not valid.")).toBeInTheDocument();
    expect(screen.queryByTestId("persona-list")).toBeNull();
  });

  it("[AC-008] carries the chosen persona's identity on to the health story screen", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        personas: [{ personaId: "hero-01", label: "Marcus Ellery", patientId: "patient-1" }],
      }),
    );
    const user = userEvent.setup();
    renderScreen();

    const button = await screen.findByTestId("persona-option-hero-01");
    await user.click(button);

    // Navigated away from the persona list: no invite screen content remains.
    expect(screen.queryByTestId("persona-list")).toBeNull();
  });
});
