import { useEffect, useState } from "react";
import { NAV_LINKS } from "../lib/content";
import { LogOut, User } from "./icons";

function initials(name) {
  return name
    .split(" ")
    .map((part) => part[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
}

export default function Navbar({ user, onAuth, onLogout }) {
  const [scrolled, setScrolled] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <header className={`nav ${scrolled ? "scrolled" : ""}`}>
      <div className="container nav-inner">
        <a href="#top" className="brand" aria-label="Lanos home">
          <span className="brand-mark">L</span>
          <span>
            LANOS
            <small>IT Solutions</small>
          </span>
        </a>

        <nav className="nav-links" aria-label="Primary">
          {NAV_LINKS.map((link) => (
            <a key={link.href} href={link.href}>
              {link.label}
            </a>
          ))}
        </nav>

        <div className="nav-actions">
          {user ? (
            <div className="nav-user">
              <div className="nav-user-meta">
                <strong>{user.name}</strong>
                <span>{user.plan ? `${user.plan} member` : "Member"}</span>
              </div>
              <span className="avatar" aria-hidden="true">
                {initials(user.name)}
              </span>
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={onLogout}
                aria-label="Sign out"
              >
                <LogOut />
                <span className="hide-sm">Sign out</span>
              </button>
            </div>
          ) : (
            <>
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => onAuth("login")}
              >
                Sign in
              </button>
              <button
                type="button"
                className="btn btn-primary btn-sm"
                onClick={() => onAuth("register")}
              >
                Join now
              </button>
            </>
          )}
          <button
            type="button"
            className="nav-burger"
            aria-label="Toggle menu"
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((v) => !v)}
          >
            <span />
          </button>
        </div>
      </div>

      {menuOpen && (
        <div
          style={{
            borderTop: "1px solid var(--line)",
            background: "var(--paper)",
            padding: "12px 24px 18px",
          }}
        >
          <nav
            style={{ display: "flex", flexDirection: "column", gap: "4px" }}
            aria-label="Mobile"
          >
            {NAV_LINKS.map((link) => (
              <a
                key={link.href}
                href={link.href}
                onClick={() => setMenuOpen(false)}
                style={{ padding: "10px 4px", fontWeight: 500, color: "var(--ink-2)" }}
              >
                {link.label}
              </a>
            ))}
            {!user && (
              <button
                type="button"
                className="btn btn-primary btn-sm"
                style={{ marginTop: "10px" }}
                onClick={() => {
                  setMenuOpen(false);
                  onAuth("register");
                }}
              >
                <User />
                Join now
              </button>
            )}
          </nav>
        </div>
      )}
    </header>
  );
}
