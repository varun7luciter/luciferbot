import { useState } from "react";
import Header from "./components/Header.jsx";
import Sidebar from "./components/Sidebar.jsx";
import MainSection from "./components/MainSection.jsx";
import FeaturesSection from "./components/FeaturesSection.jsx";
import AboutSection from "./components/AboutSection.jsx";
import Footer from "./components/Footer.jsx";
import AuthModal from "./components/AuthModal.jsx";
import ChatSection from "./components/ChatSection.jsx";
import { loginUser, signupUser } from "./services/api.js";

const VIEWS = {
  MAIN: "main",
  ABOUT: "about",
  LOGIN: "login",
  SIGNUP: "signup",
  CHAT: "chat"
};

const loadHistory = () => {
  try {
    const stored =
      localStorage.getItem("luciterChatHistory") || localStorage.getItem("luciferChatHistory");
    return stored ? JSON.parse(stored) : [];
  } catch {
    return [];
  }
};

const saveHistory = (history) => {
  localStorage.setItem("luciterChatHistory", JSON.stringify(history));
};

export default function App() {
  const [view, setView] = useState(VIEWS.MAIN);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [history, setHistory] = useState(loadHistory);
  const [prefillMessage, setPrefillMessage] = useState("");
  const [authError, setAuthError] = useState("");
  const [authLoading, setAuthLoading] = useState(false);

  const isChatView = view === VIEWS.CHAT;

  const switchView = (nextView) => {
    setAuthError("");
    setView(nextView);
  };

  const handleAddHistory = (message) => {
    const next = [...history, message];
    setHistory(next);
    saveHistory(next);
  };

  const handleClearHistory = () => {
    setHistory([]);
    saveHistory([]);
  };

  const handleSelectHistory = (message) => {
    setPrefillMessage(message);
    switchView(VIEWS.CHAT);
    setSidebarOpen(false);
  };

  const handleLogin = async ({ email, password }) => {
    setAuthError("");
    setAuthLoading(true);
    try {
      await loginUser({ email, password });
      switchView(VIEWS.CHAT);
    } catch (error) {
      setAuthError(error.message || "Login failed.");
    } finally {
      setAuthLoading(false);
    }
  };

  const handleSignup = async ({ name, email, password, confirmPassword }) => {
    setAuthError("");
    setAuthLoading(true);
    try {
      await signupUser({ name, email, password, confirmPassword });
      switchView(VIEWS.CHAT);
    } catch (error) {
      setAuthError(error.message || "Signup failed.");
    } finally {
      setAuthLoading(false);
    }
  };

  const primaryNav = {
    onShowMain: () => switchView(VIEWS.MAIN),
    onShowAbout: () => switchView(VIEWS.ABOUT),
    onShowLogin: () => switchView(VIEWS.LOGIN),
    onShowSignup: () => switchView(VIEWS.SIGNUP),
    onShowChat: () => switchView(VIEWS.CHAT),
    onOpenSidebar: () => setSidebarOpen(true)
  };

  return (
    <div className="app-shell">
      <Header isChatView={isChatView} {...primaryNav} />
      <Sidebar
        isOpen={sidebarOpen}
        history={history}
        onClose={() => setSidebarOpen(false)}
        onSelectHistory={handleSelectHistory}
        onClearHistory={handleClearHistory}
      />
      <div
        className={`sidebar-backdrop ${sidebarOpen ? "show" : ""}`}
        onClick={() => setSidebarOpen(false)}
        aria-hidden={!sidebarOpen}
      />

      <main>
        <MainSection isActive={view === VIEWS.MAIN} onTryChat={primaryNav.onShowChat} />
        <FeaturesSection isActive={view === VIEWS.MAIN} />
        <AboutSection isActive={view === VIEWS.ABOUT} />
        <Footer isActive={view === VIEWS.MAIN} />

        <AuthModal
          view={view}
          isLoading={authLoading}
          errorMessage={authError}
          onClose={() => switchView(VIEWS.MAIN)}
          onSwitchToLogin={() => switchView(VIEWS.LOGIN)}
          onSwitchToSignup={() => switchView(VIEWS.SIGNUP)}
          onLogin={handleLogin}
          onSignup={handleSignup}
        />

        <ChatSection
          isActive={isChatView}
          onOpenSidebar={() => setSidebarOpen(true)}
          onExit={() => switchView(VIEWS.MAIN)}
          onAddHistory={handleAddHistory}
          prefillMessage={prefillMessage}
        />
      </main>
    </div>
  );
}
