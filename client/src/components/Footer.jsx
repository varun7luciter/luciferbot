export default function Footer({ isActive }) {
  return (
    <footer className={`site-footer ${isActive ? "" : "hidden"}`}>
      <div>
        <h3>Explore</h3>
        <a href="#about-content">About</a>
        <a href="#helpSection">Support</a>
        <a href="#chat-section">Chat Workspace</a>
      </div>
      <div>
        <h3>Build</h3>
        <a href="https://react.dev/" target="_blank" rel="noreferrer">React</a>
        <a href="https://flask.palletsprojects.com/" target="_blank" rel="noreferrer">Flask</a>
        <a href="https://www.mongodb.com/" target="_blank" rel="noreferrer">MongoDB</a>
      </div>
      <div>
        <h3>Project</h3>
        <a href="https://vite.dev/" target="_blank" rel="noreferrer">Vite</a>
        <a href="https://pypi.org/project/python-dotenv/" target="_blank" rel="noreferrer">dotenv</a>
        <a href="https://pymongo.readthedocs.io/" target="_blank" rel="noreferrer">PyMongo</a>
      </div>
      <div>
        <h3>Contact</h3>
        <a href="mailto:support@luciter.ai">support@luciter.ai</a>
        <a href="mailto:hello@luciter.ai">hello@luciter.ai</a>
        <p className="footer-note">Luciter AI Assistant Platform</p>
      </div>
    </footer>
  );
}
