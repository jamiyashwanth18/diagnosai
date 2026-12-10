import React from "react";
import { useParams } from "react-router-dom";

import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { api } from "@/api/client";
import type { components } from "@/api/schema";

type Persona = components["schemas"]["PersonaOut"];

const PRODUCT = "DiagnosAI";
const SCREEN = "Patient demo invite";

// AC-009: one fixed message for an invalid or missing invite link, so a patient never
// learns anything about why it failed.
const INVALID_LINK_MESSAGE = "That invite link is not valid.";

export default function Screen() {
  const { token } = useParams<{ token: string }>();
  const navigate = useNavigate();
  const [personas, setPersonas] = React.useState<Persona[] | null>(null);
  const [invalid, setInvalid] = React.useState(false);
  const [loading, setLoading] = React.useState(true);

  React.useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setInvalid(false);
    setPersonas(null);
    api
      .GET("/invite/{token}/personas", { params: { path: { token: token ?? "" } } })
      .then(({ data, error }) => {
        if (cancelled) return;
        setLoading(false);
        if (error || !data) {
          setInvalid(true);
          return;
        }
        setPersonas(data.personas);
      });
    return () => {
      cancelled = true;
    };
  }, [token]);

  function pick(persona: Persona) {
    // AC-008: the chosen persona travels with the navigation, so the health story screen
    // loads only that persona's data.
    navigate("health-story", {
      state: {
        personaId: persona.personaId,
        label: persona.label,
        patientId: persona.patientId,
      },
    });
  }

  return (
    <div
      className="flex min-h-screen items-center justify-center px-6"
      style={{ color: brand.primaryColor, fontFamily: brand.fontBody }}
    >
      <main
        className="w-full max-w-md p-10 text-center"
        style={{ border: `1px solid ${brand.accentColor}`, borderRadius: brand.radius }}
      >
        <h1
          className="text-2xl uppercase"
          style={{ fontFamily: brand.fontHeading, letterSpacing: "0.16em" }}
        >
          {PRODUCT}
        </h1>
        <p
          className="mt-2 text-[10px] uppercase tracking-[0.35em]"
          style={{ color: brand.neutralColor }}
        >
          {SCREEN}
        </p>

        {loading && (
          <p className="mt-8 text-sm" data-testid="persona-loading">
            Checking your invite link...
          </p>
        )}

        {!loading && invalid && (
          <p
            role="alert"
            data-testid="invalid-invite-message"
            className="mt-8 px-3 py-2 text-sm leading-relaxed"
            style={{ border: `1px solid ${brand.primaryColor}`, borderRadius: brand.radius }}
          >
            {INVALID_LINK_MESSAGE}
          </p>
        )}

        {!loading && !invalid && personas && (
          <div className="mt-8 text-left" data-testid="persona-list">
            <p
              className="text-center text-sm leading-relaxed"
              style={{ color: brand.neutralColor }}
            >
              This invite opens the demo patient app. Every person below is synthetic. Once you pick
              one, you see only that person&apos;s data.
            </p>
            <ul className="mt-6 space-y-2">
              {personas.map((persona) => (
                <li key={persona.personaId}>
                  <button
                    type="button"
                    data-testid={`persona-option-${persona.personaId}`}
                    onClick={() => pick(persona)}
                    className="min-h-[44px] w-full px-4 text-left text-sm uppercase tracking-[0.08em]"
                    style={{
                      border: `1px solid ${brand.accentColor}`,
                      borderRadius: brand.radius,
                      color: brand.primaryColor,
                    }}
                  >
                    {persona.label}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </main>
    </div>
  );
}
