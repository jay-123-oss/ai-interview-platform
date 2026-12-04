import { useState } from "react";
import { PLANS } from "../lib/content";
import { Check, Gem, Star, ShieldCheck } from "./icons";
import Reveal from "./Reveal";

const ICONS = {
  silver: ShieldCheck,
  gold: Star,
  diamond: Gem,
};

function money(value) {
  return value.toLocaleString("en-IN");
}

export default function Plans({ onChoose, user }) {
  const [billing, setBilling] = useState("monthly");

  return (
    <section className="section membership" id="membership">
      <div className="container">
        <Reveal className="section-head center">
          <span className="eyebrow">
            <span className="eyebrow-dot" />
            Followship membership
          </span>
          <h2 className="section-title">One membership. Every skill.</h2>
          <p className="section-sub">
            Choose a plan and unlock internships, all study material, interviews, tests,
            quizzes and communication training — all in one place.
          </p>
        </Reveal>

        <Reveal className="plans-toolbar">
          <div className="toggle" role="group" aria-label="Billing period">
            <button
              type="button"
              className={billing === "monthly" ? "active" : ""}
              onClick={() => setBilling("monthly")}
            >
              Monthly
            </button>
            <button
              type="button"
              className={billing === "yearly" ? "active" : ""}
              onClick={() => setBilling("yearly")}
            >
              Yearly <span className="save">2 months free</span>
            </button>
          </div>
        </Reveal>

        <div className="plan-grid">
          {PLANS.map((plan, i) => {
            const Icon = ICONS[plan.tone];
            const price = billing === "monthly" ? plan.monthly : plan.yearly;
            const active = user && user.plan === plan.name;
            return (
              <Reveal
                key={plan.id}
                delay={i * 90}
                className={`plan ${plan.popular ? "featured" : ""}`}
              >
                {plan.popular && <span className="plan-badge">Most popular</span>}
                <div className="plan-head">
                  <span className={`plan-icon tone-${plan.tone}`}>
                    <Icon style={{ width: 22, height: 22 }} />
                  </span>
                  <div>
                    <div className="plan-name">{plan.name}</div>
                    <div className="plan-tagline">{plan.tagline}</div>
                  </div>
                </div>

                <div className="plan-price">
                  <span className="amount">₹{money(price)}</span>
                  <span className="period">/{billing === "monthly" ? "mo" : "yr"}</span>
                </div>
                <div className="plan-yearly-note">
                  {billing === "monthly"
                    ? `Billed monthly · cancel anytime`
                    : `≈ ₹${money(Math.round(plan.yearly / 12))}/mo billed yearly`}
                </div>

                <ul className="plan-features">
                  {plan.features.map((feature) => (
                    <li key={feature}>
                      <span className="check">
                        <Check />
                      </span>
                      {feature}
                    </li>
                  ))}
                </ul>

                <button
                  type="button"
                  className={`btn ${plan.popular ? "btn-primary" : "btn-dark"}`}
                  onClick={() => onChoose(plan)}
                  disabled={active}
                >
                  {active ? "Your current plan" : plan.cta}
                </button>
              </Reveal>
            );
          })}
        </div>

        <Reveal className="plans-foot">
          All plans include community access and a 7-day money-back guarantee. Prices in INR.
        </Reveal>
      </div>
    </section>
  );
}
