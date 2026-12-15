import { useState } from "react";
import { ArrowRight, LockKeyhole, LogOut, ShieldCheck } from "lucide-react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { PageHeading } from "../components/Layout";
import { useSession } from "../context/Session";

export function AuthPage({ mode }) {
  const register = mode === "register";
  const { user, signIn } = useSession();
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  if (user) return <Navigate to="/dashboard" replace />;

  async function submit(event) {
    event.preventDefault();
    const body = Object.fromEntries(new FormData(event.currentTarget));
    setError("");
    setBusy(true);
    try {
      await signIn(mode, body);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="shell page narrow">
      <PageHeading
        icon={ShieldCheck}
        tag="ScamShield account"
        title={register ? "Create an account" : "Welcome back"}
      >
        {register
          ? "Save your scans and contribute to the community feed."
          : "Sign in to view your dashboard and scan history."}
      </PageHeading>
      <form className="card account-form" onSubmit={submit}>
        {register && (
          <div className="field">
            <label htmlFor="account-name">Name</label>
            <input
              name="name"
              id="account-name"
              autoComplete="name"
              minLength={2}
              maxLength={80}
              required
            />
          </div>
        )}
        <div className="field">
          <label htmlFor="account-email">Email</label>
          <input
            name="email"
            type="email"
            id="account-email"
            autoComplete="email"
            maxLength={254}
            required
          />
        </div>
        <div className="field">
          <label htmlFor="account-password">Password</label>
          <input
            name="password"
            id="account-password"
            type="password"
            autoComplete={register ? "new-password" : "current-password"}
            minLength={12}
            maxLength={72}
            aria-describedby={register ? "password-help" : undefined}
            required
          />
          {register && <small id="password-help">Use at least 12 characters.</small>}
        </div>
        {error && (
          <p className="error-panel" role="alert">
            {error}
          </p>
        )}
        <button className="button primary" disabled={busy}>
          {busy ? "Please wait…" : register ? "Create account" : "Sign in"} <ArrowRight size={17} />
        </button>
        <p>
          {register ? "Already have an account?" : "New to ScamShield?"}{" "}
          <Link className="text-button" to={register ? "/login" : "/register"}>
            {register ? "Sign in" : "Create an account"}
          </Link>
        </p>
        <Link className="text-button" to="/analyze">
          Continue as a guest
        </Link>
      </form>
    </div>
  );
}

export function Profile() {
  const { user, signOut, notify } = useSession();
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  async function logout() {
    setBusy(true);
    try {
      await signOut();
      navigate("/", { replace: true });
    } catch (error) {
      notify(error.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <PageHeading title="Profile">Manage your current session.</PageHeading>
      <section className="card profile-card">
        <h2>{user.name}</h2>
        <p>{user.email}</p>
        <span className="pill safe">{user.admin ? "Moderator" : "Member"}</span>
        <div>
          <button className="button secondary" disabled={busy} onClick={logout}>
            <LogOut size={17} /> Sign out
          </button>
        </div>
      </section>
    </>
  );
}

export function Privacy() {
  return (
    <div className="shell page narrow">
      <PageHeading icon={LockKeyhole} tag="Privacy" title="What ScamShield stores" />
      <div className="card prose">
        <h2>Guest scans</h2>
        <p>
          Guest scans have no history. Submitted text is processed to produce your result.
          Screenshots are processed for text and discarded.
        </p>
        <h2>Account history</h2>
        <p>
          When signed in, your account stores the submitted message, URL or extracted screenshot
          text and result. You can search, export or delete those entries from History.
        </p>
        <h2>Feedback and reports</h2>
        <p>
          Sending feedback stores a redacted copy of your scan for review. When you report a scam,
          the redacted text goes to moderation and may appear on the public feed. Automatic
          redaction can miss personal details, so only report content you are comfortable sharing
          after redaction.
        </p>
        <h2>Links and sharing</h2>
        <p>
          The scanner never opens submitted links. Sharing a summary excludes your submitted text. A
          printed result can contain the original text you scanned.
        </p>
      </div>
    </div>
  );
}
