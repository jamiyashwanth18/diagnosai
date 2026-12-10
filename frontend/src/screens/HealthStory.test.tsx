import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it } from "vitest";

import Screen from "./HealthStory";

function renderScreen(state?: unknown) {
  return render(
    <MemoryRouter initialEntries={[{ pathname: "/health-story", state }]}>
      <Routes>
        <Route path="/health-story" element={<Screen />} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("HealthStory", () => {
  it("[AC-008] enters directly into the picked persona's experience, with no other persona shown", async () => {
    renderScreen({ personaId: "hero-01", label: "Marcus Ellery", patientId: "patient-1" });

    expect(await screen.findByText("Marcus Ellery", {}, { timeout: 2000 })).toBeInTheDocument();
    expect(screen.queryByText("Choose a demo persona")).toBeNull();
    expect(screen.queryByText("Tomás Berendt")).toBeNull();
    expect(screen.queryByText("Renée Okafor")).toBeNull();
  });

  it("[AC-008] shows only the picked persona's own data when it is not one of the demo mock personas", async () => {
    renderScreen({ personaId: "real-persona-9", label: "Ana Souza", patientId: "patient-9" });

    expect(await screen.findByText("Ana Souza", {}, { timeout: 2000 })).toBeInTheDocument();
    expect(screen.queryByText("Marcus Ellery")).toBeNull();
    expect(screen.queryByText("Tomás Berendt")).toBeNull();
    expect(screen.queryByText("Renée Okafor")).toBeNull();
    expect(screen.queryByText("Jonah Breslin")).toBeNull();
  });

  it("without a picked persona, still offers the demo persona chooser", async () => {
    renderScreen();

    expect(await screen.findByText("Choose a demo persona")).toBeInTheDocument();
  });
});
