import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { apiOk } from "@/api/test-responses";
import { setSessionToken, getSessionToken, createSessionExpiryMiddleware } from "@/lib/api";

import Screen from "./Worklist";

vi.mock("@/api/client", () => ({
  api: { GET: vi.fn(), POST: vi.fn() },
}));

const WORKLIST = {
  rows: [
    {
      patientId: "hero-01",
      tier: "High",
      reason: "Four back-pain visits and a positive HLA-B27 never read together",
      historyLink: "/patients/hero-01/timeline",
      historyReachable: "9 years, 4 sources",
    },
    {
      patientId: "hero-02",
      tier: "Moderate",
      reason: "Morning stiffness and NSAID response carried under a fibromyalgia label",
      historyLink: "/patients/hero-02/timeline",
      historyReachable: "7 years, 5 sources",
    },
  ],
  insufficientHistory: [
    {
      patientId: "hero-05",
      tier: "Insufficient history",
      reason: "Two reachable encounters, no labs or imaging to score against",
      historyLink: "/patients/hero-05/timeline",
      historyReachable: "11 months, 1 source",
    },
  ],
  page: 1,
  pageSize: 10,
  total: 2,
};

function renderScreen() {
  return render(
    <MemoryRouter initialEntries={["/worklist"]}>
      <Routes>
        <Route path="/worklist" element={<Screen />} />
        <Route
          path="/case-summary"
          element={<div data-testid="case-summary-landing">Case summary</div>}
        />
        <Route path="/sign-in" element={<div data-testid="sign-in-landing">Sign in</div>} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("Worklist", () => {
  beforeEach(() => {
    vi.mocked(api.POST).mockReset();
    vi.mocked(api.GET).mockReset();
    vi.mocked(api.GET).mockResolvedValue(apiOk(WORKLIST));
    setSessionToken(crypto.randomUUID());
  });

  it("[AC-050] lists patients sorted by risk tier with High first, and shows Insufficient history as its own state", async () => {
    renderScreen();

    await waitFor(() => expect(api.GET).toHaveBeenCalledWith("/worklist", expect.any(Object)));
    expect(await screen.findByText("hero-01")).toBeInTheDocument();

    const order = screen.getAllByText(/^hero-0[0-9]$/).map((n) => n.textContent);
    expect(order).toEqual(["hero-01", "hero-02", "hero-05"]);

    expect(screen.getByText("Insufficient history")).toBeInTheDocument();
    expect(screen.getByText("hero-05")).toBeInTheDocument();
    // The insufficient-history patient never appears among the ranked tiers.
    expect(screen.queryAllByText("hero-05")).toHaveLength(1);
  });

  it("[AC-051] shows a one-line reason for the tier and how much history is reachable for each row", async () => {
    renderScreen();

    expect(
      await screen.findByText("Four back-pain visits and a positive HLA-B27 never read together"),
    ).toBeInTheDocument();
    expect(screen.getByText("9 years, 4 sources")).toBeInTheDocument();
    expect(
      screen.getByText("Two reachable encounters, no labs or imaging to score against"),
    ).toBeInTheDocument();
    expect(screen.getByText("11 months, 1 source")).toBeInTheDocument();
  });

  it("[AC-052] selecting a worklist row opens that patient's case summary", async () => {
    const user = userEvent.setup();
    renderScreen();

    const row = (await screen.findByText("hero-01")).closest("tr");
    await user.click(row);

    expect(await screen.findByTestId("case-summary-landing")).toBeInTheDocument();
  });

  it("[AC-053] paginates the worklist showing a fixed number of patients per page", async () => {
    vi.mocked(api.GET).mockReset();
    vi.mocked(api.GET).mockResolvedValue(apiOk({ ...WORKLIST, page: 1, pageSize: 10, total: 23 }));
    renderScreen();

    await waitFor(() => expect(api.GET).toHaveBeenCalledWith("/worklist", expect.any(Object)));
    expect(await screen.findByText("Page 1 of 3")).toBeInTheDocument();
    const pager = screen.getByRole("navigation", { name: "Worklist pages" });
    const previous = within(pager).getByRole("button", { name: "Previous" });
    const next = within(pager).getByRole("button", { name: "Next" });
    expect(previous).toBeDisabled();
    expect(next).not.toBeDisabled();

    vi.mocked(api.GET).mockResolvedValue(apiOk({ ...WORKLIST, page: 2, pageSize: 10, total: 23 }));
    const user = userEvent.setup();
    await user.click(next);

    await waitFor(() =>
      expect(api.GET).toHaveBeenCalledWith("/worklist", {
        params: { query: { page: 2, page_size: 10 } },
      }),
    );
    expect(await screen.findByText("Page 2 of 3")).toBeInTheDocument();
  });

  it("[AC-004] signing out revokes the session on the server and clears it locally", async () => {
    vi.mocked(api.POST).mockResolvedValue(apiOk({ revoked: true }));
    const user = userEvent.setup();
    renderScreen();

    await screen.findByText("hero-01");
    await user.click(screen.getByRole("button", { name: "Sign out" }));
    const dialog = await screen.findByRole("alertdialog", { name: "Confirm sign out" });
    await user.click(within(dialog).getByRole("button", { name: "Sign out" }));

    await waitFor(() => expect(api.POST).toHaveBeenCalledWith("/auth/logout", {}));
    await waitFor(() => expect(getSessionToken()).toBeNull());
  });

  it("[AC-005] a protected request answering expired-session 401 clears the session and sends the clinician to sign-in", () => {
    setSessionToken(crypto.randomUUID());
    const onExpired = vi.fn();
    const middleware = createSessionExpiryMiddleware(onExpired);

    middleware.onResponse?.({
      response: new Response(null, { status: 401 }),
      schemaPath: "/worklist",
    } as unknown as Parameters<NonNullable<typeof middleware.onResponse>>[0]);

    expect(getSessionToken()).toBeNull();
    expect(onExpired).toHaveBeenCalledTimes(1);
  });

  it("[AC-006] a rejected session for a deactivated account's request clears the session and sends the clinician to sign-in", () => {
    setSessionToken(crypto.randomUUID());
    const onExpired = vi.fn();
    const middleware = createSessionExpiryMiddleware(onExpired);

    middleware.onResponse?.({
      response: new Response(null, { status: 401 }),
      schemaPath: "/patients/{patient_id}/timeline",
    } as unknown as Parameters<NonNullable<typeof middleware.onResponse>>[0]);

    expect(getSessionToken()).toBeNull();
    expect(onExpired).toHaveBeenCalledTimes(1);
  });

  it("[AC-005] a wrong-password 401 on sign-in itself is not treated as a session expiring", () => {
    setSessionToken(crypto.randomUUID());
    const onExpired = vi.fn();
    const middleware = createSessionExpiryMiddleware(onExpired);

    middleware.onResponse?.({
      response: new Response(null, { status: 401 }),
      schemaPath: "/auth/login",
    } as unknown as Parameters<NonNullable<typeof middleware.onResponse>>[0]);

    expect(getSessionToken()).not.toBeNull();
    expect(onExpired).not.toHaveBeenCalled();
  });
});
