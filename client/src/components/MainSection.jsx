export default function MainSection({ isActive, onTryChat }) {
  return (
    <section className={`main-section ${isActive ? "active" : ""}`}>
      <h1>What Luciter Does</h1>
      <p>
        Luciter is a multi-skill AI assistant for conversation, teaching, coding, writing,
        translation, data analysis, project guidance, and logical problem solving.
      </p>
      <button type="button" className="try-btn" onClick={onTryChat}>
        Try Luciter
      </button>
    </section>
  );
}
