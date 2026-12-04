import { COMPANY } from "../lib/content";
import { Globe, Heart, LinkedIn, Mail, MapPin } from "./icons";

export default function Footer() {
  const year = new Date().getFullYear();

  return (
    <footer className="footer">
      <div className="container">
        <div className="footer-grid">
          <div className="footer-brand">
            <div className="brand">
              <span className="brand-mark">L</span>
              <span>
                LANOS
                <small>IT Solutions</small>
              </span>
            </div>
            <p>{COMPANY.tagline}</p>
            <div className="socials" style={{ marginTop: 20 }}>
              <a
                href="https://www.linkedin.com/company/lanos-it-solutions-private-limited"
                target="_blank"
                rel="noreferrer"
                aria-label="Lanos on LinkedIn"
              >
                <LinkedIn />
              </a>
              <a href={`mailto:${COMPANY.email}`} aria-label="Email Lanos">
                <Mail />
              </a>
              <a
                href={`https://${COMPANY.website}`}
                target="_blank"
                rel="noreferrer"
                aria-label="Lanos website"
              >
                <Globe />
              </a>
            </div>
          </div>

          <div className="footer-col">
            <h5>Programmes</h5>
            <ul>
              <li>
                <a href="#programs">Live Internships</a>
              </li>
              <li>
                <a href="#programs">Interview Mastery</a>
              </li>
              <li>
                <a href="#programs">Study &amp; Quizzes</a>
              </li>
              <li>
                <a href="#programs">Communication Lab</a>
              </li>
            </ul>
          </div>

          <div className="footer-col">
            <h5>Company</h5>
            <ul>
              <li>
                <a href="#founder">Founder</a>
              </li>
              <li>
                <a href="#membership">Membership</a>
              </li>
              <li>
                <a href="#visit">Visit us</a>
              </li>
              <li>
                <a href="#top">Back to top</a>
              </li>
            </ul>
          </div>

          <div className="footer-col">
            <h5>Contact</h5>
            <ul className="footer-contact">
              <li>
                <MapPin />
                <span>
                  {COMPANY.city}, {COMPANY.state}
                </span>
              </li>
              <li>
                <Mail />
                <span>{COMPANY.email}</span>
              </li>
              <li>
                <Globe />
                <span>{COMPANY.website}</span>
              </li>
            </ul>
          </div>
        </div>

        <div className="footer-bottom">
          <span>
            © {year} {COMPANY.legal}. All rights reserved.
          </span>
          <span className="made">
            Made with <Heart style={{ width: 14, height: 14, color: "var(--crimson)" }} /> in
            Sagar
          </span>
        </div>
      </div>
    </footer>
  );
}
