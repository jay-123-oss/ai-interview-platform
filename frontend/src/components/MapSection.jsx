import { COMPANY } from "../lib/content";
import { ArrowUpRight, Clock, Mail, MapPin } from "./icons";
import Reveal from "./Reveal";

export default function MapSection() {
  return (
    <section className="section visit" id="visit">
      <div className="container">
        <Reveal className="section-head">
          <span className="eyebrow">
            <span className="eyebrow-dot" />
            Visit us
          </span>
          <h2 className="section-title">Come say hello.</h2>
          <p className="section-sub">
            We're based in Sagar, Madhya Pradesh. Drop by for a campus tour, a mentor chat or
            to see our live internship teams in action.
          </p>
        </Reveal>

        <Reveal className="map-grid" delay={80}>
          <div className="map-card">
            <h3>{COMPANY.name}</h3>
            <p>{COMPANY.tagline}</p>

            <div className="map-line">
              <span className="mi">
                <MapPin />
              </span>
              <div>
                <strong>Campus</strong>
                <span>
                  {COMPANY.city}, {COMPANY.state}
                </span>
              </div>
            </div>

            <div className="map-line">
              <span className="mi">
                <Clock />
              </span>
              <div>
                <strong>Hours</strong>
                <span>Mon – Sat · 9:00 AM – 6:00 PM</span>
              </div>
            </div>

            <div className="map-line">
              <span className="mi">
                <Mail />
              </span>
              <div>
                <strong>Email</strong>
                <span>{COMPANY.email}</span>
              </div>
            </div>

            <a
              className="btn btn-primary"
              href={COMPANY.mapsLink}
              target="_blank"
              rel="noreferrer"
              style={{ marginTop: 12, alignSelf: "flex-start" }}
            >
              Get directions
              <ArrowUpRight />
            </a>
          </div>

          <div className="map-frame">
            <iframe
              title={`Map to ${COMPANY.name}`}
              src={COMPANY.mapEmbed}
              loading="lazy"
              referrerPolicy="no-referrer-when-downgrade"
              allowFullScreen
            />
          </div>
        </Reveal>
      </div>
    </section>
  );
}
