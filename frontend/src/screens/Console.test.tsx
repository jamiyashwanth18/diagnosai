import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { apiOk, apiError } from "@/api/test-responses";

import Screen from "./Console";

vi.mock("@/api/client", () => ({
  api: { GET: vi.fn(), POST: vi.fn(), DELETE: vi.fn() },
}));

function renderScreen() {
  return render(
    <MemoryRouter>
      <Screen />
    </MemoryRouter>,
  );
}

function bundleAndClaims() {
  return [
    new File(["{}"], "hero-08.fhir.json", { type: "application/json" }),
    new File(["{}"], "hero-08-claims.json", { type: "application/json" }),
  ];
}

describe("Console ingest controls", () => {
  beforeEach(() => {
    vi.mocked(api.GET).mockReset();
    vi.mocked(api.POST).mockReset();
  });

  it("[AC-010] runs a persona ingest, polls the job, and shows it stored and retrievable", async () => {
    const jobId = crypto.randomUUID();
    vi.mocked(api.POST).mockResolvedValue(apiOk({ job_id: jobId }, 202));
    vi.mocked(api.GET).mockResolvedValue(apiOk({ status: "completed", step: null }));
    const user = userEvent.setup();
    const [bundle, claims] = bundleAndClaims();
    renderScreen();

    await user.upload(screen.getByTestId("bundle-file-input"), bundle);
    await user.upload(screen.getByTestId("claims-file-input"), claims);
    await user.type(screen.getByTestId("persona-identifier-input"), "hero-08");
    await user.click(screen.getByTestId("run-ingest-btn"));

    await waitFor(() =>
      expect(api.POST).toHaveBeenCalledWith("/ingest", {
        body: { bundle, claims, persona: "hero-08" },
      }),
    );
    await waitFor(() =>
      expect(api.GET).toHaveBeenCalledWith("/ingest/{job_id}", {
        params: { path: { job_id: jobId } },
      }),
    );
    expect(
      await screen.findByText(
        "Ingestion completed. The patient and their resources are stored and retrievable.",
      ),
    ).toBeInTheDocument();
  });

  it("[AC-011] ingests a labeled metrics cohort file without a persona identifier", async () => {
    const jobId = crypto.randomUUID();
    vi.mocked(api.POST).mockResolvedValue(apiOk({ job_id: jobId }, 202));
    vi.mocked(api.GET).mockResolvedValue(apiOk({ status: "completed", step: null }));
    const user = userEvent.setup();
    const [bundle, claims] = bundleAndClaims();
    renderScreen();

    await user.upload(screen.getByTestId("bundle-file-input"), bundle);
    await user.upload(screen.getByTestId("claims-file-input"), claims);
    await user.click(screen.getByTestId("cohort-file-switch"));
    expect(screen.queryByTestId("persona-identifier-input")).not.toBeInTheDocument();
    await user.click(screen.getByTestId("run-ingest-btn"));

    await waitFor(() =>
      expect(api.POST).toHaveBeenCalledWith("/ingest", {
        body: { bundle, claims, persona: null },
      }),
    );
  });

  it("[AC-012] shows the ingestion rejection error and leaves no job running", async () => {
    vi.mocked(api.POST).mockResolvedValue(
      apiError({ detail: "The uploaded bundle is not a valid FHIR R4 bundle." }, 400),
    );
    const user = userEvent.setup();
    const [bundle, claims] = bundleAndClaims();
    renderScreen();

    await user.upload(screen.getByTestId("bundle-file-input"), bundle);
    await user.upload(screen.getByTestId("claims-file-input"), claims);
    await user.type(screen.getByTestId("persona-identifier-input"), "hero-08");
    await user.click(screen.getByTestId("run-ingest-btn"));

    expect(
      await screen.findByText("The uploaded bundle is not a valid FHIR R4 bundle."),
    ).toBeInTheDocument();
    expect(screen.getByText("Ingestion rejected. Nothing was written.")).toBeInTheDocument();
    expect(
      screen.getByText("No partial record was stored. Fix the file and run it again."),
    ).toBeInTheDocument();
    expect(api.GET).not.toHaveBeenCalled();
  });
});

describe("Console patient management", () => {
  beforeEach(() => {
    vi.mocked(api.GET).mockReset();
    vi.mocked(api.POST).mockReset();
    vi.mocked(api.DELETE).mockReset();
  });

  it("[AC-015] shows the ingested patients with persona identifier and label where present", async () => {
    vi.mocked(api.GET).mockImplementation(async (path) => {
      if (path === "/patients") {
        return apiOk({
          patients: [
            { id: "p-1", personaId: "hero-08", label: "Labelled positive" },
            { id: "p-2", personaId: "hero-09", label: null },
          ],
        });
      }
      throw new Error("unexpected call: " + path);
    });
    const user = userEvent.setup();
    renderScreen();

    await user.click(screen.getByRole("button", { name: "Patients" }));

    expect(await screen.findByText("hero-08")).toBeInTheDocument();
    expect(screen.getByText("Labelled positive")).toBeInTheDocument();
    expect(screen.getByText("hero-09")).toBeInTheDocument();
  });

  it("[AC-015] shows the error state when the patient list fails to load", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiError({ detail: "nope" }, 500));
    const user = userEvent.setup();
    renderScreen();

    await user.click(screen.getByRole("button", { name: "Patients" }));

    expect(await screen.findByText("The list did not load.")).toBeInTheDocument();
  });

  it("[AC-016] opens a patient and shows their stored resources and source tags", async () => {
    vi.mocked(api.GET).mockImplementation(async (path) => {
      if (path === "/patients") {
        return apiOk({
          patients: [{ id: "p-1", personaId: "hero-08", label: "Labelled positive" }],
        });
      }
      if (path === "/patients/{patient_id}/timeline") {
        return apiOk({
          timeline: [
            {
              date: "2026-12-01T00:00:00Z",
              source: "record",
              summary: "Encounter stored",
              resourceType: "Encounter",
              resourceId: "r-1",
            },
            {
              date: "2026-12-02T00:00:00Z",
              source: "told",
              summary: "Intake answered",
              question: "Pain?",
              answer: "Yes",
            },
          ],
        });
      }
      throw new Error("unexpected call: " + path);
    });
    const user = userEvent.setup();
    renderScreen();

    await user.click(screen.getByRole("button", { name: "Patients" }));
    await user.click(await screen.findByText("hero-08"));

    expect(await screen.findByText("Encounter")).toBeInTheDocument();
    expect(screen.getByText("record")).toBeInTheDocument();
    expect(screen.queryByText("Intake answered")).not.toBeInTheDocument();
  });

  it("[AC-017] removes a patient so it no longer appears in the list", async () => {
    vi.mocked(api.GET).mockImplementation(async (path) => {
      if (path === "/patients") {
        return apiOk({
          patients: [{ id: "p-1", personaId: "hero-08", label: "Labelled positive" }],
        });
      }
      if (path === "/patients/{patient_id}/timeline") {
        return apiOk({ timeline: [] });
      }
      throw new Error("unexpected call: " + path);
    });
    vi.mocked(api.DELETE).mockResolvedValue(apiOk({ endpoint: "x", status: "ok", detail: "" }));
    const user = userEvent.setup();
    renderScreen();

    await user.click(screen.getByRole("button", { name: "Patients" }));
    await user.click(await screen.findByText("hero-08"));
    await user.click(screen.getByRole("button", { name: /Remove patient$/ }));
    await user.click(screen.getByRole("button", { name: "Remove patient and records" }));

    await waitFor(() =>
      expect(api.DELETE).toHaveBeenCalledWith("/patients/{patient_id}", {
        params: { path: { patient_id: "p-1" } },
      }),
    );
    expect(
      await screen.findByText(
        "hero-08 removed. The patient and their records no longer appear in the worklist or the timeline.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText("hero-08")).not.toBeInTheDocument();
  });

  it("[AC-017] shows an error when removing a patient fails", async () => {
    vi.mocked(api.GET).mockImplementation(async (path) => {
      if (path === "/patients") {
        return apiOk({
          patients: [{ id: "p-1", personaId: "hero-08", label: "Labelled positive" }],
        });
      }
      if (path === "/patients/{patient_id}/timeline") {
        return apiOk({ timeline: [] });
      }
      throw new Error("unexpected call: " + path);
    });
    vi.mocked(api.DELETE).mockResolvedValue(
      apiError(
        { detail: [{ loc: ["path", "patient_id"], msg: "nope", type: "value_error" }] },
        422,
      ),
    );
    const user = userEvent.setup();
    renderScreen();

    await user.click(screen.getByRole("button", { name: "Patients" }));
    await user.click(await screen.findByText("hero-08"));
    await user.click(screen.getByRole("button", { name: /Remove patient$/ }));
    await user.click(screen.getByRole("button", { name: "Remove patient and records" }));

    expect(
      await screen.findByText("The patient could not be removed. Try again."),
    ).toBeInTheDocument();
    expect(screen.getAllByText("hero-08").length).toBeGreaterThan(0);
  });
});

describe("Console cohort metrics panel", () => {
  beforeEach(() => {
    vi.mocked(api.GET).mockReset();
  });

  it("[AC-066] shows lead-time and flag-traceability metrics computed over the cohort", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        cohortId: "metrics-cohort",
        leadTime: { cohortSize: 212, averageLeadTimeDays: 790, medianLeadTimeDays: 780 },
        flagTraceability: { flaggedCount: 88, traceableFlagCount: 80, traceableFlagRate: 0.909 },
      }),
    );
    const user = userEvent.setup();
    renderScreen();

    await user.click(screen.getByRole("button", { name: "Demo" }));

    await waitFor(() => expect(api.GET).toHaveBeenCalledWith("/cohort/metrics"));
    expect(await screen.findByText("212")).toBeInTheDocument();
    expect(screen.getByText("790 days")).toBeInTheDocument();
    expect(screen.getByText("780 days")).toBeInTheDocument();
    expect(screen.getByText("88")).toBeInTheDocument();
    expect(screen.getByText("80")).toBeInTheDocument();
    expect(screen.getByText("91%")).toBeInTheDocument();
  });

  it("[AC-066] shows the error state when the cohort metrics fail to load", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiError({ detail: "nope" }, 500));
    const user = userEvent.setup();
    renderScreen();

    await user.click(screen.getByRole("button", { name: "Demo" }));

    expect(await screen.findByText("Cohort metrics did not load.")).toBeInTheDocument();
  });
});

describe("Console odyssey replay", () => {
  beforeEach(() => {
    vi.mocked(api.GET).mockReset();
    vi.mocked(api.POST).mockReset();
  });

  it("[AC-063] shows the side-by-side replay with the lead time gained for the selected patient", async () => {
    vi.mocked(api.GET).mockImplementation(async (path) => {
      if (path === "/patients") {
        return apiOk({
          patients: [{ id: "p-1", personaId: "hero-01", label: null }],
        });
      }
      if (path === "/patients/{patient_id}/odyssey-replay") {
        return apiOk({
          whatHappened: [
            { date: null, description: "Urgent care visit, back strain", source: "record" },
          ],
          withCopilot: [{ date: null, description: "Flagged High in intake", source: "told" }],
          leadTime: "2 years 7 months",
          connectedFacts: [],
        });
      }
      if (path === "/cohort/metrics") {
        return apiError({ detail: "nope" }, 500);
      }
      throw new Error("unexpected call: " + path);
    });
    const user = userEvent.setup();
    renderScreen();

    await user.click(screen.getByRole("button", { name: "Demo" }));

    expect(await screen.findByText("hero-01")).toBeInTheDocument();
    await waitFor(() =>
      expect(api.GET).toHaveBeenCalledWith("/patients/{patient_id}/odyssey-replay", {
        params: { path: { patient_id: "p-1" } },
      }),
    );
    expect(await screen.findByText("2 years 7 months")).toBeInTheDocument();
    expect(screen.getByText("Urgent care visit, back strain")).toBeInTheDocument();
    expect(screen.getByText("Flagged High in intake")).toBeInTheDocument();
  });

  it("[AC-064] highlights the facts across providers that nobody connected", async () => {
    vi.mocked(api.GET).mockImplementation(async (path) => {
      if (path === "/patients") {
        return apiOk({
          patients: [{ id: "p-1", personaId: "hero-01", label: null }],
        });
      }
      if (path === "/patients/{patient_id}/odyssey-replay") {
        return apiOk({
          whatHappened: [],
          withCopilot: [],
          leadTime: "2 years 7 months",
          connectedFacts: [
            {
              description: "An HLA-B27 result sitting in a 2020 claim",
              provider: "Kalamazoo Urgent Care",
              sourceId: null,
            },
          ],
        });
      }
      if (path === "/cohort/metrics") {
        return apiError({ detail: "nope" }, 500);
      }
      throw new Error("unexpected call: " + path);
    });
    const user = userEvent.setup();
    renderScreen();

    await user.click(screen.getByRole("button", { name: "Demo" }));

    expect(
      await screen.findByText(/An HLA-B27 result sitting in a 2020 claim/),
    ).toBeInTheDocument();
    expect(screen.getByText(/Kalamazoo Urgent Care/)).toBeInTheDocument();
  });

  it("[AC-063] shows the error state when the replay fails to load", async () => {
    vi.mocked(api.GET).mockImplementation(async (path) => {
      if (path === "/patients") {
        return apiOk({
          patients: [{ id: "p-1", personaId: "hero-01", label: null }],
        });
      }
      if (path === "/patients/{patient_id}/odyssey-replay") {
        return apiError({ detail: "nope" }, 404);
      }
      if (path === "/cohort/metrics") {
        return apiError({ detail: "nope" }, 500);
      }
      throw new Error("unexpected call: " + path);
    });
    const user = userEvent.setup();
    renderScreen();

    await user.click(screen.getByRole("button", { name: "Demo" }));

    expect(await screen.findByText("The odyssey replay did not load.")).toBeInTheDocument();
  });

  it("[AC-063] shows the empty state when no patients are loaded to replay", async () => {
    vi.mocked(api.GET).mockImplementation(async (path) => {
      if (path === "/patients") {
        return apiOk({ patients: [] });
      }
      if (path === "/cohort/metrics") {
        return apiError({ detail: "nope" }, 500);
      }
      throw new Error("unexpected call: " + path);
    });
    const user = userEvent.setup();
    renderScreen();

    await user.click(screen.getByRole("button", { name: "Demo" }));

    expect(await screen.findByText("No patients to replay")).toBeInTheDocument();
  });
});
