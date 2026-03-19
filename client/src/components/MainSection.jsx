export default function MainSection({ isActive, onTryChat }) {
  return (
    <section className={`main-section ${isActive ? "active" : ""}`}>
      <div className="hero-surface">
        <p className="eyebrow">Unified AI Workspace</p>
        <h1>Build, write, analyze, and ship with one assistant.</h1>
        <p>
          Luciter routes every prompt to the right intelligence layer so you can move from
          idea to execution without switching tools.
        </p>
        <button type="button" className="try-btn" onClick={onTryChat}>
          Launch Chat
        </button>

        <div className="hero-metrics">
          <article>
            <span>09</span>
            <p>Intent Modules</p>
          </article>
          <article>
            <span>01</span>
            <p>Unified Session Memory</p>
          </article>
          <article>
            <span>24/7</span>
            <p>Always-On Assistant</p>
          </article>
        </div>
      </div>
    </section>
  );
}
