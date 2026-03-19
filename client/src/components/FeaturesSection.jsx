export default function FeaturesSection({ isActive }) {
  return (
    <section className={`features ${isActive ? "active" : ""}`}>
      <div className="feature-box">
        <h2>Conversational AI</h2>
        <p>Context-aware natural conversation with a friendly assistant personality.</p>
      </div>
      <div className="feature-box">
        <h2>Coding + Writing</h2>
        <p>Generate code, debug issues, draft reports, summarize, and improve grammar.</p>
      </div>
      <div className="feature-box">
        <h2>Data + Vision</h2>
        <p>Analyze CSV datasets, translate languages, and generate images from prompts.</p>
      </div>
    </section>
  );
}
