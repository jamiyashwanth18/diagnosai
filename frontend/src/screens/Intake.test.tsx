import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { api } from "@/api/client";
import { apiOk, apiError } from "@/api/test-responses";

import Screen from "./Intake";

vi.mock("@/api/client", () => ({
  api: { GET: vi.fn(), POST: vi.fn() },
}));

function renderScreen(state: unknown = { patientId: "patient-42" }) {
  return render(
    <MemoryRouter initialEntries={[{ pathname: "/intake", state }]}>
      <Routes>
        <Route path="/intake" element={<Screen />} />
        <Route path="/health-story" element={<p>Health story</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

// Answers one question screen and advances, in the fixed question order
// (stiffness, night pain, NSAID response, family history, body map).
async function answerAndContinue(user: ReturnType<typeof userEvent.setup>, label: string) {
  await user.click(screen.getByText(label));
  await user.click(screen.getByRole("button", { name: /continue|review answers/i }));
}

describe("Intake", () => {
  beforeEach(() => {
    vi.mocked(api.POST).mockReset();
  });

  it("[AC-023] shows one question per screen, starting with stiffness", async () => {
    renderScreen();

    expect(
      screen.getByText("After you wake up, how long does your back stay stiff?"),
    ).toBeInTheDocument();
    expect(screen.getByText(/Question 1 of 5 · Morning stiffness/)).toBeInTheDocument();
  });

  it("[AC-024] includes a plain-language 'why we ask' explanation on the question screen", () => {
    renderScreen();

    expect(screen.getByText("Why we ask")).toBeInTheDocument();
    expect(
      screen.getByText(/Stiffness that hangs around after you get up follows a different pattern/),
    ).toBeInTheDocument();
  });

  it("[AC-025] retains an answer and advances to the next question when I continue", async () => {
    const user = userEvent.setup();
    renderScreen();

    await answerAndContinue(user, "15 to 30 minutes");

    expect(
      screen.getByText(
        "In the last three months, how often has back pain woken you in the second half of the night?",
      ),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /back/i }));

    expect(
      screen.getByText("After you wake up, how long does your back stay stiff?"),
    ).toBeInTheDocument();
    const retained = screen.getByText("15 to 30 minutes").closest("label");
    expect(retained?.querySelector("input")).toBeChecked();
  });

  it("[AC-026] submits the completed intake and shows it saved to my health story", async () => {
    vi.mocked(api.POST).mockResolvedValue(apiOk({ saved: true }));
    const user = userEvent.setup();
    renderScreen({ patientId: "patient-42" });

    await answerAndContinue(user, "15 to 30 minutes");
    await answerAndContinue(user, "A few nights a month");
    await answerAndContinue(user, "It clears, or nearly clears, within two days");
    await answerAndContinue(user, "Psoriasis");
    await answerAndContinue(user, "Neck");

    await screen.findByText("Your answers");
    await user.click(screen.getByRole("button", { name: /send to my health story/i }));

    await waitFor(() =>
      expect(api.POST).toHaveBeenCalledWith("/patients/{patient_id}/intake", {
        params: { path: { patient_id: "patient-42" } },
        body: {
          stiffness: "15 to 30 minutes",
          nightPain: "A few nights a month",
          nsaidResponse: "It clears, or nearly clears, within two days",
          familyHistory: "Psoriasis",
          bodyMap: "neck",
        },
      }),
    );

    expect(await screen.findByText("Sent to your health story")).toBeInTheDocument();
  });

  it("[AC-026] keeps the answers on screen and offers a retry when the submission fails", async () => {
    vi.mocked(api.POST).mockResolvedValue(apiError({ detail: "Down" }, 500));
    const user = userEvent.setup();
    renderScreen();

    await answerAndContinue(user, "15 to 30 minutes");
    await answerAndContinue(user, "A few nights a month");
    await answerAndContinue(user, "It clears, or nearly clears, within two days");
    await answerAndContinue(user, "Psoriasis");
    await answerAndContinue(user, "Neck");

    await screen.findByText("Your answers");
    await user.click(screen.getByRole("button", { name: /send to my health story/i }));

    expect(
      await screen.findByText("Your answers did not reach your health story"),
    ).toBeInTheDocument();
    expect(screen.getByText("15 to 30 minutes")).toBeInTheDocument();
  });
});
