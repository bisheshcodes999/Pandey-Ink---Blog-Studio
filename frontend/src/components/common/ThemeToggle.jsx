import { useState } from "react";
import { Moon, Sun } from "lucide-react";

function readSaved() {
  try {
    return localStorage.getItem("bwa-theme") === "dark" ? "dark" : "light";
  } catch {
    return "light";
  }
}

/** Light/dark toggle. The app is light (white) by default whatever the
 * OS setting; dark is only used when the user picks it here. */
export default function ThemeToggle() {
  const [theme, setTheme] = useState(readSaved);

  function toggle() {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    document.documentElement.setAttribute("data-theme", next);
    try {
      localStorage.setItem("bwa-theme", next);
    } catch {
      /* private mode: still works for this page view */
    }
  }

  const Icon = theme === "dark" ? Sun : Moon;
  return (
    <button
      type="button"
      className="bwa-icon-btn"
      onClick={toggle}
      aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
      title={theme === "dark" ? "Light theme" : "Dark theme"}
    >
      <Icon aria-hidden="true" />
    </button>
  );
}
