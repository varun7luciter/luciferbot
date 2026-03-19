const resolveApiBase = () => {
  if (import.meta.env.VITE_API_URL) {
    return import.meta.env.VITE_API_URL;
  }
  if (typeof window !== "undefined") {
    const { hostname } = window.location;
    if (hostname === "127.0.0.1") {
      return "http://127.0.0.1:10000";
    }
    if (hostname === "localhost") {
      return "http://127.0.0.1:10000";
    }
  }
  return "";
};

const API_BASE = resolveApiBase();

const requestJson = async (path, payload) => {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
  } catch (error) {
    throw new Error(
      "Unable to reach the API. Is the backend running on http://127.0.0.1:10000?"
    );
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message =
      data.error || data.response || `Request failed (status ${response.status}).`;
    throw new Error(message);
  }
  return data;
};

export const loginUser = async ({ email, password }) => {
  return requestJson("/login", { email, password });
};

export const signupUser = async ({ name, email, password, confirmPassword }) => {
  return requestJson("/signup", {
    name,
    email,
    password,
    confirm_password: confirmPassword
  });
};

export const sendChatMessage = async (message) => {
  const data = await requestJson("/chat", {
    message: message.message,
    session_id: message.sessionId,
    user_id: message.userId,
    dataset: message.dataset,
    metadata: message.metadata
  });

  return {
    response: data.response || "",
    intent: data.intent || "chat",
    imageUrl: data.image_url || "",
    metadata: data.metadata || {},
    sessionId: data.session_id || message.sessionId || ""
  };
};
