import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ChevronDown, Library, LogOut, UserRound } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { initials } from "../../utils/time";

/** Avatar button in the top bar with the signed-in user's name/email,
 * links to Account and My Blogs, and Sign out. */
export default function AccountMenu() {
  const { user, signOut } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const rootRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    function onDoc(e) {
      if (!rootRef.current?.contains(e.target)) setOpen(false);
    }
    function onKey(e) {
      if (e.key === "Escape") {
        setOpen(false);
        rootRef.current?.querySelector("button")?.focus();
      }
    }
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey);
    rootRef.current?.querySelector(".bwa-menu-item")?.focus();
    return () => {
      document.removeEventListener("mousedown", onDoc);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  if (!user) return null;

  async function handleSignOut() {
    setBusy(true);
    try {
      await signOut();
      toast({ tone: "info", title: "Signed out", body: "See you next time." });
    } catch {
      toast({ tone: "info", title: "Signed out on this device" });
    } finally {
      setOpen(false);
      setBusy(false);
      navigate("/signin", { replace: true });
    }
  }

  return (
    <div className="bwa-menu" ref={rootRef}>
      <button
        type="button"
        className="bwa-account-btn"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={`Account menu for ${user.name}`}
        onClick={() => setOpen((o) => !o)}
      >
        <span className="bwa-avatar" aria-hidden="true">
          {initials(user.name)}
        </span>
        <span className="bwa-account-name">{user.name.split(" ")[0]}</span>
        <ChevronDown aria-hidden="true" />
      </button>
      {open ? (
        <div className="bwa-menu-pop" role="menu" aria-label="Account">
          <div className="bwa-account-head">
            <span className="bwa-avatar bwa-avatar-lg" aria-hidden="true">
              {initials(user.name)}
            </span>
            <span className="bwa-account-who">
              <strong>{user.name}</strong>
              <span>{user.email}</span>
            </span>
          </div>
          <div className="bwa-menu-sep" />
          <Link role="menuitem" className="bwa-menu-item" to="/account" onClick={() => setOpen(false)}>
            <UserRound aria-hidden="true" /> Account
          </Link>
          <Link role="menuitem" className="bwa-menu-item" to="/blogs" onClick={() => setOpen(false)}>
            <Library aria-hidden="true" /> My Blogs
          </Link>
          <div className="bwa-menu-sep" />
          <button type="button" role="menuitem" className="bwa-menu-item" onClick={handleSignOut} disabled={busy}>
            <LogOut aria-hidden="true" /> {busy ? "Signing out…" : "Sign out"}
          </button>
        </div>
      ) : null}
    </div>
  );
}
