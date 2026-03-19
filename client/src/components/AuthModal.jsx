import { useState } from "react";

export default function AuthModal({
  view,
  isLoading,
  errorMessage,
  onClose,
  onSwitchToLogin,
  onSwitchToSignup,
  onLogin,
  onSignup
}) {
  const isLogin = view === "login";
  const isSignup = view === "signup";

  const [loginData, setLoginData] = useState({ email: "", password: "" });
  const [signupData, setSignupData] = useState({
    name: "",
    email: "",
    password: "",
    confirmPassword: ""
  });

  if (!isLogin && !isSignup) {
    return null;
  }

  const handleLoginSubmit = (event) => {
    event.preventDefault();
    onLogin(loginData);
  };

  const handleSignupSubmit = (event) => {
    event.preventDefault();
    onSignup(signupData);
  };

  return (
    <div className="form-container active" role="dialog" aria-modal="true">
      <div className="form-content">
        <button type="button" className="icon-button form-back" onClick={onClose} aria-label="Back">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M15 5l-7 7 7 7" />
            <path d="M9 12h11" />
          </svg>
        </button>

        {isLogin ? (
          <form className="form-view active" onSubmit={handleLoginSubmit}>
            <h1>Login</h1>
            <input
              type="email"
              className="input-field"
              placeholder="Email"
              required
              value={loginData.email}
              onChange={(event) =>
                setLoginData({ ...loginData, email: event.target.value })
              }
            />
            <input
              type="password"
              className="input-field"
              placeholder="Password"
              required
              value={loginData.password}
              onChange={(event) =>
                setLoginData({ ...loginData, password: event.target.value })
              }
            />
            {errorMessage ? <div className="error">{errorMessage}</div> : null}
            <button className="button" type="submit" disabled={isLoading}>
              {isLoading ? "Signing in..." : "Login"}
            </button>
            <button type="button" className="switch-button" onClick={onSwitchToSignup}>
              Need an account? Sign up
            </button>
          </form>
        ) : (
          <form className="form-view active" onSubmit={handleSignupSubmit}>
            <h1>Create an account</h1>
            <input
              type="text"
              className="input-field"
              placeholder="Name"
              required
              value={signupData.name}
              onChange={(event) =>
                setSignupData({ ...signupData, name: event.target.value })
              }
            />
            <input
              type="email"
              className="input-field"
              placeholder="Email"
              required
              value={signupData.email}
              onChange={(event) =>
                setSignupData({ ...signupData, email: event.target.value })
              }
            />
            <input
              type="password"
              className="input-field"
              placeholder="Password"
              required
              minLength={8}
              value={signupData.password}
              onChange={(event) =>
                setSignupData({ ...signupData, password: event.target.value })
              }
            />
            <input
              type="password"
              className="input-field"
              placeholder="Confirm password"
              required
              minLength={8}
              value={signupData.confirmPassword}
              onChange={(event) =>
                setSignupData({ ...signupData, confirmPassword: event.target.value })
              }
            />
            {errorMessage ? <div className="error">{errorMessage}</div> : null}
            <button className="button" type="submit" disabled={isLoading}>
              {isLoading ? "Creating..." : "Create account"}
            </button>
            <button type="button" className="switch-button" onClick={onSwitchToLogin}>
              Already have an account? Login
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
