import { useEffect, useState } from "react";
import { Moon, Sun } from "lucide-react";

export default function ThemeToggle() {
  const [night, setNight] = useState(() => localStorage.getItem("moonlit-theme") === "night");
  useEffect(() => {
    document.documentElement.dataset.theme = night ? "night" : "day";
    document.documentElement.style.background = night ? "#15131C" : "";
    localStorage.setItem("moonlit-theme", night ? "night" : "day");
  }, [night]);
  return (
    <button className="theme-toggle" onClick={() => setNight(!night)} aria-label="Toggle night mode" data-testid="theme-toggle-btn">
      {night ? <Sun size={17} /> : <Moon size={17} />}
    </button>
  );
}
