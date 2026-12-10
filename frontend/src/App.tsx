import { useEffect } from "react";
import { NavLink, Navigate, Outlet, Route, Routes } from "react-router-dom";

import SignIn from "@/screens/SignIn";
import PersonaSelect from "@/screens/PersonaSelect";
import Worklist from "@/screens/Worklist";
import CaseSummary from "@/screens/CaseSummary";
import HealthStory from "@/screens/HealthStory";
import Intake from "@/screens/Intake";
import Console from "@/screens/Console";
import { api } from "@/api/client";
import { createSessionExpiryMiddleware } from "@/lib/api";
import { useNavigate } from "@/lib/navigate";

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  [
    "block rounded-[var(--brand-radius)] px-3 py-2 text-sm font-medium transition-colors",
    isActive ? "bg-[var(--brand-hover)] text-[var(--brand-fg)]" : "text-[var(--brand-fg-muted)]",
  ].join(" ");

// The screens behind sign-in render inside the side menu. Login and the other
// screens shown before sign-in render on their own, with no menu around them.
function Shell() {
  return (
    <div className="flex min-h-screen">
      <aside
        className="w-56 shrink-0 border-r p-4"
        style={{
          backgroundColor: "var(--brand-surface)",
          borderColor: "var(--brand-border)",
        }}
      >
        <p
          className="mb-4 px-3 text-sm font-semibold"
          style={{ fontFamily: "var(--brand-font-heading)" }}
        >
          {"DiagnosAI"}
        </p>
        <nav className="flex flex-col gap-1">
          <NavLink to="/worklist" className={navLinkClass}>
            {"Risk-sorted worklist"}
          </NavLink>
          <NavLink to="/case-summary" className={navLinkClass}>
            {"Case summary"}
          </NavLink>
          <NavLink to="/health-story" className={navLinkClass}>
            {"My health story"}
          </NavLink>
          <NavLink to="/intake" className={navLinkClass}>
            {"Symptom intake"}
          </NavLink>
          <NavLink to="/console" className={navLinkClass}>
            {"Demo & data console"}
          </NavLink>
        </nav>
      </aside>
      <main className="flex-1 overflow-auto">
        <Outlet />
      </main>
    </div>
  );
}

export default function App() {
  const navigate = useNavigate();

  // AC-005 / AC-006: any protected request that comes back expired or rejected sends the
  // clinician back to sign-in, wherever in the app they were.
  useEffect(() => {
    const middleware = createSessionExpiryMiddleware(() => navigate("sign-in"));
    api.use(middleware);
    return () => api.eject(middleware);
  }, [navigate]);

  return (
    <Routes>
      <Route path="/sign-in" element={<SignIn />} />
      <Route path="/invite/:token" element={<PersonaSelect />} />
      <Route element={<Shell />}>
        <Route path="/worklist" element={<Worklist />} />
        <Route path="/case-summary" element={<CaseSummary />} />
        <Route path="/shared/:token" element={<CaseSummary />} />
        <Route path="/health-story" element={<HealthStory />} />
        <Route path="/intake" element={<Intake />} />
        <Route path="/console" element={<Console />} />
      </Route>
      <Route path="*" element={<Navigate to="/sign-in" replace />} />
    </Routes>
  );
}
