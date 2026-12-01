import { SlidersHorizontal, Plus } from "lucide-react";
import { Link, NavLink } from "react-router-dom";
import BrandMark from "../common/BrandMark";
import ThemeToggle from "../common/ThemeToggle";
import AccountMenu from "./AccountMenu";
import { useAppState } from "../../context/AppContext";

/** Sticky, translucent top bar: drawer button (mobile, studio only),
 * brand, nav, "New post" (when there's something to clear), the theme
 * toggle and the account menu. */
export default function TopBar({ studio = false }) {
  const { setDrawerOpen, runStatus, clearResults } = useAppState();
  const canStartOver = studio && (runStatus === "done" || runStatus === "error");

  return (
    <header className="bwa-topbar">
      <div className="bwa-topbar-left">
        {studio ? (
          <button
            type="button"
            className="bwa-icon-btn bwa-menu-btn"
            aria-label="Open post settings"
            onClick={() => setDrawerOpen(true)}
          >
            <SlidersHorizontal aria-hidden="true" />
          </button>
        ) : null}
        <Link className="bwa-brand" to="/" aria-label="PandeyInk home">
          <BrandMark />
          <span className="bwa-brand-title">
            Pandey<em>Ink</em>
          </span>
        </Link>
      </div>
      <div className="bwa-topbar-right">
        <nav className="bwa-topbar-nav" aria-label="Primary">
          <NavLink className="bwa-nav-link" to="/" end>
            Blog Studio
          </NavLink>
          <NavLink className="bwa-nav-link" to="/blogs">
            My Blogs
          </NavLink>
        </nav>
        {canStartOver ? (
          <button type="button" className="bwa-btn bwa-btn-ghost" onClick={clearResults}>
            <Plus aria-hidden="true" /> New post
          </button>
        ) : null}
        <ThemeToggle />
        <AccountMenu />
      </div>
    </header>
  );
}
