import { NavLink, Navigate, Outlet, Route, Routes } from "react-router-dom";

import SignIn from "@/screens/SignIn";
import Worklist from "@/screens/Worklist";
import CaseSummary from "@/screens/CaseSummary";
import HealthStory from "@/screens/HealthStory";
import Intake from "@/screens/Intake";
import Console from "@/screens/Console";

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
  return (
    <Routes>
      <Route path="/sign-in" element={<SignIn />} />
      <Route element={<Shell />}>
        <Route path="/worklist" element={<Worklist />} />
        <Route path="/case-summary" element={<CaseSummary />} />
        <Route path="/health-story" element={<HealthStory />} />
        <Route path="/intake" element={<Intake />} />
        <Route path="/console" element={<Console />} />
      </Route>
      <Route path="*" element={<Navigate to="/sign-in" replace />} />
    </Routes>
  );
}
