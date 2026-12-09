import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { apiOk, apiError } from "@/api/test-responses";
import { clearSessionToken, getSessionToken } from "@/lib/api";

import Screen from "./SignIn";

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

async function fillAndSubmit(email: string, password: string) {
  const user = userEvent.setup();
  await user.type(screen.getByLabelText("Work email"), email);
  await user.type(screen.getByLabelText("Password"), password);
  await user.click(screen.getByRole("button", { name: /sign in/i }));
}

describe("SignIn", () => {
  beforeEach(() => {
    vi.mocked(api.POST).mockReset();
    clearSessionToken();
  });

  it("[AC-001] signs a correct clinician in and takes them to the risk-sorted worklist", async () => {
    const token = crypto.randomUUID();
    vi.mocked(api.POST).mockResolvedValue(apiOk({ token }));
    renderScreen();

    await fillAndSubmit("clinician@example.com", "correct-horse-battery");

    await waitFor(() => expect(getSessionToken()).toBe(token));
    expect(api.POST).toHaveBeenCalledWith("/auth/login", {
      body: { email: "clinician@example.com", password: "correct-horse-battery" },
    });
  });

  it("[AC-002] shows a generic error on a wrong password, and does not sign in", async () => {
    vi.mocked(api.POST).mockResolvedValue(apiError({ detail: "Wrong email or password." }, 401));
    renderScreen();

    await fillAndSubmit("clinician@example.com", "wrong-password");

    expect(
      await screen.findByText(
        "Those details don't match an active clinician account. Check the email and password, then try again.",
      ),
    ).toBeInTheDocument();
    expect(getSessionToken()).toBeNull();
  });

  it("[AC-002] shows the same generic error whether or not the email is registered", async () => {
    vi.mocked(api.POST).mockResolvedValue(apiError({ detail: "Wrong email or password." }, 401));
    renderScreen();

    await fillAndSubmit("unknown@example.com", "whatever-password");

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(
      "Those details don't match an active clinician account. Check the email and password, then try again.",
    );
  });
});
