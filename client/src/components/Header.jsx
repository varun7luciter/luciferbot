export default function Header({
  isChatView,
  onOpenSidebar,
  onShowMain,
  onShowAbout,
  onShowLogin,
  onShowSignup
}) {
  return (
    <header className={isChatView ? "hidden" : ""}>
      <div className="left-side">
        <button type="button" className="icon-button" onClick={onOpenSidebar} aria-label="Open menu">
          <span className="material-icons icon">menu</span>
        </button>
        <button type="button" className="brand" onClick={onShowMain} aria-label="Go to home">
          <span className="logo-mark">L</span>
          <span className="logo-text">Luciter</span>
        </button>
      </div>
      <nav className="nav-links" aria-label="Primary">
        <button type="button" onClick={onShowAbout}>About</button>
        <button type="button" onClick={onShowAbout}>Help</button>
        <button type="button" onClick={onShowLogin}>Login</button>
        <button type="button" onClick={onShowSignup}>Signup</button>
      </nav>
    </header>
  );
}
