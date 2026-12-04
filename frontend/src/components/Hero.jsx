import { useEffect, useRef, useState } from "react";
import { HERO_IMAGES } from "../lib/content";
import { Arrow, Briefcase, Mic, Star } from "./icons";

const CAPTIONS = [
  { t: "Careers, built in the open", s: "Real projects, real mentors" },
  { t: "Learn together", s: "Peer squads & study circles" },
  { t: "Ace the interview", s: "Mock rounds with rubrics" },
  { t: "Celebrate the offer", s: "Placement support that lasts" },
];

export default function Hero({ onJoin }) {
  const [index, setIndex] = useState(0);
  const paused = useRef(false);

  useEffect(() => {
    const id = setInterval(() => {
      if (!paused.current) setIndex((i) => (i + 1) % HERO_IMAGES.length);
    }, 3800);
    return () => clearInterval(id);
  }, []);

  return (
    <section className="hero" id="top">
      <div className="container hero-grid">
        <div className="hero-copy">
          <span className="eyebrow">
            <span className="eyebrow-dot" />
            Career intelligence platform
          </span>
          <h1 className="hero-title">
            Launch your tech career with <span className="grad-text">Lanos</span>.
          </h1>
          <p className="hero-sub">
            Live internships, interview mastery, study &amp; quizzes and communication
            skills — everything you need to go from learner to hired, guided by real mentors.
          </p>
          <div className="hero-cta">
            <button type="button" className="btn btn-primary" onClick={onJoin}>
              Start free today
              <Arrow />
            </button>
            <a className="btn btn-ghost" href="#programs">
              Explore programmes
            </a>
          </div>
          <div className="hero-stats">
            <div className="hero-stat">
              <strong>5k+</strong>
              <span>Careers shaped</span>
            </div>
            <div className="hero-stat">
              <strong>40+</strong>
              <span>Live client projects</span>
            </div>
            <div className="hero-stat">
              <strong style={{ display: "flex", alignItems: "center", gap: 6 }}>
                4.9 <Star style={{ width: 18, height: 18, color: "var(--gold)" }} />
              </strong>
              <span>Learner rating</span>
            </div>
          </div>
        </div>

        <div className="hero-visual">
          <div
            className="carousel"
            onMouseEnter={() => (paused.current = true)}
            onMouseLeave={() => (paused.current = false)}
          >
            {HERO_IMAGES.map((img, i) => (
              <div
                key={img.src}
                className={`carousel-slide ${i === index ? "active" : ""}`}
                aria-hidden={i === index ? undefined : true}
              >
                <img src={img.src} alt={img.alt} loading={i === 0 ? "eager" : "lazy"} />
              </div>
            ))}
            <div className="carousel-caption">
              <div>
                <h4>{CAPTIONS[index].t}</h4>
                <p>{CAPTIONS[index].s}</p>
              </div>
              <div className="carousel-dots" role="tablist" aria-label="Hero images">
                {HERO_IMAGES.map((img, i) => (
                  <button
                    key={img.src}
                    type="button"
                    role="tab"
                    aria-selected={i === index}
                    aria-label={`Show image ${i + 1}`}
                    className={`carousel-dot ${i === index ? "active" : ""}`}
                    onClick={() => setIndex(i)}
                  />
                ))}
              </div>
            </div>
          </div>

          <div className="float-badge one">
            <span className="fb-icon" style={{ background: "var(--crimson-soft)", color: "var(--crimson)" }}>
              <Briefcase style={{ width: 19, height: 19 }} />
            </span>
            <div>
              <strong>Live internship</strong>
              <span>Real client work</span>
            </div>
          </div>

          <div className="float-badge two">
            <span className="fb-icon" style={{ background: "rgba(123,92,255,.14)", color: "var(--violet)" }}>
              <Mic style={{ width: 19, height: 19 }} />
            </span>
            <div>
              <strong>Mock interviews</strong>
              <span>Instant feedback</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
