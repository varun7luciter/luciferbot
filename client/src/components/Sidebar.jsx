export default function Sidebar({
  isOpen,
  history,
  onClose,
  onSelectHistory,
  onClearHistory
}) {
  return (
    <aside id="chatSidebar" className={isOpen ? "show" : ""} aria-hidden={!isOpen}>
      <div className="sidebar-header">
        <button type="button" className="icon-button" onClick={onClose} aria-label="Close sidebar">
          <span className="material-icons icon">arrow_back</span>
        </button>
        <h2>Luciter</h2>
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
                >
                  {message}
                </button>
              </div>
            ))
          )}
        </div>
      </div>
      <div className="bottom-account">
        <p>Account</p>
      </div>
    </aside>
  );
}
