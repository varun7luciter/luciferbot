export default function Header({
  isChatView,
  onOpenSidebar,
  onShowMain,
  onShowAbout,
  onShowLogin,
  onShowSignup
}) {
  return (
    <header className={`site-header ${isChatView ? "hidden" : ""}`}>
      <div className="left-side">
        <button type="button" className="icon-button" onClick={onOpenSidebar} aria-label="Open menu">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M4 7h16" />
            <path d="M4 12h16" />
            <path d="M4 17h16" />
          </svg>
        </button>
        <button type="button" className="brand" onClick={onShowMain} aria-label="Go to home">
          <span className="logo-mark">L</span>
          <span className="logo-text">Luciter</span>
        </button>
      </div>
      <nav className="nav-links" aria-label="Primary">
        <button type="button" onClick={onShowAbout}>About</button>
        <button type="button" onClick={onShowAbout}>Support</button>
        <button type="button" onClick={onShowLogin}>Login</button>
        <button type="button" className="nav-accent" onClick={onShowSignup}>Create Account</button>
      </nav>
    </header>
  );
}
