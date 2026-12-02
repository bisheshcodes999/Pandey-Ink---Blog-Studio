import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { CalendarDays, ChevronRight, Library, LogOut, Mail, ShieldCheck, UserRound } from "lucide-react";
import PageShell from "../components/layout/PageShell";
import Card from "../components/common/Card";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatDate, initials } from "../utils/time";

/** Profile: who's signed in, account stats, and sign out. */
export default function AccountPage() {
  const { user, refresh, signOut } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);

  // Fresh blog count each visit.
  useEffect(() => {
    refresh();
  }, [refresh]);

  if (!user) return null;

  async function handleSignOut() {
    setBusy(true);
    try {
      await signOut();
      toast({ tone: "info", title: "Signed out", body: "See you next time." });
    } finally {
      navigate("/signin", { replace: true });
    }
  }

  const count = user.blog_count ?? 0;

  return (
    <PageShell>
      <div className="bwa-page-head">
        <div>
          <div className="bwa-eyebrow">
            <UserRound aria-hidden="true" /> Account
          </div>
          <h1>Your account</h1>
          <p>The details PandeyInk has for you.</p>
        </div>
      </div>

      <Card>
        <div className="bwa-profile">
          <span className="bwa-avatar bwa-avatar-xl" aria-hidden="true">
            {initials(user.name)}
          </span>
          <div className="bwa-profile-who">
            <h2>{user.name}</h2>
            <span>{user.email}</span>
          </div>
        </div>
        <dl className="bwa-profile-facts">
          <div>
            <dt>
              <UserRound aria-hidden="true" /> Name
            </dt>
            <dd>{user.name}</dd>
          </div>
          <div>
            <dt>
              <Mail aria-hidden="true" /> Email
            </dt>
            <dd>{user.email}</dd>
          </div>
          <div>
            <dt>
              <CalendarDays aria-hidden="true" /> Member since
            </dt>
            <dd>{formatDate(user.created_at, { day: "numeric", month: "long", year: "numeric" })}</dd>
          </div>
          <div>
            <dt>
              <Library aria-hidden="true" /> Saved posts
            </dt>
            <dd>{count.toLocaleString()}</dd>
          </div>
        </dl>
      </Card>

      <Card>
        <Link to="/blogs" className="bwa-account-link">
          <Library aria-hidden="true" />
          <span>
            <strong>My Blogs</strong>
            <small>Open, read or export anything you've written</small>
          </span>
          <ChevronRight aria-hidden="true" className="bwa-blog-row-chev" />
        </Link>
        <div className="bwa-account-link bwa-account-link-static">
          <ShieldCheck aria-hidden="true" />
          <span>
            <strong>Security</strong>
            <small>Your password is stored only as a secure Argon2 hash. Signing out ends this session on the server.</small>
          </span>
        </div>
      </Card>

      <div style={{ display: "flex", justifyContent: "flex-end" }}>
        <button type="button" className="bwa-btn bwa-btn-secondary" onClick={handleSignOut} disabled={busy}>
          <LogOut aria-hidden="true" /> {busy ? "Signing out…" : "Sign out"}
        </button>
      </div>
    </PageShell>
  );
}
