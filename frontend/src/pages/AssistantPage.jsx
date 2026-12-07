import { Bot, CheckCircle2, Send, Sparkles } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import AppShell from "../components/AppShell";
import { ErrorState, LoadingSkeleton } from "../components/ui/StateViews";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../lib/api";

const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "hi", label: "Hindi (हिन्दी)" },
  { code: "mr", label: "Marathi (मराठी)" },
  { code: "hinglish", label: "Hinglish" },
];

export default function AssistantPage() {
  const { profile } = useAuth();
  const [conversation, setConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [usage, setUsage] = useState(null);
  const [language, setLanguage] = useState(profile?.language || "en");
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  const initAssistant = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [listRes, usageRes] = await Promise.all([
        api.get("/conversations"),
        api.get("/genai/usage"),
      ]);
      setUsage(usageRes.data);
      let convId = listRes.data?.[0]?.id;
      if (!convId) {
        const created = await api.post("/conversations", {
          title: "Creator Assistant",
          language: profile?.language || "en",
        });
        convId = created.data.id;
      }
      const detail = await api.get(`/conversations/${convId}`);
      setConversation(detail.data.conversation);
      setMessages(detail.data.messages || []);
      setSuggestions(detail.data.suggested_questions || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [profile?.language]);

  useEffect(() => {
    initAssistant();
  }, [initAssistant]);

  const sendMessage = async (text) => {
    const trimmed = (text ?? input).trim();
    if (!trimmed || !conversation) return;
    setSending(true);
    setError("");
    if (text === undefined) setInput("");
    try {
      const res = await api.post(`/conversations/${conversation.id}/messages`, {
        content: trimmed,
        language,
      });
      setMessages((prev) => [
        ...prev,
        { id: `local-${Date.now()}`, role: "user", content: trimmed, grounded_ok: true },
        res.data,
      ]);
      const usageRes = await api.get("/genai/usage");
      setUsage(usageRes.data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSending(false);
    }
  };

  return (
    <AppShell
      title="AI Creator Assistant"
      subtitle="Answers metric questions strictly through your verified channel tools"
    >
      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : (
        <div className="space-y-4">
          {error && <ErrorState message={error} onRetry={initAssistant} />}

          {/* Intro banner matching mockup #6 with honest copy */}
          <div className="flex flex-wrap items-center justify-between gap-4 rounded-card border border-border bg-bg-soft p-5 shadow-card">
            <div className="flex items-start gap-3">
              <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-button bg-primary text-white">
                <Bot className="h-6 w-6" aria-hidden="true" />
              </div>
              <div>
                <h2 className="font-heading text-base font-bold text-ink">
                  Hi! I am your AI Creator Assistant. How can I help today?
                </h2>
                <p className="mt-0.5 text-xs text-ink-2">
                  Every number in my reply is checked against your own channel data. If data is
                  missing, I will tell you clearly.
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <label htmlFor="assistant-lang" className="text-xs font-medium text-ink-2">
                Language:
              </label>
              <select
                id="assistant-lang"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="min-h-[40px] rounded-input border border-border bg-surface px-3 py-1.5 text-xs font-semibold text-ink"
              >
                {LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code}>
                    {l.label}
                  </option>
                ))}
              </select>
              {usage && (
                <span className="rounded-input border border-border bg-surface px-2.5 py-1 text-xs text-ink-2">
                  AI quota: {usage.total_tokens.toLocaleString()} /{" "}
                  {usage.monthly_quota.toLocaleString()} tokens
                </span>
              )}
            </div>
          </div>

          {/* Suggested questions from creator's own data */}
          {suggestions.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {suggestions.map((q) => (
                <button
                  key={q}
                  type="button"
                  disabled={sending}
                  onClick={() => sendMessage(q)}
                  className="inline-flex min-h-[40px] items-center gap-1.5 rounded-button border border-border bg-surface px-3.5 py-1.5 text-xs font-medium text-ink hover:border-primary"
                >
                  <Sparkles className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
                  <span>{q}</span>
                </button>
              ))}
            </div>
          )}

          {/* Conversation thread */}
          <div className="min-h-[320px] space-y-3 rounded-card border border-border bg-surface p-5 shadow-card">
            {messages.length === 0 ? (
              <p className="py-12 text-center text-sm text-ink-2">
                Ask a question below or pick one of the suggested prompts above.
              </p>
            ) : (
              messages.map((m) => (
                <div
                  key={m.id}
                  className={`flex flex-col ${
                    m.role === "user" ? "items-end" : "items-start"
                  }`}
                >
                  <div
                    className={`max-w-2xl rounded-card px-4 py-3 text-sm ${
                      m.role === "user"
                        ? "bg-primary text-white"
                        : "border border-border bg-bg-soft text-ink"
                    }`}
                  >
                    <p className="whitespace-pre-wrap">{m.content}</p>
                  </div>

                  {m.role === "assistant" && (
                    <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                      {m.grounded_ok && (
                        <span className="inline-flex items-center gap-1 rounded-input bg-success/10 px-2 py-0.5 text-[11px] font-semibold text-success">
                          <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                          Grounded in tools
                        </span>
                      )}
                      {(m.tool_calls || []).map((tc, i) => (
                        <span
                          key={`${tc.tool}-${i}`}
                          className="rounded-input border border-border bg-surface px-2 py-0.5 text-[11px] text-ink-2"
                        >
                          tool: {tc.tool}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>

          {/* Input bar */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="flex gap-2"
          >
            <input
              type="text"
              aria-label="Ask the AI Creator Assistant"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask anything about your views, retention, or findings…"
              className="min-h-[44px] flex-1 rounded-button border border-border bg-surface px-4 py-2.5 text-sm text-ink"
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              aria-label="Send message"
              className="inline-flex min-h-[44px] items-center gap-2 rounded-button bg-primary px-5 py-2.5 text-sm font-semibold text-white hover:bg-primary-hover disabled:opacity-50"
            >
              <Send className="h-4 w-4" aria-hidden="true" />
              <span>{sending ? "Thinking…" : "Send"}</span>
            </button>
          </form>
        </div>
      )}
    </AppShell>
  );
}
