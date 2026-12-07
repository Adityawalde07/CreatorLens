import { Check, Youtube, Instagram, Music2, LayoutGrid } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import AppShell from "../components/AppShell";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../lib/api";

const PLATFORM_CARDS = [
  { id: "youtube", label: "YouTube", icon: Youtube, available: true },
  { id: "instagram", label: "Instagram", icon: Instagram, available: true },
  { id: "tiktok", label: "TikTok", icon: Music2, available: false, badge: "Coming soon" },
  { id: "other", label: "Others (Optional)", icon: LayoutGrid, available: true },
];

const NICHE_OPTIONS = ["Tech & Tutorials", "Education", "Lifestyle", "Gaming", "Small Business", "Other"];
const SIZE_BANDS = ["0 - 1,000 followers", "1,000 - 10,000 followers", "10,000 - 50,000 followers", "50,000+ followers"];
const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "hi", label: "Hindi (हिन्दी)" },
  { code: "mr", label: "Marathi (मराठी)" },
  { code: "hinglish", label: "Hinglish" },
];

export default function OnboardingPage() {
  const { profile, refreshMe } = useAuth();
  const navigate = useNavigate();

  const [step, setStep] = useState(1);
  const [selectedPlatforms, setSelectedPlatforms] = useState(["youtube"]);
  const [niche, setNiche] = useState(profile?.niche || "");
  const [sizeBand, setSizeBand] = useState(profile?.audience_size_band || SIZE_BANDS[0]);
  const [goals, setGoals] = useState((profile?.goals || ["Consistent uploads"]).join(", "));
  const [problems, setProblems] = useState((profile?.problems || ["Unsure why views drop"]).join(", "));
  const [language, setLanguage] = useState(profile?.language || "en");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const togglePlatform = (id, available) => {
    if (!available) return;
    setSelectedPlatforms((prev) =>
      prev.includes(id) ? prev.filter((p) => p !== id) : [...prev, id]
    );
  };

  const saveAndContinue = async (skipped = false) => {
    setSaving(true);
    setError("");
    try {
      await api.patch("/me", {
        niche: skipped ? null : niche || "Tech & Tutorials",
        audience_size_band: skipped ? null : sizeBand,
        goals: skipped
          ? []
          : goals
              .split(",")
              .map((s) => s.trim())
              .filter(Boolean),
        problems: skipped
          ? []
          : problems
              .split(",")
              .map((s) => s.trim())
              .filter(Boolean),
        language,
        onboarding_completed: true,
      });
      await refreshMe();
      navigate("/connections");
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell
      title="Creator Onboarding"
      subtitle="Optional context to tailor your findings and assistant language"
    >
      <div className="mx-auto max-w-3xl rounded-card border border-border bg-surface p-6 shadow-card sm:p-8">
        {/* Stepper */}
        <div className="flex items-center justify-center gap-4" aria-label="Onboarding steps">
          {[1, 2, 3].map((n) => (
            <div key={n} className="flex items-center gap-2">
              <span
                className={`flex h-8 w-8 items-center justify-center rounded-full text-sm font-bold ${
                  step === n
                    ? "bg-primary text-white"
                    : step > n
                      ? "bg-success text-white"
                      : "border border-border bg-bg-soft text-ink-2"
                }`}
              >
                {step > n ? <Check className="h-4 w-4" /> : n}
              </span>
              {n < 3 && <span className="h-0.5 w-10 bg-border sm:w-16" />}
            </div>
          ))}
        </div>

        {error && (
          <div role="alert" className="mt-4 rounded-input border border-danger/40 bg-danger/5 p-3 text-sm text-danger">
            {error}
          </div>
        )}

        {step === 1 && (
          <div className="mt-8">
            <h2 className="text-center font-heading text-2xl font-bold text-ink">
              Tell Us About Your Platform
            </h2>
            <p className="mt-1 text-center text-sm text-ink-2">
              Select the platforms you use so we can tailor your onboarding checklist.
            </p>
            <div className="mt-6 grid grid-cols-2 gap-4 sm:grid-cols-4">
              {PLATFORM_CARDS.map(({ id, label, icon: Icon, available, badge }) => {
                const selected = selectedPlatforms.includes(id);
                return (
                  <button
                    key={id}
                    type="button"
                    disabled={!available}
                    onClick={() => togglePlatform(id, available)}
                    className={`relative flex min-h-[120px] flex-col items-center justify-center gap-2 rounded-card border p-4 text-center transition-colors ${
                      !available
                        ? "cursor-not-allowed border-border bg-bg-soft/60 opacity-70"
                        : selected
                          ? "border-2 border-primary bg-bg-soft"
                          : "border-border bg-surface hover:border-primary/50"
                    }`}
                  >
                    {selected && available && (
                      <span className="absolute right-2.5 top-2.5 flex h-5 w-5 items-center justify-center rounded-full bg-primary text-white">
                        <Check className="h-3 w-3" />
                      </span>
                    )}
                    <Icon className="h-7 w-7 text-ink" aria-hidden="true" />
                    <span className="text-sm font-semibold text-ink">{label}</span>
                    {badge && (
                      <span className="rounded-input border border-border bg-surface px-2 py-0.5 text-[11px] font-medium text-ink-2">
                        {badge}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="mt-8 space-y-5">
            <h2 className="text-center font-heading text-2xl font-bold text-ink">
              Channel Niche & Size
            </h2>
            <div>
              <label htmlFor="niche" className="block text-sm font-medium text-ink">
                Content niche (optional)
              </label>
              <select
                id="niche"
                value={niche}
                onChange={(e) => setNiche(e.target.value)}
                className="mt-1 w-full rounded-input border border-border bg-surface px-3.5 py-2.5 text-sm text-ink"
              >
                <option value="">Select a niche…</option>
                {NICHE_OPTIONS.map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="sizeBand" className="block text-sm font-medium text-ink">
                Audience size band (optional)
              </label>
              <select
                id="sizeBand"
                value={sizeBand}
                onChange={(e) => setSizeBand(e.target.value)}
                className="mt-1 w-full rounded-input border border-border bg-surface px-3.5 py-2.5 text-sm text-ink"
              >
                {SIZE_BANDS.map((b) => (
                  <option key={b} value={b}>
                    {b}
                  </option>
                ))}
              </select>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="mt-8 space-y-5">
            <h2 className="text-center font-heading text-2xl font-bold text-ink">
              Goals & Preferred Language
            </h2>
            <div>
              <label htmlFor="goals" className="block text-sm font-medium text-ink">
                Main goals (comma-separated, optional)
              </label>
              <input
                id="goals"
                type="text"
                value={goals}
                onChange={(e) => setGoals(e.target.value)}
                className="mt-1 w-full rounded-input border border-border px-3.5 py-2.5 text-sm"
              />
            </div>
            <div>
              <label htmlFor="problems" className="block text-sm font-medium text-ink">
                Biggest challenges right now (optional)
              </label>
              <input
                id="problems"
                type="text"
                value={problems}
                onChange={(e) => setProblems(e.target.value)}
                className="mt-1 w-full rounded-input border border-border px-3.5 py-2.5 text-sm"
              />
            </div>
            <div>
              <label htmlFor="language" className="block text-sm font-medium text-ink">
                Assistant & brief language
              </label>
              <select
                id="language"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="mt-1 w-full rounded-input border border-border bg-surface px-3.5 py-2.5 text-sm text-ink"
              >
                {LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code}>
                    {l.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
        )}

        <div className="mt-8 flex items-center justify-between border-t border-border pt-5">
          <button
            type="button"
            disabled={saving}
            onClick={() => saveAndContinue(true)}
            className="min-h-[44px] text-sm font-medium text-ink-2 hover:text-ink"
          >
            Skip for now
          </button>

          <div className="flex items-center gap-3">
            {step > 1 && (
              <button
                type="button"
                onClick={() => setStep((s) => s - 1)}
                className="min-h-[44px] rounded-button border border-border px-4 py-2 text-sm font-semibold text-ink hover:border-primary"
              >
                Back
              </button>
            )}
            {step < 3 ? (
              <button
                type="button"
                onClick={() => setStep((s) => s + 1)}
                className="min-h-[44px] rounded-button bg-primary px-5 py-2 text-sm font-semibold text-white hover:bg-primary-hover"
              >
                Next →
              </button>
            ) : (
              <button
                type="button"
                disabled={saving}
                onClick={() => saveAndContinue(false)}
                className="min-h-[44px] rounded-button bg-primary px-5 py-2 text-sm font-semibold text-white hover:bg-primary-hover disabled:opacity-60"
              >
                {saving ? "Saving…" : "Finish & Connect"}
              </button>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
