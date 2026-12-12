import { NavLink, Routes, Route } from "react-router-dom";
import { Activity, History, Dna } from "lucide-react";

import RunPage from "./pages/RunPage";
import HistoryPage from "./pages/HistoryPage";
import RunDetailPage from "./pages/RunDetailPage";

export default function App() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <Dna size={27} />
          <div>
            <strong>BioOps</strong>
            <small>Exception management</small>
          </div>
        </div>

        <nav>
          <NavLink to="/" end>
            <Activity size={18} />
            Live workflow
          </NavLink>

          <NavLink to="/history">
            <History size={18} />
            Run history
          </NavLink>
        </nav>

        <div className="sidebar-footer">
          <span className="online-dot" />
          P2 workflow interface
        </div>
      </aside>

      <main className="main-content">
        <Routes>
          <Route path="/" element={<RunPage />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/history/:threadId" element={<RunDetailPage />} />
        </Routes>
      </main>
    </div>
  );
}