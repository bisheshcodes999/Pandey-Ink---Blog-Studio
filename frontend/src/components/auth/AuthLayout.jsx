import { useState } from "react";
import { AlertTriangle, Eye, EyeOff } from "lucide-react";
import { Link } from "react-router-dom";
import BrandMark from "../common/BrandMark";
import ThemeToggle from "../common/ThemeToggle";

/** Centered card used by Sign in and Sign up: brand, heading, the form,
 * and a footer link to the other page. */
export default function AuthLayout({ title, subtitle, footer, children }) {
  return (
    <div className="bwa-auth">
      <header className="bwa-auth-top">
        <Link className="bwa-brand" to="/signin" aria-label="PandeyInk">
          <BrandMark />
          <span className="bwa-brand-title">
            Pandey<em>Ink</em>
          </span>
        </Link>
        <ThemeToggle />
      </header>
      <main className="bwa-auth-main">
        <div className="bwa-auth-card">
          <h1 className="bwa-auth-title">{title}</h1>
          {subtitle ? <p className="bwa-auth-sub">{subtitle}</p> : null}
          {children}
        </div>
        {footer ? <p className="bwa-auth-footer">{footer}</p> : null}
      </main>
    </div>
  );
}

/** Form-level error banner (wrong password, server down, ...). */
export function FormError({ message }) {
  if (!message) return null;
  return (
    <div className="bwa-form-error" role="alert">
      <AlertTriangle aria-hidden="true" />
      <span>{message}</span>
    </div>
  );
}

/** Labelled input with an inline error wired up via aria-describedby. */
export function TextField({ id, label, error, hint, ...inputProps }) {
  const describedBy = error ? `${id}-error` : hint ? `${id}-hint` : undefined;
  return (
    <div className="bwa-field">
      <label className="bwa-label" htmlFor={id}>
        {label}
      </label>
      <input
        id={id}
        className="bwa-input"
        aria-invalid={error ? "true" : undefined}
        aria-describedby={describedBy}
        {...inputProps}
      />
      {error ? (
        <p id={`${id}-error`} className="bwa-field-error">
          {error}
        </p>
      ) : hint ? (
        <p id={`${id}-hint`} className="bwa-field-hint">
          {hint}
        </p>
      ) : null}
    </div>
  );
}

/** Password input with a show/hide toggle. */
export function PasswordField({ id, label, error, hint, ...inputProps }) {
  const [visible, setVisible] = useState(false);
  const describedBy = error ? `${id}-error` : hint ? `${id}-hint` : undefined;
  return (
    <div className="bwa-field">
      <label className="bwa-label" htmlFor={id}>
        {label}
      </label>
      <div className="bwa-password">
        <input
          id={id}
          className="bwa-input"
          type={visible ? "text" : "password"}
          aria-invalid={error ? "true" : undefined}
          aria-describedby={describedBy}
          {...inputProps}
        />
        <button
          type="button"
          className="bwa-password-toggle"
          onClick={() => setVisible((v) => !v)}
          aria-label={visible ? "Hide password" : "Show password"}
          aria-pressed={visible}
        >
          {visible ? <EyeOff aria-hidden="true" /> : <Eye aria-hidden="true" />}
        </button>
      </div>
      {error ? (
        <p id={`${id}-error`} className="bwa-field-error">
          {error}
        </p>
      ) : hint ? (
        <p id={`${id}-hint`} className="bwa-field-hint">
          {hint}
        </p>
      ) : null}
    </div>
  );
}

export function apiErrorMessage(err, fallback) {
  if (!err?.response) return "Can't reach the server. Make sure the API is running on port 8000.";
  return err.response.data?.detail || fallback;
}
