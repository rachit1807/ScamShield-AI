import { useEffect, useState } from "react";
import { ArrowUpRight, Globe2, Menu, Moon, ShieldCheck, Sun, X } from "lucide-react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import logo from "../assets/logo.svg";
import { useSession } from "../context/Session";

const links = [
  ["/analyze", "Analyzer"],
  ["/trending", "Trending Scams"],
  ["/library", "Scam Library"],
  ["/quiz", "Quiz"],
];

export function Brand() {
  return (
    <Link className="brand" to="/" aria-label="ScamShield AI home">
      <img src={logo} alt="" width="38" height="38" />
      <span>
        ScamShield<span className="brand-ai"> AI</span>
      </span>
    </Link>
  );
}

export function Layout() {
  const { user, language, setLanguage, theme, setTheme } = useSession();
  const [open, setOpen] = useState(false);
  const location = useLocation();

  useEffect(() => {
    setOpen(false);
    window.scrollTo(0, 0);
  }, [location.pathname]);

  return (
    <>
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <header className="site-header">
        <div className="shell navbar">
          <Brand />
          <nav
            id="primary-nav"
            className={open ? "nav-links is-open" : "nav-links"}
            aria-label="Main navigation"
          >
            {links.map(([path, label]) => (
              <NavLink key={path} to={path}>
                {label}
              </NavLink>
            ))}
            <div className="mobile-auth">
              <Link to={user ? "/dashboard" : "/login"}>{user ? "Dashboard" : "Sign in"}</Link>
            </div>
          </nav>
          <div className="nav-actions">
            <button
              className="icon-button language"
              type="button"
              onClick={() => setLanguage(language === "en" ? "hi" : "en")}
              aria-label={
                language === "en"
                  ? "Switch explanations to Hindi"
                  : "Switch explanations to English"
              }
            >
              <Globe2 size={17} /> {language === "en" ? "EN" : "हि"}
            </button>
            <button
              className="icon-button"
              type="button"
              onClick={() => setTheme(theme === "light" ? "dark" : "light")}
              aria-label={theme === "light" ? "Use dark mode" : "Use light mode"}
            >
              {theme === "light" ? <Moon size={18} /> : <Sun size={18} />}
            </button>
            <div className="desktop-auth">
              {user ? (
                <Link className="button primary compact" to="/dashboard">
                  Dashboard
                </Link>
              ) : (
                <>
                  <Link className="plain-link" to="/login">
                    Sign in
                  </Link>
                  <Link className="button primary compact" to="/register">
                    Sign up
                  </Link>
                </>
              )}
            </div>
            <button
              className="icon-button menu-toggle"
              onClick={() => setOpen(!open)}
              aria-label={open ? "Close menu" : "Open menu"}
              aria-expanded={open}
              aria-controls="primary-nav"
            >
              {open ? <X size={21} /> : <Menu size={21} />}
            </button>
          </div>
        </div>
      </header>
      <main id="main">
        <Outlet />
      </main>
      <footer className="site-footer">
        <div className="shell footer-inner">
          <div>
            <Brand />
            <p>Scam risk guidance for people in India.</p>
          </div>
          <nav aria-label="Footer navigation">
            <Link to="/privacy">Privacy</Link>
            <Link to="/library">Scam Library</Link>
            <a href="https://cybercrime.gov.in/" target="_blank" rel="noreferrer">
              Report cybercrime <ArrowUpRight size={15} />
            </a>
          </nav>
        </div>
        <div className="shell footer-note">
          <ShieldCheck size={16} /> ScamShield provides guidance. Results carry no guarantee and do
          not constitute legal advice.
        </div>
      </footer>
    </>
  );
}

export function PageHeading({ icon: Icon, tag, title, children }) {
  return (
    <header className="page-heading">
      {tag && (
        <span className="eyebrow">
          {Icon && <Icon size={16} />} {tag}
        </span>
      )}
      <h1>{title}</h1>
      {children && <p>{children}</p>}
    </header>
  );
}

export function LoadState({ pending, error, children }) {
  if (pending)
    return (
      <div className="skeleton" role="status">
        <span className="sr-only">Loading…</span>
        <i />
        <i />
        <i />
      </div>
    );
  if (error)
    return (
      <p className="error-panel" role="alert">
        {error}
      </p>
    );
  return children;
}

export function Pager({ offset, pageSize, total, update }) {
  if (total <= pageSize) return null;
  return (
    <div className="pager">
      <button
        className="button secondary compact"
        disabled={!offset}
        onClick={() => update(Math.max(0, offset - pageSize))}
      >
        Previous
      </button>
      <span>
        {offset + 1}–{Math.min(offset + pageSize, total)} of {total}
      </span>
      <button
        className="button secondary compact"
        disabled={offset + pageSize >= total}
        onClick={() => update(offset + pageSize)}
      >
        Next
      </button>
    </div>
  );
}

export function NotFound() {
  const navigate = useNavigate();
  return (
    <div className="shell page">
      <PageHeading title="Page unavailable">
        The address may have changed or the page may have been removed.
      </PageHeading>
      <button className="button primary" onClick={() => navigate("/")}>
        Go home
      </button>
    </div>
  );
}
