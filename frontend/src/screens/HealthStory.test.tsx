import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { apiOk, apiError } from "@/api/test-responses";

import Screen from "./HealthStory";

vi.mock("@/api/client", () => ({
  api: { GET: vi.fn(), POST: vi.fn() },
}));

const FORBIDDEN_TERMS = [
  /risk score/i,
  /risk tier/i,
  /high risk/i,
  /low risk/i,
  /ankylosing spondylitis/i,
  /axial spondyloarthritis/i,
  /axSpA/i,
];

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
  beforeEach(() => {
    vi.mocked(api.GET).mockReset();
    vi.mocked(api.GET).mockResolvedValue(apiOk({ timeline: [], gaps: [] }));
  });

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

  it("[AC-018] shows the merged records and claims as a single timeline ordered by date", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        timeline: [
          { date: "2026-01-10T00:00:00Z", source: "Record", summary: "Primary care visit" },
          {
            date: "2026-06-20T00:00:00Z",
            source: "Insurance claim",
            summary: "Physical therapy, 6 visits",
          },
        ],
        gaps: [],
      }),
    );
    renderScreen({ personaId: "real-persona-9", label: "Ana Souza", patientId: "patient-9" });

    const first = await screen.findByText("Physical therapy, 6 visits");
    const second = await screen.findByText("Primary care visit");
    expect(first.compareDocumentPosition(second) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it("[AC-019] shows each item's date and its source tag of Record, Insurance claim or You told us", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        timeline: [
          { date: "2026-01-10T00:00:00Z", source: "Record", summary: "Primary care visit" },
          {
            date: "2026-06-20T00:00:00Z",
            source: "Insurance claim",
            summary: "Physical therapy, 6 visits",
          },
          {
            date: "2026-08-01T00:00:00Z",
            source: "You told us",
            summary: "Symptom check-in answers",
          },
        ],
        gaps: [],
      }),
    );
    renderScreen({ personaId: "real-persona-9", label: "Ana Souza", patientId: "patient-9" });

    await screen.findByText("Primary care visit");
    expect(screen.getByText("10 Jan 2026")).toBeInTheDocument();
    expect(screen.getByText("20 Jun 2026")).toBeInTheDocument();
    expect(screen.getByText("01 Aug 2026")).toBeInTheDocument();
    expect(screen.getByText("Record")).toBeInTheDocument();
    expect(screen.getByText("Insurance claim")).toBeInTheDocument();
    expect(screen.getAllByText("You told us").length).toBeGreaterThan(0);
  });

  it("[AC-020] visibly indicates a gap in reachable history rather than hiding it", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        timeline: [
          { date: "2026-01-10T00:00:00Z", source: "Record", summary: "Primary care visit" },
        ],
        gaps: [{ start: "2024-01-01T00:00:00Z", end: "2025-12-01T00:00:00Z" }],
      }),
    );
    renderScreen({ personaId: "real-persona-9", label: "Ana Souza", patientId: "patient-9" });

    await screen.findByText("Primary care visit");
    expect(screen.getByText("Gap in your story")).toBeInTheDocument();
    expect(
      screen.getByText("Nothing reachable between 01 Jan 2024 and 01 Dec 2025."),
    ).toBeInTheDocument();
  });

  it("[AC-018] shows a message rather than the timeline when it fails to load", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiError({ detail: "Not found" }, 404));
    renderScreen({ personaId: "real-persona-9", label: "Ana Souza", patientId: "patient-9" });

    expect(
      await screen.findByText("Your timeline did not load. Try again in a moment."),
    ).toBeInTheDocument();
  });

  it("[AC-028] shows the plain-language timeline, patterns worth raising and questions to ask from the visit-prep sheet", async () => {
    const user = userEvent.setup();
    vi.mocked(api.GET).mockImplementation(async (path: string) => {
      if (path === "/patients/{patient_id}/visit-prep") {
        return apiOk({
          timeline: [
            { date: "2026-01-10T00:00:00Z", description: "Six visits for back pain since 2019." },
          ],
          patterns: ["Morning stiffness lasting about 50 minutes, most days."],
          questions: ["Would blood work be a reasonable next step for me?"],
          postWorkupUpdate: null,
        });
      }
      return apiOk({ timeline: [], gaps: [] });
    });
    renderScreen({ personaId: "real-persona-9", label: "Ana Souza", patientId: "patient-9" });

    await screen.findByText("Ana Souza", {}, { timeout: 2000 });
    await user.click(screen.getByRole("button", { name: "Visit prep" }));

    expect(await screen.findByText(/Six visits for back pain since 2019\./)).toBeInTheDocument();
    expect(
      screen.getByText("Morning stiffness lasting about 50 minutes, most days."),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Would blood work be a reasonable next step for me?"),
    ).toBeInTheDocument();
  });

  it("[AC-028] shows a message rather than the visit-prep sheet when it fails to load", async () => {
    const user = userEvent.setup();
    vi.mocked(api.GET).mockImplementation(async (path: string) => {
      if (path === "/patients/{patient_id}/visit-prep") {
        return apiError({ detail: "Not found" }, 404);
      }
      return apiOk({ timeline: [], gaps: [] });
    });
    renderScreen({ personaId: "real-persona-9", label: "Ana Souza", patientId: "patient-9" });

    await screen.findByText("Ana Souza", {}, { timeout: 2000 });
    await user.click(screen.getByRole("button", { name: "Visit prep" }));

    expect(
      await screen.findByText("Your visit-prep sheet did not load. Try again in a moment."),
    ).toBeInTheDocument();
  });

  it("[AC-032] shows the plain, non-alarming post-workup update from the visit-prep sheet", async () => {
    const user = userEvent.setup();
    vi.mocked(api.GET).mockImplementation(async (path: string) => {
      if (path === "/patients/{patient_id}/visit-prep") {
        return apiOk({
          timeline: [
            { date: "2026-01-10T00:00:00Z", description: "Six visits for back pain since 2019." },
          ],
          patterns: ["Morning stiffness lasting about 50 minutes, most days."],
          questions: ["Would blood work be a reasonable next step for me?"],
          postWorkupUpdate:
            "Your inflammation tests came back clear. That question is settled, and nothing here needs an urgent step.",
        });
      }
      return apiOk({ timeline: [], gaps: [] });
    });
    renderScreen({ personaId: "real-persona-9", label: "Ana Souza", patientId: "patient-9" });

    await screen.findByText("Ana Souza", {}, { timeout: 2000 });
    await user.click(screen.getByRole("button", { name: "Visit prep" }));

    expect(await screen.findByText("What your workup settled")).toBeInTheDocument();
    expect(
      screen.getByText(
        "Your inflammation tests came back clear. That question is settled, and nothing here needs an urgent step.",
      ),
    ).toBeInTheDocument();
  });

  it("[AC-032] shows no post-workup update panel when none has been recorded", async () => {
    const user = userEvent.setup();
    vi.mocked(api.GET).mockImplementation(async (path: string) => {
      if (path === "/patients/{patient_id}/visit-prep") {
        return apiOk({
          timeline: [
            { date: "2026-01-10T00:00:00Z", description: "Six visits for back pain since 2019." },
          ],
          patterns: ["Morning stiffness lasting about 50 minutes, most days."],
          questions: ["Would blood work be a reasonable next step for me?"],
          postWorkupUpdate: null,
        });
      }
      return apiOk({ timeline: [], gaps: [] });
    });
    renderScreen({ personaId: "real-persona-9", label: "Ana Souza", patientId: "patient-9" });

    await screen.findByText("Ana Souza", {}, { timeout: 2000 });
    await user.click(screen.getByRole("button", { name: "Visit prep" }));
    await screen.findByText(/Six visits for back pain since 2019\./);

    expect(screen.queryByText("What your workup settled")).toBeNull();
  });

  it("[AC-029] shows no risk score, risk tier or named likely disease on the API-backed visit-prep sheet", async () => {
    const user = userEvent.setup();
    vi.mocked(api.GET).mockImplementation(async (path: string) => {
      if (path === "/patients/{patient_id}/visit-prep") {
        return apiOk({
          timeline: [
            { date: "2026-01-10T00:00:00Z", description: "Six visits for back pain since 2019." },
          ],
          patterns: ["Morning stiffness lasting about 50 minutes, most days."],
          questions: ["Would blood work be a reasonable next step for me?"],
          postWorkupUpdate: "Your inflammation tests came back clear.",
        });
      }
      return apiOk({ timeline: [], gaps: [] });
    });
    renderScreen({ personaId: "real-persona-9", label: "Ana Souza", patientId: "patient-9" });

    await screen.findByText("Ana Souza", {}, { timeout: 2000 });
    await user.click(screen.getByRole("button", { name: "Visit prep" }));
    await screen.findByText(/Six visits for back pain since 2019\./);

    for (const term of FORBIDDEN_TERMS) {
      expect(screen.queryByText(term)).toBeNull();
    }
  });

  it("[AC-027] shows no risk score, risk tier or named likely disease on the merged timeline or visit-prep sheet", async () => {
    const user = userEvent.setup();
    renderScreen({ personaId: "hero-07", label: "Jonah Breslin", patientId: "patient-7" });

    await screen.findByText("Jonah Breslin", {}, { timeout: 2000 });
    for (const term of FORBIDDEN_TERMS) {
      expect(screen.queryByText(term)).toBeNull();
    }

    await user.click(screen.getByRole("button", { name: "Visit prep" }));
    expect(await screen.findByText("What your workup settled")).toBeInTheDocument();
    for (const term of FORBIDDEN_TERMS) {
      expect(screen.queryByText(term)).toBeNull();
    }
    expect(
      screen.getByText(
        /This sheet describes what is already in your records and what you told us\. It/,
      ),
    ).toBeInTheDocument();
  });
});
