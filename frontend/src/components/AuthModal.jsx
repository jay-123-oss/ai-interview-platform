import { useEffect, useRef, useState } from "react";
import { login, register } from "../lib/auth";
import { Briefcase, Check, ShieldCheck, Sparkles, X } from "./icons";

export default function AuthModal({
  open,
  mode,
  setMode,
  onClose,
  onSuccess,
  pendingPlan,
}) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const focusRef = useRef(null);

  const isLogin = mode === "login";

  useEffect(() => {
    if (open) {
      setError("");
      setPassword("");
      const t = setTimeout(() => focusRef.current?.focus(), 60);
      return () => clearTimeout(t);
    }
  }, [open, mode]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [open, onClose]);

  if (!open) return null;

  const submit = (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    const result = isLogin ? login({ email, password }) : register({ name, email, password });
    setBusy(false);
    if (!result.ok) {
      setError(result.error);
      return;
    }
    onSuccess(result.user, mode);
  };

  const switchMode = (next) => {
    setError("");
    setMode(next);
  };

  return (
    <div
      className="modal-overlay"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-label={isLogin ? "Sign in to Lanos" : "Create your Lanos account"}
      >
        <aside className="modal-side">
          <div className="brand">
            <span className="brand-mark">L</span>
            <span>
              LANOS
              <small>IT Solutions</small>
            </span>
          </div>
          <h3>Build a career you're proud of.</h3>
          <p>One membership unlocks internships, study, interviews, tests and more.</p>
          <ul>
            <li>
              <Briefcase /> Live internships &amp; client projects
            </li>
            <li>
              <Sparkles /> Interview mastery with real feedback
            </li>
            <li>
              <ShieldCheck /> Study, tests, quizzes &amp; tracking
            </li>
            <li>
              <Check /> Communication &amp; soft-skills lab
            </li>
          </ul>
        </aside>

        <div className="modal-form">
          <button type="button" className="modal-close" onClick={onClose} aria-label="Close">
            <X style={{ width: 18, height: 18 }} />
          </button>

          <div className="tabs" role="tablist">
            <button
              type="button"
              role="tab"
              aria-selected={isLogin}
              className={isLogin ? "active" : ""}
              onClick={() => switchMode("login")}
            >
              Sign in
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={!isLogin}
              className={!isLogin ? "active" : ""}
              onClick={() => switchMode("register")}
            >
              Create account
            </button>
          </div>

          <h3>{isLogin ? "Welcome back" : "Join Lanos"}</h3>
          <p>
            {isLogin
              ? "Sign in to continue your career journey."
              : "Create your free account — no card required."}
          </p>

          {!isLogin && pendingPlan && (
            <div
              className="form-error"
              style={{
                background: "rgba(194,145,47,.1)",
                borderColor: "rgba(194,145,47,.32)",
                color: "#8a6a1e",
              }}
            >
              <Sparkles />
              <span>
                You'll start on the <strong>{pendingPlan}</strong> plan after sign up.
              </span>
            </div>
          )}

          {error && (
            <div className="form-error" role="alert">
              <ShieldCheck />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={submit} noValidate>
            {!isLogin && (
              <div className="field">
                <label htmlFor="auth-name">Full name</label>
                <input
                  id="auth-name"
                  ref={!isLogin ? focusRef : undefined}
                  className="input"
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Your full name"
                  autoComplete="name"
                />
              </div>
            )}
            <div className="field">
              <label htmlFor="auth-email">Email</label>
              <input
                id="auth-email"
                ref={isLogin ? focusRef : undefined}
                className="input"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                autoComplete="email"
              />
            </div>
            <div className="field">
              <label htmlFor="auth-password">Password</label>
              <input
                id="auth-password"
                className="input"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={isLogin ? "Your password" : "At least 6 characters"}
                autoComplete={isLogin ? "current-password" : "new-password"}
              />
            </div>

            <button type="submit" className="btn btn-primary btn-block" disabled={busy}>
              {busy ? "Please wait…" : isLogin ? "Sign in" : "Create account"}
            </button>
          </form>

          <p className="form-hint">
            {isLogin ? (
              <>
                New to Lanos?{" "}
                <button type="button" onClick={() => switchMode("register")}>
                  Create an account
                </button>
              </>
            ) : (
              <>
                Already have an account?{" "}
                <button type="button" onClick={() => switchMode("login")}>
                  Sign in
                </button>
              </>
            )}
          </p>
        </div>
      </div>
    </div>
  );
}
