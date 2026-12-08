import { CheckCircle2, Send, Sparkles } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import AppShell from "../components/AppShell";
import { AssistantMascot } from "../components/illustrations/CreatorIllustrations";
import { Badge, ErrorState, LoadingSkeleton } from "../components/ui";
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
      subtitle="Answers metric questions strictly through verified channel tools and grounding checks"
      topBarRight={
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            id="assistant-lang"
            aria-label="Language"
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="min-h-[38px] rounded-button border border-border bg-surface px-3 text-xs font-semibold text-ink shadow-card"
          >
            {LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>
                {l.label}
              </option>
            ))}
          </select>
          {usage && (
            <Badge tone="neutral">
              AI quota: {usage.total_tokens.toLocaleString()} /{" "}
              {usage.monthly_quota.toLocaleString()}
            </Badge>
          )}
        </div>
      }
    >
      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : (
        <div className="space-y-5">
          {error && <ErrorState message={error} onRetry={initAssistant} />}

          {/* Mascot studio card matching mockup #6 with honest grounded copy */}
          <section className="card-frosted grid items-center gap-6 rounded-card bg-gradient-to-br from-primary-soft/65 via-surface to-bg-soft p-6 md:grid-cols-3">
            <div className="flex justify-center">
              <AssistantMascot />
            </div>

            <div className="space-y-4 md:col-span-2">
              <div className="rounded-card border border-border bg-surface/95 p-4 shadow-card">
                <h2 className="font-heading text-lg font-bold text-ink">
                  Hi! I am your AI Creator Assistant. How can I help you today?
                </h2>
                <p className="mt-1 text-xs text-ink-2">
                  Every number in my reply is checked against your own channel data. If data is
                  missing, I will say so clearly.
                </p>
              </div>

              {suggestions.length > 0 && (
                <div className="grid gap-2 sm:grid-cols-2">
                  {suggestions.map((q) => (
                    <button
                      key={q}
                      type="button"
                      disabled={sending}
                      onClick={() => sendMessage(q)}
                      className="flex min-h-[42px] items-center gap-2 rounded-button border border-border bg-surface px-3.5 py-2 text-left text-xs font-semibold text-ink shadow-card transition hover:border-primary hover:bg-bg-soft disabled:opacity-50"
                    >
                      <Sparkles className="h-3.5 w-3.5 shrink-0 text-primary" aria-hidden="true" />
                      <span>{q}</span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </section>

          {/* Conversation thread */}
          <div className="card-frosted min-h-[300px] space-y-4 rounded-card p-5 sm:p-6">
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
                        ? "bg-primary text-white shadow-card"
                        : "border border-border bg-bg-soft/80 text-ink"
                    }`}
                  >
                    <p className="whitespace-pre-wrap">{m.content}</p>
                  </div>

                  {m.role === "assistant" && (
                    <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                      {m.grounded_ok && (
                        <Badge tone="success">
                          <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                          Grounded in tools
                        </Badge>
                      )}
                      {(m.tool_calls || []).map((tc, i) => (
                        <Badge key={`${tc.tool}-${i}`} tone="neutral">
                          tool: {tc.tool}
                        </Badge>
                      ))}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>

          {/* Pill composer bar matching mockup #6 */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="card-frosted flex items-center gap-2 rounded-card p-2 pl-4"
          >
            <input
              type="text"
              aria-label="Ask the AI Creator Assistant"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask anything about your views, retention, or findings…"
              className="min-h-[44px] flex-1 bg-transparent text-sm text-ink placeholder:text-ink-muted focus:outline-none"
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              aria-label="Send message"
              className="inline-flex min-h-[42px] items-center gap-2 rounded-button bg-primary px-5 text-sm font-semibold text-white shadow-card transition hover:bg-primary-hover disabled:opacity-50"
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
