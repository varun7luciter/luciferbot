export default function AboutSection({ isActive }) {
  return (
    <section className={`about-section ${isActive ? "active" : ""}`} id="about-content">
      <div className="container">
        <div className="section intro-panel">
          <p className="eyebrow">About Luciter</p>
          <h1>Engineered for real output, not just conversation.</h1>
          <p>
            Luciter combines intent detection, modular skill handling, and memory-aware
            responses to give teams one dependable assistant across technical and creative work.
          </p>
        </div>

        <div className="about-grid">
          <article className="section">
            <h2>What We Do</h2>
            <p>
              Deliver a single workspace for coding help, writing assistance, translation,
              data analysis, and image generation.
            </p>
          </article>

          <article className="section">
            <h2>Why It Exists</h2>
            <p>
              Teams should not juggle disconnected tools. Luciter keeps workflows focused,
              faster, and easier to maintain.
            </p>
          </article>

          <article className="section">
            <h2>Vision</h2>
            <p>
              Human-centered AI that is practical, transparent, and genuinely useful in
              daily decision making.
            </p>
          </article>

          <article className="section">
            <h2>Core Values</h2>
          <ul>
            <li>Accessibility</li>
            <li>Transparency</li>
            <li>Empathy</li>
            <li>Innovation</li>
          </ul>
          </article>

          <article className="section" id="helpSection">
            <h2>Support</h2>
            <p>
              For project questions and collaboration:
              <br />
              support@luciter.ai
            </p>
          </article>
        </div>
      </div>
    </section>
  );
}
