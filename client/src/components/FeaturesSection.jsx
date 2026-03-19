export default function FeaturesSection({ isActive }) {
  const featureItems = [
    {
      title: "Adaptive Conversations",
      badge: "Context",
      copy: "Keeps responses natural and aware of prior chat history for better continuity."
    },
    {
      title: "Coding Assistant",
      badge: "Build",
      copy: "Generate, refactor, and debug production-grade code across common languages."
    },
    {
      title: "Writing Studio",
      badge: "Write",
      copy: "Draft reports, summarize complex documents, and improve clarity instantly."
    },
    {
      title: "Translation Layer",
      badge: "Language",
      copy: "Translate content while keeping tone, intent, and context intact."
    },
    {
      title: "Dataset Analysis",
      badge: "Data",
      copy: "Upload CSV files and get insights, trends, and interpretation suggestions."
    },
    {
      title: "Image Generation",
      badge: "Vision",
      copy: "Generate images from prompts with built-in fallback support for reliability."
    }
  ];

  return (
    <section className={`features ${isActive ? "active" : ""}`}>
      {featureItems.map((item) => (
        <article key={item.title} className="feature-box">
          <span className="feature-badge">{item.badge}</span>
          <h2>{item.title}</h2>
          <p>{item.copy}</p>
        </article>
      ))}
    </section>
  );
}
