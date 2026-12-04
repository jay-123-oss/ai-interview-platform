import { Arrow } from "./icons";
import Reveal from "./Reveal";

export default function CtaBanner({ onJoin }) {
  return (
    <section className="cta-banner">
      <div className="container">
        <Reveal className="cta-card">
          <h2>Your next chapter starts today.</h2>
          <p>
            Join thousands of learners turning skills into offers with Lanos. Create a free
            account and pick your plan in minutes.
          </p>
          <div className="cta-actions">
            <button type="button" className="btn btn-white" onClick={onJoin}>
              Create free account
              <Arrow />
            </button>
            <a className="btn btn-outline-white" href="#membership">
              Compare plans
            </a>
          </div>
        </Reveal>
      </div>
    </section>
  );
}
