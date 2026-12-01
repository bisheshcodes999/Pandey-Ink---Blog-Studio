import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowLeft, KeyRound, Link2Off, Loader2 } from "lucide-react";
import AuthLayout, { FormError, PasswordField, apiErrorMessage } from "../components/auth/AuthLayout";
import { resetPassword, verifyResetToken } from "../api/auth";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

const MIN_PASSWORD = 8;

/** Step 2: the page the emailed link opens (/reset-password?token=...). */
export default function ResetPasswordPage() {
  const [params] = useSearchParams();
  // Read the token once, then drop it from the address bar so it doesn't
  // linger in browser history or get shared by copying the URL.
  const tokenRef = useRef(params.get("token") || "");
  const navigate = useNavigate();
  const toast = useToast();
  const { refresh } = useAuth();
  const [status, setStatus] = useState(tokenRef.current ? "checking" : "invalid"); // checking | ready | invalid
  const [form, setForm] = useState({ password: "", confirm: "" });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (tokenRef.current) window.history.replaceState(null, "", "/reset-password");
    if (!tokenRef.current) return;
    let alive = true;
    verifyResetToken(tokenRef.current)
      .then((valid) => alive && setStatus(valid ? "ready" : "invalid"))
      .catch(() => alive && setStatus("ready")); // can't check right now: let the submit report it
    return () => {
      alive = false;
    };
  }, []);

  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));

  async function onSubmit(e) {
    e.preventDefault();
    const next = {};
    if (!form.password) next.password = "Choose a new password.";
    else if (form.password.length < MIN_PASSWORD) next.password = `Use at least ${MIN_PASSWORD} characters.`;
    else if (form.password.length > 128) next.password = "Keep your password under 128 characters.";
    else if (form.confirm !== form.password) next.confirm = "Passwords don't match.";
    setErrors(next);
    setFormError("");
    if (Object.keys(next).length) return;

    setBusy(true);
    try {
      await resetPassword(tokenRef.current, form.password);
      await refresh(); // every session was signed out, this browser included
      toast({ tone: "success", title: "Password changed", body: "Sign in with your new password." });
      navigate("/signin", { replace: true });
    } catch (err) {
      const message = apiErrorMessage(err, "Couldn't change your password. Try again.");
      if (/invalid or has expired/i.test(message)) setStatus("invalid");
      else if (err?.response?.data?.field === "password") setErrors({ password: message });
      else setFormError(message);
      setBusy(false);
    }
  }

  const footer = (
    <Link to="/signin" className="bwa-back-link">
      <ArrowLeft aria-hidden="true" /> Back to sign in
    </Link>
  );

  if (status === "checking") {
    return (
      <AuthLayout title="Reset your password" footer={footer}>
        <div className="bwa-auth-done" role="status">
          <Loader2 className="bwa-spin" aria-hidden="true" style={{ color: "var(--bwa-accent)" }} />
          <p>Checking your reset link…</p>
        </div>
      </AuthLayout>
    );
  }

  if (status === "invalid") {
    return (
      <AuthLayout title="This link doesn't work" footer={footer}>
        <div className="bwa-auth-done" role="alert">
          <span className="bwa-auth-done-icon bwa-auth-done-icon-warn" aria-hidden="true">
            <Link2Off />
          </span>
          <p>Reset links work once and expire after 30 minutes, and only the newest link you requested is valid.</p>
          <Link to="/forgot-password" className="bwa-btn bwa-btn-primary bwa-btn-block">
            Send a new link
          </Link>
        </div>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout
      title="Choose a new password"
      subtitle="You'll be signed out on every device, then you can sign in with the new password."
      footer={footer}
    >
      <form className="bwa-auth-form" onSubmit={onSubmit} noValidate>
        <FormError message={formError} />
        <PasswordField
          id="reset-password"
          label="New password"
          autoComplete="new-password"
          autoFocus
          value={form.password}
          onChange={set("password")}
          error={errors.password}
          hint={`At least ${MIN_PASSWORD} characters.`}
          disabled={busy}
        />
        <PasswordField
          id="reset-confirm"
          label="Confirm new password"
          autoComplete="new-password"
          value={form.confirm}
          onChange={set("confirm")}
          error={errors.confirm}
          disabled={busy}
        />
        <button type="submit" className="bwa-btn bwa-btn-primary bwa-btn-lg bwa-btn-block" disabled={busy}>
          {busy ? <Loader2 className="bwa-spin" aria-hidden="true" /> : <KeyRound aria-hidden="true" />}
          {busy ? "Saving…" : "Change password"}
        </button>
      </form>
    </AuthLayout>
  );
}
