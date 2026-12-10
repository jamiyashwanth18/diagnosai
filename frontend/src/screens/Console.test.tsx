import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { apiOk, apiError } from "@/api/test-responses";

import Screen from "./Console";

vi.mock("@/api/client", () => ({
  api: { GET: vi.fn(), POST: vi.fn() },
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
