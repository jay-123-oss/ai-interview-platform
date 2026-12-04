import { useState } from "react";
import { PROGRAM_CARDS } from "../lib/content";
import { ArrowUpRight, Check } from "./icons";
import Reveal from "./Reveal";

const HEIGHTS = [26, 2, 16, 40];

export default function HangingCards() {
  const [flipped, setFlipped] = useState(() => new Set());

  const toggle = (id) => {
    setFlipped((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  return (
    <section className="section programs" id="programs">
      <div className="container">
        <Reveal className="section-head">
          <span className="eyebrow">
            <span className="eyebrow-dot" />
            Our programmes
          </span>
          <h2 className="section-title">
            Meet the programmes <br />
            <span className="text-crimson">behind your growth.</span>
          </h2>
          <p className="section-sub">
            Four pillars, one outcome — a career you're proud of. Hover to bring a card to
            rest, then tap it to see what's inside.
          </p>
        </Reveal>

        <div className="cards-stage">
          <svg className="wire-svg" viewBox="0 0 1200 60" preserveAspectRatio="none" aria-hidden="true">
            <path d="M0,14 C300,44 900,44 1200,14" />
          </svg>

          <div className="hang-grid">
            {PROGRAM_CARDS.map((card, i) => {
              const isFlipped = flipped.has(card.id);
              return (
                <Reveal key={card.id} delay={i * 90}>
                  <div className="hang" style={{ "--h": `${HEIGHTS[i]}px` }}>
                    <span className="clip" aria-hidden="true" />
                    <button
                      type="button"
                      className={`hang-card ${isFlipped ? "flipped" : ""}`}
                      style={{ "--delay": `${i * 0.45}s`, "--swing": `${5.5 + i * 0.4}s` }}
                      onClick={() => toggle(card.id)}
                      aria-pressed={isFlipped}
                      aria-label={`${card.name}. ${isFlipped ? "Show summary" : "Show details"}`}
                    >
                      <div className="hang-inner">
                        <div className="hang-face hang-front">
                          <div className="hang-top">
                            <span>{card.eyebrow}</span>
                            <span className="hang-code">{card.code}</span>
                          </div>
                          <div className="hang-img">
                            <img src={card.image} alt={card.name} loading="lazy" />
                          </div>
                          <div className="hang-name">{card.name}</div>
                          <div className="hang-role">{card.role}</div>
                          <div className="hang-foot">
                            <span>Explore</span>
                            <span className="round-arrow" aria-hidden="true">
                              <ArrowUpRight style={{ width: 15, height: 15 }} />
                            </span>
                          </div>
                        </div>

                        <div className="hang-face hang-back">
                          <h4>{card.backTitle}</h4>
                          <p>{card.backText}</p>
                          <ul>
                            {card.points.map((point) => (
                              <li key={point}>
                                <Check style={{ width: 13, height: 13, color: "#ff8fa3", flex: "none" }} />
                                {point}
                              </li>
                            ))}
                          </ul>
                          <span className="back-tag">Tap to flip back</span>
                        </div>
                      </div>
                    </button>
                  </div>
                </Reveal>
              );
            })}
          </div>

          <Reveal className="cards-hint" delay={120}>
            Hover to shimmer · Tap a card to flip
          </Reveal>
        </div>
      </div>
    </section>
  );
}
