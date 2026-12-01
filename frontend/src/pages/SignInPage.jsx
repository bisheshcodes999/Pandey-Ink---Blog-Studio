import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Loader2, LogIn } from "lucide-react";
import AuthLayout, { FormError, PasswordField, TextField, apiErrorMessage } from "../components/auth/AuthLayout";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export default function SignInPage() {
  const { signIn } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState(location.state?.email || "");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onSubmit(e) {
    e.preventDefault();
    const next = {};
    if (!email.trim()) next.email = "Enter your email address.";
    if (!password) next.password = "Enter your password.";
    setErrors(next);
    setFormError("");
    if (Object.keys(next).length) return;

    setBusy(true);
    try {
      const user = await signIn(email.trim(), password);
      toast({ tone: "success", title: `Welcome back, ${user.name.split(" ")[0]}` });
      const from = location.state?.from?.pathname;
      navigate(from && from !== "/signin" && from !== "/signup" ? from : "/", { replace: true });
    } catch (err) {
      setFormError(apiErrorMessage(err, "Couldn't sign you in. Try again."));
      setBusy(false);
    }
  }

  return (
    <AuthLayout
      title="Welcome back"
      subtitle="Sign in to keep writing and pick up your saved posts."
      footer={
        <>
          New to PandeyInk? <Link to="/signup">Create an account</Link>
        </>
      }
    >
      <form className="bwa-auth-form" onSubmit={onSubmit} noValidate>
        <FormError message={formError} />
        <TextField
          id="signin-email"
          label="Email"
          type="email"
          autoComplete="email"
          inputMode="email"
          autoFocus
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          error={errors.email}
          disabled={busy}
        />
        <PasswordField
          id="signin-password"
          label="Password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={errors.password}
          disabled={busy}
        />
        <div className="bwa-label-row">
          <Link to="/forgot-password" state={{ email }} className="bwa-text-link">
            Forgot password?
          </Link>
        </div>
        <button type="submit" className="bwa-btn bwa-btn-primary bwa-btn-lg bwa-btn-block" disabled={busy}>
          {busy ? <Loader2 className="bwa-spin" aria-hidden="true" /> : <LogIn aria-hidden="true" />}
          {busy ? "Signing in…" : "Sign in"}
        </button>
      </form>
    </AuthLayout>
  );
}
