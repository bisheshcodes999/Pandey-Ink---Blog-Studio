import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { ArrowLeft, Loader2, MailCheck, Send } from "lucide-react";
import AuthLayout, { FormError, TextField, apiErrorMessage } from "../components/auth/AuthLayout";
import { requestPasswordReset } from "../api/auth";

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/;

/** Step 1 of resetting a password: ask for an emailed link. */
export default function ForgotPasswordPage() {
  const location = useLocation();
  const [email, setEmail] = useState(location.state?.email || "");
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [busy, setBusy] = useState(false);
  const [sentTo, setSentTo] = useState("");

  async function onSubmit(e) {
    e.preventDefault();
    setFormError("");
    const value = email.trim();
    if (!value) return setError("Enter your email address.");
    if (!EMAIL_RE.test(value)) return setError("Enter a valid email address, like name@example.com.");
    setError("");
    setBusy(true);
    try {
      await requestPasswordReset(value);
      setSentTo(value);
    } catch (err) {
      setFormError(apiErrorMessage(err, "Couldn't send the reset link. Try again."));
    } finally {
      setBusy(false);
    }
  }

  const footer = (
    <Link to="/signin" state={{ email: email.trim() }} className="bwa-back-link">
      <ArrowLeft aria-hidden="true" /> Back to sign in
    </Link>
  );

  if (sentTo) {
    return (
      <AuthLayout title="Check your email" footer={footer}>
        <div className="bwa-auth-done" role="status">
          <span className="bwa-auth-done-icon" aria-hidden="true">
            <MailCheck />
          </span>
          <p>
            If an account exists for <strong>{sentTo}</strong>, we've sent a link to reset your password. It works once,
            for 30 minutes.
          </p>
          <p className="bwa-field-hint">Not there after a minute? Check your spam folder, or send it again.</p>
          <button type="button" className="bwa-btn bwa-btn-secondary bwa-btn-block" onClick={() => setSentTo("")}>
            Send another link
          </button>
        </div>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout
      title="Forgot your password?"
      subtitle="Enter the email you signed up with and we'll send you a link to choose a new one."
      footer={footer}
    >
      <form className="bwa-auth-form" onSubmit={onSubmit} noValidate>
        <FormError message={formError} />
        <TextField
          id="forgot-email"
          label="Email"
          type="email"
          autoComplete="email"
          inputMode="email"
          autoFocus
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          error={error}
          disabled={busy}
        />
        <button type="submit" className="bwa-btn bwa-btn-primary bwa-btn-lg bwa-btn-block" disabled={busy}>
          {busy ? <Loader2 className="bwa-spin" aria-hidden="true" /> : <Send aria-hidden="true" />}
          {busy ? "Sending…" : "Send reset link"}
        </button>
      </form>
    </AuthLayout>
  );
}
