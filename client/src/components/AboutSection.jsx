export default function AboutSection({ isActive }) {
  return (
    <section className={`about-section ${isActive ? "active" : ""}`} id="about-content">
      <div className="container">
        <div className="section">
          <h1>About</h1>
          <p>
            Luciter is a conversational AI with personality. It is built to be smart,
            safe, and seriously helpful. It is the kind of AI that delivers results with
            clarity and precision.
          </p>
        </div>
        <div className="section">
          <h1>What We Do</h1>
          <p>
            Luciter connects with users in a natural, helpful way. Whether you want quick
            answers or deeper conversation, Luciter is ready to help.
          </p>
        </div>
        <div className="section">
          <h1>Why We Exist</h1>
          <p>
            Conversation should feel human. We built Luciter to strike the balance:
            thoughtful, useful, and fast without feeling robotic.
          </p>
        </div>
        <div className="section">
          <h1>Our Vision</h1>
          <p>
            We see a future where AI is seamlessly woven into daily life, supportive,
            ethical, and sharp when it counts.
          </p>
        </div>
        <div className="section">
          <h1>Our Values</h1>
          <ul>
            <li>Accessibility</li>
            <li>Transparency</li>
            <li>Empathy</li>
            <li>Innovation</li>
          </ul>
        </div>
        <div className="section" id="helpSection">
          <h1>Help</h1>
          <p>
            For enquiries contact:
            <br />
            helpdesk@luciter.ai
          </p>
        </div>
      </div>
    </section>
  );
}
