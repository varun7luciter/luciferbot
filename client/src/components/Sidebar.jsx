export default function Sidebar({
  isOpen,
  history,
  onClose,
  onSelectHistory,
  onClearHistory
}) {
  const trimPreview = (value) => {
    const text = String(value || "").trim();
    if (text.length <= 78) {
      return text;
    }
    return `${text.slice(0, 75)}...`;
  };

  return (
    <aside id="chatSidebar" className={isOpen ? "show" : ""} aria-hidden={!isOpen}>
      <div className="sidebar-header">
        <button type="button" className="icon-button" onClick={onClose} aria-label="Close sidebar">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M15 5l-7 7 7 7" />
            <path d="M9 12h11" />
          </svg>
        </button>
        <h2>Luciter Console</h2>
      </div>
      <div className="sidebar-content">
        <div className="sidebar-row">
          <p className="sidebar-title">History</p>
          <button type="button" className="clear-history" onClick={onClearHistory}>
            Clear
          </button>
        </div>
        <div id="chatHistory">
          {history.length === 0 ? (
            <p className="muted">No previous messages.</p>
          ) : (
            history.map((message, index) => (
              <div key={`${message}-${index}`} className="history-item">
                <button
                  type="button"
                  className="history-link"
                  onClick={() => onSelectHistory(message)}
                  title={message}
                >
                  {trimPreview(message)}
                </button>
              </div>
            ))
          )}
        </div>
      </div>
      <div className="bottom-account">
        <p>Workspace memory is stored by session.</p>
      </div>
    </aside>
  );
}
