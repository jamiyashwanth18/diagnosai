import { render, screen, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { apiOk, apiError } from "@/api/test-responses";

import Screen from "./CaseSummary";

vi.mock("@/api/client", () => ({
  api: { GET: vi.fn(), POST: vi.fn() },
}));

function renderScreen() {
  return render(
    <MemoryRouter initialEntries={["/case-summary"]}>
      <Routes>
        <Route path="/case-summary" element={<Screen />} />
        <Route
          path="/health-story"
          element={<div data-testid="health-story-landing">On the timeline</div>}
        />
      </Routes>
    </MemoryRouter>,
  );
}

function renderSharedScreen(token: string) {
  return render(
    <MemoryRouter initialEntries={[`/shared/${token}`]}>
      <Routes>
        <Route path="/shared/:token" element={<Screen />} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("CaseSummary", () => {
  beforeEach(() => {
    vi.mocked(api.GET).mockReset();
  });

  it("[AC-021] clicking an evidence item shows the matching item's date and source", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiOk({} as never));
    renderScreen();

    const user = userEvent.setup();
    await user.click(screen.getAllByText("HLA-B27 positive")[0]);

    expect(
      screen.getAllByText("Observation obs-4411, 14 Mar 2021, source: Record")[0],
    ).toBeInTheDocument();
  });

  it("[AC-021] opening in the timeline takes the clinician to the matching case's timeline", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        id: "obs-4411",
        patientId: "hero-01",
        resourceType: "Observation",
        source: "Record",
        data: {},
        createdAt: "2021-03-14T00:00:00Z",
      }),
    );
    renderScreen();

    const user = userEvent.setup();
    await user.click(screen.getAllByText("HLA-B27 positive")[0]);
    await screen.findAllByText("Open in the timeline");
    await user.click(screen.getAllByText("Open in the timeline")[0]);

    expect(await screen.findByTestId("health-story-landing")).toBeInTheDocument();
  });

  it("[AC-022] shows a loading state while the source record is fetched", async () => {
    let resolve: (value: unknown) => void = () => {};
    vi.mocked(api.GET).mockReturnValue(
      new Promise((res) => {
        resolve = res;
      }) as never,
    );
    renderScreen();

    const user = userEvent.setup();
    await user.click(screen.getAllByText("HLA-B27 positive")[0]);

    expect(screen.getAllByText("Loading the source record…")[0]).toBeInTheDocument();
    await act(async () => {
      resolve(apiOk({}));
    });
  });

  it("[AC-022] shows an error message when the source record fails to load", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiError({ detail: "Not found" }, 404));
    renderScreen();

    const user = userEvent.setup();
    await user.click(screen.getAllByText("HLA-B27 positive")[0]);

    expect(
      (await screen.findAllByText("Could not load the source record. Try again."))[0],
    ).toBeInTheDocument();
  });

  it("[AC-022] shows the underlying source record detail fetched from the resource endpoint", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        id: "obs-4411",
        patientId: "hero-01",
        resourceType: "Observation",
        source: "Record",
        data: {},
        createdAt: "2021-03-14T00:00:00Z",
      }),
    );
    renderScreen();

    const user = userEvent.setup();
    await user.click(screen.getAllByText("HLA-B27 positive")[0]);

    expect((await screen.findAllByText("Observation, obs-4411"))[0]).toBeInTheDocument();
    expect(api.GET).toHaveBeenCalledWith("/patients/{patient_id}/resources/{resource_id}", {
      params: { path: { patient_id: "hero-01", resource_id: "obs-4411" } },
    });
  });

  it("[AC-033] shows the tier the rules-plus-model engine produced for the scored patient", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        tier: "Moderate",
        reason: null,
        criteria: [],
        topEvidence: [],
        suggestedWorkup: [],
      }),
    );
    renderScreen();

    expect(await screen.findByText("Moderate")).toBeInTheDocument();
    expect(api.GET).toHaveBeenCalledWith("/patients/{patient_id}/case-summary", {
      params: { path: { patient_id: "hero-01" } },
    });
  });

  it("[AC-033] shows an error message when the risk tier fails to load", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiError({ detail: "Not found" }, 404));
    renderScreen();

    expect(
      (await screen.findAllByText("Could not load the risk tier. Try again."))[0],
    ).toBeInTheDocument();
  });

  it("[AC-041] shows 'Insufficient history', never 'Low', for the insufficient-history persona", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiOk({} as never));
    renderScreen();

    const user = userEvent.setup();
    await user.click(screen.getByLabelText("Next case in the worklist"));
    await user.click(screen.getByLabelText("Next case in the worklist"));

    expect(await screen.findByText("Owen Marsh, hero-05")).toBeInTheDocument();
    expect(await screen.findByText("Insufficient history")).toBeInTheDocument();
    expect(screen.queryByText("Low")).not.toBeInTheDocument();
  });

  it("[AC-042] shows a clear 'what we need' list of the missing data for an Insufficient history result", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiOk({} as never));
    renderScreen();

    const user = userEvent.setup();
    await user.click(screen.getByLabelText("Next case in the worklist"));
    await user.click(screen.getByLabelText("Next case in the worklist"));

    expect(await screen.findByText("What we need")).toBeInTheDocument();
    expect(
      await screen.findByText(
        "Symptom intake answers. Two of nine questions are answered, stiffness and night pain are both blank.",
      ),
    ).toBeInTheDocument();
    expect(
      await screen.findByText("Any sacroiliac or lumbar imaging report. None is reachable."),
    ).toBeInTheDocument();
    expect(
      await screen.findByText("HLA-B27. Never ordered by the current provider."),
    ).toBeInTheDocument();
    expect(
      await screen.findByText("Claims before Jun 2026 from the prior payer, Meridian Health Plan."),
    ).toBeInTheDocument();
  });

  it("[AC-035] lists the ASAS/SPARTAN criteria that are met and missing", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        tier: "High",
        reason: null,
        criteria: [
          { criterion: "Fictional ASAS criterion one", met: true },
          { criterion: "Fictional ASAS criterion two", met: false },
        ],
        topEvidence: [],
        suggestedWorkup: [],
      }),
    );
    renderScreen();

    const user = userEvent.setup();
    await user.click(await screen.findByText("ASAS / SPARTAN"));

    expect(await screen.findByText("Fictional ASAS criterion one")).toBeInTheDocument();
    expect(await screen.findByText("Fictional ASAS criterion two")).toBeInTheDocument();
    const rows = (await screen.findAllByRole("row")).map((row) => row.textContent);
    expect(
      rows.some((text) => text?.includes("Fictional ASAS criterion one") && text?.includes("Met")),
    ).toBe(true);
    expect(
      rows.some(
        (text) => text?.includes("Fictional ASAS criterion two") && text?.includes("Missing"),
      ),
    ).toBe(true);
  });

  it("[AC-043] recording a negative workup outcome calls the endpoint and lowers the tier", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({ tier: "High", reason: null, criteria: [], topEvidence: [], suggestedWorkup: [] }),
    );
    vi.mocked(api.POST).mockResolvedValue(apiOk({ tierLowered: true }));
    renderScreen();

    const user = userEvent.setup();
    await user.click(await screen.findByText("Decision and outcome"));
    await user.click(await screen.findByText("Record workup outcome"));
    await user.click(await screen.findByText("Review and record"));
    await user.click(await screen.findByText("Record outcome"));

    expect(api.POST).toHaveBeenCalledWith("/patients/{patient_id}/workup-outcome", {
      params: { path: { patient_id: "hero-01" } },
      body: { hlaB27: "Negative", crp: "Negative, within range", mri: "Negative" },
    });
    expect(await screen.findByText("Tier lowered to Low")).toBeInTheDocument();
  });

  it("[AC-044] shows the non-alarming ruled-out visit-prep message once the outcome is captured", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({ tier: "High", reason: null, criteria: [], topEvidence: [], suggestedWorkup: [] }),
    );
    vi.mocked(api.POST).mockResolvedValue(apiOk({ tierLowered: true }));
    renderScreen();

    const user = userEvent.setup();
    await user.click(await screen.findByText("Decision and outcome"));
    await user.click(await screen.findByText("Record workup outcome"));
    await user.click(await screen.findByText("Review and record"));
    await user.click(await screen.findByText("Record outcome"));

    expect(
      await screen.findByText(
        "The patient's visit-prep update now reads: your tests for inflammation and the HLA-B27 marker came back clear, and the scan of your lower back joints showed no inflammation. Nothing in this round points to a long-term inflammatory cause.",
      ),
    ).toBeInTheDocument();
  });

  it("[AC-036] shows separate evidence-for and evidence-against lists from the scoring pipeline", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiOk({} as never));
    vi.mocked(api.POST).mockResolvedValue(
      apiOk({
        triggered: true,
        tier: "High",
        criteria: [],
        evidenceFor: [{ description: "Elevated CRP on this round", sourceId: "obs-900" }],
        evidenceAgainst: [{ description: "No peripheral arthritis recorded", sourceId: "enc-901" }],
        conflictingLabels: [],
      }),
    );
    renderScreen();

    expect(await screen.findByText("Elevated CRP on this round")).toBeInTheDocument();
    expect(await screen.findByText("No peripheral arthritis recorded")).toBeInTheDocument();
    const forFrame = (await screen.findByText("Evidence for the flag")).closest("div");
    const againstFrame = (await screen.findByText("Evidence against")).closest("div");
    expect(forFrame).not.toBe(againstFrame);
  });

  it("[AC-037] names the conflicting label with why it may not fully explain the findings", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiOk({} as never));
    vi.mocked(api.POST).mockResolvedValue(
      apiOk({
        triggered: true,
        tier: "Moderate",
        criteria: [],
        evidenceFor: [],
        evidenceAgainst: [],
        conflictingLabels: [
          {
            label: "Fibromyalgia",
            explanation: "Fibromyalgia does not explain the sacroiliac oedema seen on imaging.",
            sourceId: "doc-900",
          },
        ],
      }),
    );
    renderScreen();

    expect(await screen.findByText("Conflicting labels")).toBeInTheDocument();
    expect(
      await screen.findByText(
        (_, node) =>
          node?.textContent ===
          "Conflicting label on file: Fibromyalgia. Fibromyalgia does not explain the sacroiliac oedema seen on imaging.",
      ),
    ).toBeInTheDocument();
  });

  it("[AC-038] links an evidence item and a conflicting label to their specific source record", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({
        id: "obs-900",
        patientId: "hero-01",
        resourceType: "Observation",
        source: "Record",
        data: {},
        createdAt: "2026-01-02T00:00:00Z",
      }),
    );
    vi.mocked(api.POST).mockResolvedValue(
      apiOk({
        triggered: true,
        tier: "High",
        criteria: [],
        evidenceFor: [{ description: "Elevated CRP on this round", sourceId: "obs-900" }],
        evidenceAgainst: [],
        conflictingLabels: [
          {
            label: "Anxiety",
            explanation: "Anxiety does not explain the imaging.",
            sourceId: "doc-901",
          },
        ],
      }),
    );
    renderScreen();

    const user = userEvent.setup();
    await user.click(await screen.findByText("Elevated CRP on this round"));
    expect(await screen.findByText("Source record: obs-900")).toBeInTheDocument();
    expect(api.GET).toHaveBeenCalledWith("/patients/{patient_id}/resources/{resource_id}", {
      params: { path: { patient_id: "hero-01", resource_id: "obs-900" } },
    });

    await user.click((await screen.findAllByText("Anxiety"))[0]);
    expect(await screen.findByText("Source record: doc-901")).toBeInTheDocument();
    expect(api.GET).toHaveBeenCalledWith("/patients/{patient_id}/resources/{resource_id}", {
      params: { path: { patient_id: "hero-01", resource_id: "doc-901" } },
    });
  });

  it("[AC-043] shows an error and keeps the tier unchanged when the outcome cannot be recorded", async () => {
    vi.mocked(api.GET).mockResolvedValue(
      apiOk({ tier: "High", reason: null, criteria: [], topEvidence: [], suggestedWorkup: [] }),
    );
    vi.mocked(api.POST).mockResolvedValue(
      apiError(
        { detail: "This patient is not currently flagged, so no workup outcome can be recorded." },
        409,
      ),
    );
    renderScreen();

    const user = userEvent.setup();
    await user.click(await screen.findByText("Decision and outcome"));
    await user.click(await screen.findByText("Record workup outcome"));
    await user.click(await screen.findByText("Review and record"));
    await user.click(await screen.findByText("Record outcome"));

    expect(
      await screen.findByText(
        "This patient is not currently flagged, so no workup outcome can be recorded.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText("Tier lowered to Low")).not.toBeInTheDocument();
  });

  it("[AC-056] lists the suggested workup items each with a short reason", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiOk({} as never));
    renderScreen();

    const user = userEvent.setup();
    await user.click(await screen.findByText("Suggested workup"));

    expect(await screen.findByText("CRP")).toBeInTheDocument();
    expect(
      await screen.findByText(
        "No inflammatory marker since 2019. A current value either supports or weakens the flag.",
      ),
    ).toBeInTheDocument();
    expect(await screen.findByText("HLA-B27")).toBeInTheDocument();
    expect(await screen.findByText("SI-joint MRI")).toBeInTheDocument();
    expect(await screen.findByText("Rheumatology referral")).toBeInTheDocument();
  });

  it("[AC-057] presents the workup as suggestions only, with no ordering, scheduling or billing action", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiOk({} as never));
    renderScreen();

    const user = userEvent.setup();
    await user.click(await screen.findByText("Suggested workup"));
    await screen.findByText("CRP");

    expect(
      await screen.findByText(
        "Suggestions only. DiagnosAI does not order, schedule, treat or bill, and it does not diagnose.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /order/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /schedule/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /bill/i })).not.toBeInTheDocument();
  });

  it("[AC-030] creating a share link calls the share endpoint and shows the link and QR code", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiOk({} as never));
    vi.mocked(api.POST).mockResolvedValue(
      apiOk({
        shareUrl: "https://diagnosai.app/shared/tok-123",
        qrPayload: "data:image/png;base64,abc",
      }),
    );
    renderScreen();

    const user = userEvent.setup();
    await user.click(await screen.findByText("Share"));
    await user.click(await screen.findByText("Create a share link"));

    expect(api.POST).toHaveBeenCalledWith("/patients/{patient_id}/share", {
      params: { path: { patient_id: "hero-01" } },
      body: { inviteToken: "hero-01" },
    });
    expect(await screen.findByText("https://diagnosai.app/shared/tok-123")).toBeInTheDocument();
    expect(screen.getByAltText("QR code for this case")).toBeInTheDocument();
  });

  it("[AC-030] shows an error message when the share link cannot be created", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiOk({} as never));
    vi.mocked(api.POST).mockResolvedValue(
      apiError(
        { detail: "The visit-prep sheet is not ready yet, so this case cannot be shared." },
        409,
      ),
    );
    renderScreen();

    const user = userEvent.setup();
    await user.click(await screen.findByText("Share"));
    await user.click(await screen.findByText("Create a share link"));

    expect(
      await screen.findByText(
        "The visit-prep sheet is not ready yet, so this case cannot be shared.",
      ),
    ).toBeInTheDocument();
  });

  it("[AC-059] shows the earlier decision and reason recorded against the case on reopen", async () => {
    vi.mocked(api.GET).mockImplementation(async (path: string) => {
      if (path === "/patients/{patient_id}/decision") {
        return apiOk({
          decision: "need_more_info",
          reason: "The pelvic film reads as a look-alike, but I want a CRP before I close it out.",
          createdAt: "2026-12-04T11:20:00Z",
        });
      }
      return apiOk({} as never);
    });
    renderScreen();

    const user = userEvent.setup();
    await user.click(await screen.findByText("Decision and outcome"));

    expect(await screen.findByText("Need more info")).toBeInTheDocument();
    expect(
      await screen.findByText(
        "The pelvic film reads as a look-alike, but I want a CRP before I close it out.",
      ),
    ).toBeInTheDocument();
  });

  it("[AC-058] recording a decision with a reason stores it against the case", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiOk({} as never));
    vi.mocked(api.POST).mockResolvedValue(
      apiOk({
        decision: "disagree",
        reason: "The imaging does not show sacroiliitis to me.",
        createdAt: "2026-12-10T09:00:00Z",
      }),
    );
    renderScreen();

    const user = userEvent.setup();
    await user.click(await screen.findByText("Decision and outcome"));
    await user.selectOptions(await screen.findByLabelText("Your decision *"), "Disagree");
    await user.type(
      screen.getByLabelText("Reason *"),
      "The imaging does not show sacroiliitis to me.",
    );
    await user.click(screen.getByText("Record decision"));

    expect(api.POST).toHaveBeenCalledWith("/patients/{patient_id}/decision", {
      params: { path: { patient_id: "hero-01" } },
      body: { decision: "disagree", reason: "The imaging does not show sacroiliitis to me." },
    });
    expect(await screen.findByText("Disagree")).toBeInTheDocument();
    expect(
      await screen.findByText("The imaging does not show sacroiliitis to me."),
    ).toBeInTheDocument();
  });

  it("[AC-058] shows an error message when the decision cannot be recorded", async () => {
    vi.mocked(api.GET).mockResolvedValue(apiOk({} as never));
    vi.mocked(api.POST).mockResolvedValue(
      apiError({ detail: "A reason is required to record this decision." }, 400),
    );
    renderScreen();

    const user = userEvent.setup();
    await user.click(await screen.findByText("Decision and outcome"));
    await user.selectOptions(await screen.findByLabelText("Your decision *"), "Agree");
    await user.type(screen.getByLabelText("Reason *"), "Looks consistent with the pattern.");
    await user.click(screen.getByText("Record decision"));

    expect(
      await screen.findByText("A reason is required to record this decision."),
    ).toBeInTheDocument();
  });

  it("[AC-031] resolving a shared token reaches the case summary for that persona", async () => {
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
    renderSharedScreen("tok-123");

    expect(await screen.findByText("Dana Whitfield, hero-03")).toBeInTheDocument();
    expect(api.GET).toHaveBeenCalledWith("/shared/{token}", {
      params: { path: { token: "tok-123" } },
    });
    expect(screen.getByText("Moderate")).toBeInTheDocument();
  });
});
