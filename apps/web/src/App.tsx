import { Link, Route, Routes, useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import GalleryPage from "./pages/GalleryPage";
import EditorPage from "./pages/EditorPage";
import HistoryPage from "./pages/HistoryPage";

export default function App() {
  const [theme, setTheme] = useState<"light" | "dark">(
    () => (localStorage.getItem("fp-theme") as "light" | "dark") || "light"
  );
  const navigate = useNavigate();

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("fp-theme", theme);
  }, [theme]);

  return (
    <div className="app-shell">
      <header>
        <div>
          <strong>FernPrint</strong> <span className="muted">Studio</span>
        </div>
        <nav>
          <Link to="/">Gallery</Link>
          <Link to="/history">Print history</Link>
        </nav>
        <button
          type="button"
          className="secondary"
          onClick={() => setTheme(theme === "light" ? "dark" : "light")}
        >
          {theme === "light" ? "Dark" : "Light"}
        </button>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<GalleryPage onEdit={(id) => navigate(`/edit/${id}`)} />} />
          <Route path="/edit/:templateId" element={<EditorPage />} />
          <Route path="/history" element={<HistoryPage />} />
        </Routes>
      </main>
    </div>
  );
}