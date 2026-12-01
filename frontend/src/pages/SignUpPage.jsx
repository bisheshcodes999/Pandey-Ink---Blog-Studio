import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Loader2, UserPlus } from "lucide-react";
import AuthLayout, { FormError, PasswordField, TextField, apiErrorMessage } from "../components/auth/AuthLayout";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/;
const MIN_PASSWORD = 8;

/** Same rules the API enforces (api/routes_auth.py), checked here first
 * so mistakes show instantly. The server is still the source of truth. */
function validate({ name, email, password, confirm }) {
  const e = {};
  if (!name.trim()) e.name = "Enter your name.";
  else if (name.trim().length > 100) e.name = "Keep your name under 100 characters.";
  if (!email.trim()) e.email = "Enter your email address.";
  else if (!EMAIL_RE.test(email.trim())) e.email = "Enter a valid email address, like name@example.com.";
  if (!password) e.password = "Choose a password.";
  else if (password.length < MIN_PASSWORD) e.password = `Use at least ${MIN_PASSWORD} characters.`;
  else if (password.length > 128) e.password = "Keep your password under 128 characters.";
  if (!e.password && confirm !== password) e.confirm = "Passwords don't match.";
  return e;
}

export default function SignUpPage() {
  const { signUp } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", password: "", confirm: "" });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [busy, setBusy] = useState(false);

  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));

  async function onSubmit(e) {
    e.preventDefault();
    const next = validate(form);
    setErrors(next);
    setFormError("");
    if (Object.keys(next).length) return;

    setBusy(true);
    try {
      const user = await signUp(form.name.trim(), form.email.trim(), form.password);
      toast({ tone: "success", title: "Account created", body: `You're signed in as ${user.email}.` });
      navigate("/", { replace: true });
    } catch (err) {
      const status = err?.response?.status;
      const message = apiErrorMessage(err, "Couldn't create your account. Try again.");
      const field = err?.response?.data?.field;
      if (status === 409) setErrors({ email: message });
      else if (field && ["name", "email", "password"].includes(field)) setErrors({ [field]: message });
      else setFormError(message);
      setBusy(false);
    }
  }

  return (
    <AuthLayout
      title="Create your account"
      subtitle="Your posts are saved to your account, so you can come back to them any time."
      footer={
        <>
          Already have an account? <Link to="/signin">Sign in</Link>
        </>
      }
    >
      <form className="bwa-auth-form" onSubmit={onSubmit} noValidate>
        <FormError message={formError} />
        <TextField
          id="signup-name"
          label="Name"
          autoComplete="name"
          autoFocus
          value={form.name}
          onChange={set("name")}
          error={errors.name}
          disabled={busy}
          maxLength={100}
        />
        <TextField
          id="signup-email"
          label="Email"
          type="email"
          autoComplete="email"
          inputMode="email"
          value={form.email}
          onChange={set("email")}
          error={errors.email}
          disabled={busy}
        />
        <PasswordField
          id="signup-password"
          label="Password"
          autoComplete="new-password"
          value={form.password}
          onChange={set("password")}
          error={errors.password}
          hint={`At least ${MIN_PASSWORD} characters.`}
          disabled={busy}
        />
        <PasswordField
          id="signup-confirm"
          label="Confirm password"
          autoComplete="new-password"
          value={form.confirm}
          onChange={set("confirm")}
          error={errors.confirm}
          disabled={busy}
        />
        <button type="submit" className="bwa-btn bwa-btn-primary bwa-btn-lg bwa-btn-block" disabled={busy}>
          {busy ? <Loader2 className="bwa-spin" aria-hidden="true" /> : <UserPlus aria-hidden="true" />}
          {busy ? "Creating account…" : "Create account"}
        </button>
      </form>
    </AuthLayout>
  );
}
