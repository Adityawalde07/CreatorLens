import { Check, Instagram, LayoutGrid, Music2, Youtube } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import AppShell from "../components/AppShell";
import { Badge, Button, IconTile, Input, Select } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../lib/api";

const PLATFORM_CARDS = [
  { id: "youtube", label: "YouTube", icon: Youtube, available: true, tone: "danger" },
  { id: "instagram", label: "Instagram", icon: Instagram, available: true, tone: "primary" },
  {
    id: "tiktok",
    label: "TikTok",
    icon: Music2,
    available: false,
    badge: "Coming soon",
    tone: "neutral",
  },
  { id: "other", label: "Others (Optional)", icon: LayoutGrid, available: true, tone: "accent" },
];

const NICHE_OPTIONS = [
  "Tech & Tutorials",
  "Education",
  "Lifestyle",
  "Gaming",
  "Small Business",
  "Other",
];
const SIZE_BANDS = [
  "0 - 1,000 followers",
  "1,000 - 10,000 followers",
  "10,000 - 50,000 followers",
  "50,000+ followers",
];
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
  const [problems, setProblems] = useState(
    (profile?.problems || ["Unsure why views drop"]).join(", ")
  );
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
      <div className="card-frosted mx-auto max-w-3xl rounded-card p-6 sm:p-10">
        {/* Stepper matching mockup #3 */}
        <div className="flex items-center justify-center gap-3" aria-label="Onboarding steps">
          {[1, 2, 3].map((n) => (
            <div key={n} className="flex items-center gap-3">
              <span
                className={`flex h-9 w-9 items-center justify-center rounded-full text-sm font-bold transition ${
                  step === n
                    ? "bg-primary text-white shadow-card"
                    : step > n
                      ? "bg-success text-white"
                      : "border border-border bg-bg-soft text-ink-2"
                }`}
              >
                {step > n ? <Check className="h-4 w-4" /> : n}
              </span>
              {n < 3 && (
                <span
                  className={`h-0.5 w-10 rounded sm:w-16 ${
                    step > n ? "bg-primary" : "bg-border"
                  }`}
                />
              )}
            </div>
          ))}
        </div>

        {error && (
          <div
            role="alert"
            className="mt-5 rounded-button border border-danger/30 bg-danger-soft p-3 text-sm text-danger"
          >
            {error}
          </div>
        )}

        {step === 1 && (
          <div className="mt-8">
            <h2 className="text-center font-heading text-2xl font-bold text-ink">
              Tell Us About Your Platform
            </h2>
            <p className="mt-1.5 text-center text-sm text-ink-2">
              Select the platforms you use to get personalized insights.
            </p>
            <div className="mt-7 grid grid-cols-2 gap-4 sm:grid-cols-4">
              {PLATFORM_CARDS.map(({ id, label, icon, available, badge, tone }) => {
                const selected = selectedPlatforms.includes(id);
                return (
                  <button
                    key={id}
                    type="button"
                    disabled={!available}
                    onClick={() => togglePlatform(id, available)}
                    className={`relative flex min-h-[144px] flex-col items-center justify-center gap-3 rounded-card border p-4 text-center transition ${
                      !available
                        ? "cursor-not-allowed border-border bg-bg-soft/60 opacity-70"
                        : selected
                          ? "border-2 border-primary bg-primary-soft/45 shadow-card"
                          : "border-border bg-surface hover:border-primary/40"
                    }`}
                  >
                    {selected && available && (
                      <span className="absolute right-2.5 top-2.5 flex h-5 w-5 items-center justify-center rounded-full bg-primary text-white">
                        <Check className="h-3 w-3" />
                      </span>
                    )}
                    <IconTile icon={icon} tone={tone} />
                    <span className="text-sm font-semibold text-ink">{label}</span>
                    {badge && <Badge tone="neutral">{badge}</Badge>}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="mt-8 space-y-5">
            <div className="text-center">
              <h2 className="font-heading text-2xl font-bold text-ink">Channel Niche &amp; Size</h2>
              <p className="mt-1 text-sm text-ink-2">Helps calibrate baseline expectations.</p>
            </div>
            <Select id="niche" label="Content niche (optional)" value={niche} onChange={(e) => setNiche(e.target.value)}>
              <option value="">Select a niche…</option>
              {NICHE_OPTIONS.map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </Select>
            <Select
              id="sizeBand"
              label="Audience size band (optional)"
              value={sizeBand}
              onChange={(e) => setSizeBand(e.target.value)}
            >
              {SIZE_BANDS.map((b) => (
                <option key={b} value={b}>
                  {b}
                </option>
              ))}
            </Select>
          </div>
        )}

        {step === 3 && (
          <div className="mt-8 space-y-5">
            <div className="text-center">
              <h2 className="font-heading text-2xl font-bold text-ink">
                Goals &amp; Preferred Language
              </h2>
              <p className="mt-1 text-sm text-ink-2">
                Your AI assistant replies in your preferred language.
              </p>
            </div>
            <Input
              id="goals"
              label="Main goals (comma-separated, optional)"
              type="text"
              value={goals}
              onChange={(e) => setGoals(e.target.value)}
            />
            <Input
              id="problems"
              label="Biggest challenges right now (optional)"
              type="text"
              value={problems}
              onChange={(e) => setProblems(e.target.value)}
            />
            <Select
              id="language"
              label="Assistant & brief language"
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
            >
              {LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.label}
                </option>
              ))}
            </Select>
          </div>
        )}

        <div className="mt-8 flex items-center justify-between border-t border-border pt-6">
          <Button variant="ghost" disabled={saving} onClick={() => saveAndContinue(true)}>
            Skip for now
          </Button>

          <div className="flex items-center gap-3">
            {step > 1 && (
              <Button variant="outline" onClick={() => setStep((s) => s - 1)}>
                Back
              </Button>
            )}
            {step < 3 ? (
              <Button onClick={() => setStep((s) => s + 1)}>Next →</Button>
            ) : (
              <Button disabled={saving} onClick={() => saveAndContinue(false)}>
                {saving ? "Saving…" : "Finish & Connect"}
              </Button>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
