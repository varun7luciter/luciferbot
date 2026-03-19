import { useEffect, useRef, useState } from "react";
import ChatMessage from "./ChatMessage.jsx";
import { sendChatMessage } from "../services/api.js";

const SESSION_KEY = "luciterSessionId";
const MAX_UPLOAD_SIZE_BYTES = 12 * 1024 * 1024;
const TEXT_FILE_EXTENSIONS = new Set([
  ".csv",
  ".tsv",
  ".txt",
  ".json",
  ".jsonl",
  ".ndjson",
  ".xml",
  ".yaml",
  ".yml",
  ".md",
  ".log"
]);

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

const getFileExtension = (filename = "") => {
  const index = filename.lastIndexOf(".");
  if (index === -1) {
    return "";
  }
  return filename.slice(index).toLowerCase();
};

const isTextLikeFile = (file) => {
  const mimeType = String(file?.type || "").toLowerCase();
  if (mimeType.startsWith("text/")) {
    return true;
  }
  return TEXT_FILE_EXTENSIONS.has(getFileExtension(file?.name || ""));
};

const arrayBufferToBase64 = (buffer) => {
  const bytes = new Uint8Array(buffer);
  const chunkSize = 0x8000;
  let binary = "";

  for (let index = 0; index < bytes.length; index += chunkSize) {
    const chunk = bytes.subarray(index, index + chunkSize);
    binary += String.fromCharCode(...chunk);
  }

  return btoa(binary);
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
  const [uploadError, setUploadError] = useState("");
  const endRef = useRef(null);
  const recognitionRef = useRef(null);
  const fileInputRef = useRef(null);
  const handleSendRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    if (prefillMessage) {
      setInputValue(prefillMessage);
    }
  }, [prefillMessage]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isActive]);

  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) {
      return;
    }
    textarea.style.height = "0px";
    textarea.style.height = `${Math.min(textarea.scrollHeight, 180)}px`;
  }, [inputValue, isActive]);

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

  const clearDataset = () => {
    setDatasetPayload(null);
    setDatasetName("");
    setUploadError("");
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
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

    const hasDataset = Boolean(datasetPayload);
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
        metadata: datasetName
          ? {
              dataset_name: datasetName,
              dataset_mime_type: datasetPayload?.mime_type || ""
            }
          : {}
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
      clearDataset();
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

    setUploadError("");

    if (file.size > MAX_UPLOAD_SIZE_BYTES) {
      clearDataset();
      setUploadError("Selected file is too large. Keep uploads under 12 MB.");
      return;
    }

    try {
      let payload;

      if (isTextLikeFile(file)) {
        const text = await file.text();
        payload = {
          name: file.name,
          mime_type: file.type || "text/plain",
          text
        };
      } else {
        const buffer = await file.arrayBuffer();
        payload = {
          name: file.name,
          mime_type: file.type || "application/octet-stream",
          base64: arrayBufferToBase64(buffer)
        };
      }

      setDatasetPayload(payload);
      setDatasetName(file.name);
    } catch {
      clearDataset();
      setUploadError("Could not read this file. Try a different file format.");
    }
  };

  const handleOpenFilePicker = () => {
    fileInputRef.current?.click();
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
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M4 7h16" />
            <path d="M4 12h16" />
            <path d="M4 17h16" />
          </svg>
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
        <input
          id="dataset-upload"
          ref={fileInputRef}
          type="file"
          accept="*/*"
          onChange={handleDatasetFileChange}
        />

        <div className="input-area">
          <button
            type="button"
            className="attach-file-button"
            aria-label="Attach file"
            onClick={handleOpenFilePicker}
            disabled={isSending}
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 5v14" />
              <path d="M5 12h14" />
            </svg>
          </button>

          <textarea
            ref={textareaRef}
            placeholder="Ask anything..."
            value={inputValue}
            aria-label="Message input"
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
            aria-label="Voice input"
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3z" />
              <path d="M6.5 11.5a5.5 5.5 0 0 0 11 0" />
              <path d="M12 17v4" />
              <path d="M9 21h6" />
            </svg>
          </button>

          <button
            type="button"
            className="send-button"
            onClick={() => handleSend()}
            disabled={isSending || (!inputValue.trim() && !datasetPayload)}
            aria-label="Send message"
          >
            Send
          </button>
        </div>

        {datasetName ? (
          <div className="dataset-status">
            <span className="dataset-chip">Attached: {datasetName}</span>
            <button type="button" className="dataset-clear" onClick={clearDataset}>
              Remove
            </button>
          </div>
        ) : null}

        {uploadError ? <p className="upload-error">{uploadError}</p> : null}
      </div>
    </section>
  );
}
