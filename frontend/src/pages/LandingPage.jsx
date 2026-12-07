import { ShieldCheck, Sparkles, TrendingUp, Lock } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { DemoBadge } from "../components/ui/StateViews";
import api from "../lib/api";
import { PRODUCT_NAME } from "../lib/constants";

const CORE_LOOP = [
  { step: "1. Detect", text: "Spotting upload gaps, retention drops, and low-CTR patterns automatically." },
  { step: "2. Explain", text: "Every finding cites exact video evidence, sample counts, and confidence." },
  { step: "3. Recommend", text: "Title, hook, and posting-time suggestions grounded in your channel history." },
  { step: "4. Learn", text: "Structured 30-day weekly habits linked directly to your weaknesses." },
  { step: "5. Experiment", text: "Log creative changes and compare treated videos against prior controls." },
  { step: "6. Measure", text: "Track observed before/after changes honestly with causal caveats." },
];

export default function LandingPage() {
  const [demo, setDemo] = useState(null);
  const [health, setHealth] = useState(null);

  useEffect(() => {
    let active = true;
    api
      .get("/health")
      .then((res) => {
        if (active) setHealth(res.data);
      })
      .catch(() => {});
    api
      .get("/demo/overview")
      .then((res) => {
        if (active) setDemo(res.data);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="min-h-screen bg-bg text-ink">
      <header className="border-b border-border bg-surface">
        <div className="mx-auto flex max-w-content items-center justify-between px-4 py-4">
          <Link to="/" className="flex items-center gap-2">
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-input bg-primary text-sm font-bold text-white">
              CL
            </span>
            <span className="font-heading text-lg font-bold">{PRODUCT_NAME}</span>
          </Link>
          <nav aria-label="Public navigation" className="flex items-center gap-4 text-sm font-medium text-ink-2">
            <a href="#how-it-works" className="hidden sm:inline hover:text-primary">
              How it works
            </a>
            <a href="#trust" className="hidden sm:inline hover:text-primary">
              Privacy
            </a>
            <Link to="/login" className="hover:text-primary">
              Login
            </Link>
            <Link
              to="/signup"
              className="rounded-button bg-primary px-4 py-2 text-white hover:bg-primary-hover"
            >
              Get Started Free
            </Link>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-content px-4 py-12 space-y-12">
        <section className="rounded-card border border-border bg-bg-soft p-8 shadow-card">
          <span className="inline-flex items-center gap-1.5 rounded-badge border border-border bg-surface px-3 py-1 text-xs font-semibold text-primary">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" /> Built for beginner &amp; growing creators
          </span>
          <h1 className="mt-4 font-heading text-3xl font-bold text-ink sm:text-4xl">
            Understand your content. Grow with confidence.
          </h1>
          <p className="mt-3 max-w-2xl text-base text-ink-2">
            Connect YouTube or Instagram through official OAuth, diagnose weaknesses with evidence
            and confidence, and measure whether recommendations actually worked — without fake
            virality promises.
          </p>
          <div className="mt-6 flex flex-wrap items-center gap-3">
            <Link
              to="/signup"
              className="inline-flex min-h-[44px] items-center rounded-button bg-primary px-5 py-2.5 text-sm font-semibold text-white hover:bg-primary-hover"
            >
              Start Free Analysis
            </Link>
            <a
              href="#demo-preview"
              className="inline-flex min-h-[44px] items-center rounded-button border border-border bg-surface px-5 py-2.5 text-sm font-semibold text-ink hover:border-primary"
            >
              View Demo Preview
            </a>
            {health && (
              <span className="inline-flex items-center rounded-input border border-border bg-surface px-3 py-1.5 text-xs text-success">
                API connected: {health.product} ({health.env})
              </span>
            )}
          </div>
        </section>

        {demo && (
          <section
            id="demo-preview"
            className="rounded-card border border-border bg-surface p-6 shadow-card"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-heading text-lg font-bold text-ink">
                Interactive Preview: {demo.channel.title}
              </h2>
              <DemoBadge />
            </div>
            <p className="mt-1 text-xs text-ink-2">{demo.disclaimer}</p>
            <div className="mt-4 grid gap-4 sm:grid-cols-3">
              <div className="rounded-input border border-border bg-bg-soft p-4">
                <p className="text-xs text-ink-2">28-Day Views</p>
                <p className="mt-1 font-heading text-2xl font-bold text-ink">
                  {demo.overview.views.toLocaleString()}
                </p>
              </div>
              <div className="rounded-input border border-border bg-bg-soft p-4">
                <p className="text-xs text-ink-2">Followers / Subscribers</p>
                <p className="mt-1 font-heading text-2xl font-bold text-ink">
                  {demo.channel.followers.toLocaleString()}
                </p>
              </div>
              <div className="rounded-input border border-border bg-bg-soft p-4">
                <p className="text-xs text-ink-2">Detected Findings</p>
                <p className="mt-1 font-heading text-2xl font-bold text-ink">
                  {demo.sample_findings.length}
                </p>
              </div>
            </div>
          </section>
        )}

        <section id="how-it-works" className="space-y-4">
          <h2 className="font-heading text-2xl font-bold text-ink">
            One honest closed loop for creator growth
          </h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {CORE_LOOP.map((item) => (
              <div
                key={item.step}
                className="rounded-card border border-border bg-surface p-5 shadow-card"
              >
                <h3 className="font-heading text-base font-bold text-primary">{item.step}</h3>
                <p className="mt-1.5 text-sm text-ink-2">{item.text}</p>
              </div>
            ))}
          </div>
        </section>

        <section
          id="trust"
          className="grid gap-4 rounded-card border border-border bg-surface p-6 shadow-card md:grid-cols-3"
        >
          <div className="space-y-1.5">
            <ShieldCheck className="h-5 w-5 text-primary" aria-hidden="true" />
            <h3 className="font-heading text-sm font-bold text-ink">Official OAuth Only</h3>
            <p className="text-xs text-ink-2">
              Never asks for social passwords and never scrapes creator accounts. Encrypted token
              storage with one-click disconnect.
            </p>
          </div>
          <div className="space-y-1.5">
            <TrendingUp className="h-5 w-5 text-primary" aria-hidden="true" />
            <h3 className="font-heading text-sm font-bold text-ink">Grounded Metrics Only</h3>
            <p className="text-xs text-ink-2">
              All numbers come directly from code over your synced snapshots. Forecasts show
              honest ranges or <code>insufficient_data</code>.
            </p>
          </div>
          <div className="space-y-1.5">
            <Lock className="h-5 w-5 text-primary" aria-hidden="true" />
            <h3 className="font-heading text-sm font-bold text-ink">Full Data Control</h3>
            <p className="text-xs text-ink-2">
              Export your complete history as JSON/CSV anytime or permanently delete your account
              and tokens. Model training consent is off by default.
            </p>
          </div>
        </section>
      </main>

      <footer className="border-t border-border bg-surface py-6 text-center text-xs text-ink-2">
        <p>
          {PRODUCT_NAME} · Honest Creator Analytics · Multilingual Assistant (English, Hindi,
          Marathi, Hinglish)
        </p>
      </footer>
    </div>
  );
}
