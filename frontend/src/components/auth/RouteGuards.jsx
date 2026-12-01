import { Navigate, useLocation } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { useAuth } from "../../context/AuthContext";

function Checking() {
  return (
    <div className="bwa-auth-checking" role="status" aria-live="polite">
      <Loader2 className="bwa-spin" aria-hidden="true" />
      <span className="bwa-sr-only">Checking your session…</span>
    </div>
  );
}

/** Signed-in only. Otherwise go to /signin, remembering where you were
 * headed so sign-in can bring you back. */
export function RequireAuth({ children }) {
  const { status } = useAuth();
  const location = useLocation();
  if (status === "loading") return <Checking />;
  if (status !== "authed") return <Navigate to="/signin" replace state={{ from: location }} />;
  return children;
}

/** Signed-out only (sign in / sign up). A signed-in user goes to the studio. */
export function PublicOnly({ children }) {
  const { status } = useAuth();
  if (status === "loading") return <Checking />;
  if (status === "authed") return <Navigate to="/" replace />;
  return children;
}
