import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { apiOk } from "@/api/test-responses";
import { setSessionToken, getSessionToken, createSessionExpiryMiddleware } from "@/lib/api";

import Screen from "./Worklist";

vi.mock("@/api/client", () => ({
  api: { GET: vi.fn(), POST: vi.fn() },
}));

function renderScreen() {
  return render(
    <MemoryRouter initialEntries={["/worklist"]}>
      <Screen />
    </MemoryRouter>,
  );
}

describe("Worklist", () => {
  beforeEach(() => {
    vi.mocked(api.POST).mockReset();
    setSessionToken(crypto.randomUUID());
  });

  it("[AC-004] signing out revokes the session on the server and clears it locally", async () => {
    vi.mocked(api.POST).mockResolvedValue(apiOk({ revoked: true }));
    const user = userEvent.setup();
    renderScreen();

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
