import { useEffect, useRef, useState } from "react";
import ChatMessage from "./ChatMessage.jsx";
import { sendChatMessage } from "../services/api.js";

const SESSION_KEY = "luciterSessionId";

const createSessionId = () => {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return `session-${Date.now()}-${Math.floor(Math.random() * 100000)}`;
};

const loadOrCreateSessionId = () => {
  try {
    const existing = localStorage.getItem(SESSION_KEY);
    if (existing) {
      return existing;
    }
    const generated = createSessionId();
    localStorage.setItem(SESSION_KEY, generated);
    return generated;
  } catch {
    return createSessionId();
  }
};

export default function ChatSection({
  isActive,
  onOpenSidebar,
  onExit,
  onAddHistory,
  prefillMessage
}) {
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [sessionId, setSessionId] = useState(loadOrCreateSessionId);
  const [datasetPayload, setDatasetPayload] = useState(null);
  const [datasetName, setDatasetName] = useState("");
  const endRef = useRef(null);
  const recognitionRef = useRef(null);
  const fileInputRef = useRef(null);
  const handleSendRef = useRef(null);

  useEffect(() => {
    if (prefillMessage) {
      setInputValue(prefillMessage);
    }
  }, [prefillMessage]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isActive]);

  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.lang = "en-US";
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      setInputValue(transcript);
      if (handleSendRef.current) {
        void handleSendRef.current(transcript);
      }
    };
    recognition.onend = () => setIsListening(false);
    recognition.onerror = () => setIsListening(false);
    recognitionRef.current = recognition;

    return () => {
      recognition.onresult = null;
      recognition.onend = null;
      recognition.onerror = null;
      try {
        recognition.stop();
      } catch {
        // Ignore stop errors during teardown.
      }
      if (recognitionRef.current === recognition) {
        recognitionRef.current = null;
      }
    };
  }, []);

  const speakText = (text) => {
    if (!window.speechSynthesis) {
      return;
    }
    if (!String(text || "").trim()) {
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1;
    utterance.pitch = 1;
    utterance.volume = 1;
    window.speechSynthesis.speak(utterance);
  };

  const handleCopy = async (text) => {
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      // Ignore clipboard errors silently.
    }
  };

  const replaceTypingWith = (nextMessage) => {
    setMessages((prev) => {
      const copy = [...prev];
      for (let i = copy.length - 1; i >= 0; i -= 1) {
        if (copy[i].role === "typing") {
          copy.splice(i, 1);
          break;
        }
      }
      copy.push(nextMessage);
      return copy;
    });
  };

  const handleSend = async (overrideMessage) => {
    const typedText = (overrideMessage ?? inputValue).trim();
    const text = typedText || (datasetPayload ? "Analyze the attached dataset." : "");
    if (!text || isSending) {
      return;
    }

    setIsSending(true);
    setInputValue("");
    onAddHistory(text);

    const hasDataset = Boolean(datasetPayload?.csv);
    setMessages((prev) => [
      ...prev,
      { role: "user", text },
      ...(hasDataset ? [{ role: "user", text: `Dataset attached: ${datasetName}` }] : []),
      { role: "typing", text: "Luciter is typing..." }
    ]);

    try {
      const responsePayload = await sendChatMessage({
        message: text,
        sessionId,
        dataset: datasetPayload,
        metadata: datasetName ? { dataset_name: datasetName } : {}
      });
      if (responsePayload.sessionId && responsePayload.sessionId !== sessionId) {
        setSessionId(responsePayload.sessionId);
        try {
          localStorage.setItem(SESSION_KEY, responsePayload.sessionId);
        } catch {
          // Ignore localStorage write failures.
        }
      }
      replaceTypingWith({
        role: "bot",
        text: responsePayload.response || "No response.",
        imageUrl: responsePayload.imageUrl,
        intent: responsePayload.intent,
        sourcePrompt: text
      });
      setDatasetPayload(null);
      setDatasetName("");
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    } catch (error) {
      replaceTypingWith({
        role: "bot",
        text: error.message || "Something went wrong.",
        sourcePrompt: text
      });
    } finally {
      setIsSending(false);
    }
  };

  handleSendRef.current = handleSend;

  const handleDatasetFileChange = async (event) => {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }
    try {
      const csvContent = await file.text();
      setDatasetPayload({ name: file.name, csv: csvContent });
      setDatasetName(file.name);
    } catch {
      setDatasetPayload(null);
      setDatasetName("");
    }
  };

  const handleMicClick = () => {
    if (!recognitionRef.current || isListening) {
      return;
    }
    setIsListening(true);
    try {
      recognitionRef.current.start();
    } catch {
      setIsListening(false);
    }
  };

  if (!isActive) {
    return null;
  }

  return (
    <section className="chat-container active" id="chat-section">
      <div className="chat-header">
        <button type="button" className="icon-button" onClick={onOpenSidebar}>
          <span className="material-icons icon">menu</span>
        </button>
        <button type="button" className="brand chat-brand" onClick={onExit}>
          <span className="logo-mark">L</span>
          <span className="logo-text">Luciter</span>
        </button>
      </div>

      <div className="chat-content">
        {messages.length === 0 ? (
          <div className="welcome-message">
            <h1>Ask me anything</h1>
            <p>
              Welcome to Luciter, where clarity meets curiosity. Type your prompt or
              tap the mic to begin.
            </p>
          </div>
        ) : null}

        <div className="chat-box" id="chatBox">
          {messages.map((message, index) => (
            <ChatMessage
              key={`${message.role}-${index}`}
              message={message}
              onSpeak={speakText}
              onCopy={handleCopy}
              onRegenerate={handleSend}
            />
          ))}
          <div ref={endRef} />
        </div>
      </div>

      <div className="input-area-container">
        <div className="input-tools">
          <label className="upload-button" htmlFor="dataset-upload">
            Attach CSV
          </label>
          <input
            id="dataset-upload"
            ref={fileInputRef}
            type="file"
            accept=".csv,text/csv"
            onChange={handleDatasetFileChange}
          />
          {datasetName ? <span className="dataset-chip">{datasetName}</span> : null}
        </div>
        <div className="input-area">
          <textarea
            placeholder="Type a message..."
            value={inputValue}
            onChange={(event) => setInputValue(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                handleSend();
              }
            }}
            rows={1}
          />
          <button
            type="button"
            className={`mic-button ${isListening ? "listening" : ""}`}
            onClick={handleMicClick}
            disabled={isSending}
            title="Speak"
          >
            <i className="fas fa-microphone" aria-hidden="true"></i>
          </button>
          <button
            type="button"
            className="send-button"
            onClick={() => handleSend()}
            disabled={isSending || (!inputValue.trim() && !datasetPayload)}
          >
            Send
          </button>
        </div>
      </div>
    </section>
  );
}
