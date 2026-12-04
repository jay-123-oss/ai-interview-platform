import { COMPANY, FOUNDER } from "../lib/content";
import { Globe, LinkedIn, Mail } from "./icons";
import Reveal from "./Reveal";

export default function Founder() {
  return (
    <section className="section founder" id="founder">
      <div className="container founder-grid">
        <Reveal className="founder-media">
          <div className="founder-frame">
            <img src={FOUNDER.image} alt={`${FOUNDER.name}, ${FOUNDER.role} of ${COMPANY.name}`} />
            <div className="founder-tag">
              <strong>{FOUNDER.name}</strong>
              <span>
                {FOUNDER.role} · {COMPANY.name}
              </span>
            </div>
          </div>
          <div className="founder-badge">
            <strong>{COMPANY.founded}</strong>
            <span>Since</span>
          </div>
        </Reveal>

        <Reveal className="founder-body" delay={80}>
          <span className="eyebrow">
            <span className="eyebrow-dot" />
            Meet the founder
          </span>
          <div className="founder-role">
            {FOUNDER.name} — {FOUNDER.role}
          </div>
          <h2 className="founder-name">Building careers, not just courses.</h2>
          <p className="founder-sub">{FOUNDER.subRole}</p>

          <div className="founder-bio">
            {FOUNDER.bio.map((para) => (
              <p key={para.slice(0, 24)}>{para}</p>
            ))}
          </div>

          <blockquote className="founder-quote">“{FOUNDER.quote}”</blockquote>

          <div className="founder-stats">
            {FOUNDER.stats.map((stat) => (
              <div className="founder-stat" key={stat.label}>
                <strong>{stat.value}</strong>
                <span>{stat.label}</span>
              </div>
            ))}
          </div>

          <div className="socials">
            <a
              href="https://www.linkedin.com/in/pavan-karoliya-6382a2368/"
              target="_blank"
              rel="noreferrer"
              aria-label="Pavan Karoliya on LinkedIn"
            >
              <LinkedIn />
            </a>
            <a href={`mailto:${COMPANY.email}`} aria-label="Email the founder">
              <Mail />
            </a>
            <a
              href={`https://${COMPANY.website}`}
              target="_blank"
              rel="noreferrer"
              aria-label={`${COMPANY.name} website`}
            >
              <Globe />
            </a>
          </div>
        </Reveal>
      </div>
    </section>
  );
}
