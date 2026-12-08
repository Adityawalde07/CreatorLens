import { BarChart3, Lock, ShieldCheck, Sparkles, TrendingUp } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { HeroCreatorIllustration } from "../components/illustrations/CreatorIllustrations";
import { Badge, DemoBadge, IconTile } from "../components/ui";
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

const FEATURE_PILLARS = [
  {
    title: "Deep Analytics",
    subtitle: "Know your performance with transparent pillars",
    icon: BarChart3,
    tone: "primary",
  },
  {
    title: "AI Recommendations",
    subtitle: "Improve content from your own data",
    icon: Sparkles,
    tone: "warning",
  },
  {
    title: "Growth Tracking",
    subtitle: "See real observed changes over time",
    icon: TrendingUp,
    tone: "success",
  },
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
    <div className="bg-lavender-canvas min-h-screen text-ink">
      <header className="sticky top-0 z-20 border-b border-border/80 bg-surface/85 backdrop-blur-md">
        <div className="mx-auto flex max-w-content items-center justify-between px-4 py-3.5 sm:px-6">
          <Link to="/" className="flex items-center gap-2.5">
            <span className="inline-flex h-9 w-9 items-center justify-center rounded-button bg-primary text-sm font-bold text-white shadow-card">
              CL
            </span>
            <span className="font-heading text-lg font-extrabold tracking-tight">
              {PRODUCT_NAME}
            </span>
          </Link>
          <nav
            aria-label="Public navigation"
            className="flex items-center gap-3 text-sm font-medium text-ink-2 sm:gap-5"
          >
            <a href="#how-it-works" className="hidden hover:text-primary sm:inline">
              Features
            </a>
            <a href="#trust" className="hidden hover:text-primary sm:inline">
              Privacy
            </a>
            <Link to="/login" className="hover:text-primary">
              Login
            </Link>
            <Link
              to="/signup"
              className="inline-flex min-h-[40px] items-center rounded-button bg-primary px-4 py-2 text-xs font-semibold text-white shadow-card transition hover:bg-primary-hover sm:text-sm"
            >
              Get Started Free
            </Link>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-content space-y-14 px-4 py-12 sm:px-6">
        {/* Hero section matching mockup #2 */}
        <section className="grid items-center gap-10 lg:grid-cols-2">
          <div>
            <Badge tone="primary">Built for beginner &amp; growing creators</Badge>
            <h1 className="mt-4 font-heading text-4xl font-extrabold leading-tight text-ink sm:text-[44px]">
              Understand your content. Grow with confidence.
            </h1>
            <p className="mt-4 max-w-xl text-base text-ink-2">
              Connect YouTube or Instagram through official OAuth, diagnose weaknesses with
              evidence and confidence, and measure whether recommendations actually worked —
              without fake virality promises.
            </p>
            <div className="mt-7 flex flex-wrap items-center gap-3">
              <Link
                to="/signup"
                className="inline-flex min-h-[46px] items-center rounded-button bg-primary px-6 py-3 text-sm font-semibold text-white shadow-card transition hover:bg-primary-hover"
              >
                Start Free Analysis
              </Link>
              <a
                href="#demo-preview"
                className="inline-flex min-h-[46px] items-center rounded-button border border-border bg-surface px-6 py-3 text-sm font-semibold text-ink shadow-card transition hover:border-primary"
              >
                Watch Demo
              </a>
              {health && (
                <Badge tone="success">
                  API connected: {health.product} ({health.env})
                </Badge>
              )}
            </div>
          </div>

          <HeroCreatorIllustration />
        </section>

        {/* Bottom hero 3-pillar frosted bar */}
        <section className="grid gap-4 sm:grid-cols-3">
          {FEATURE_PILLARS.map(({ title, subtitle, icon, tone }) => (
            <div key={title} className="card-frosted flex items-center gap-3.5 rounded-card p-5">
              <IconTile icon={icon} tone={tone} />
              <div>
                <h2 className="font-heading text-sm font-bold text-ink">{title}</h2>
                <p className="text-xs text-ink-2">{subtitle}</p>
              </div>
            </div>
          ))}
        </section>

        {demo && (
          <section id="demo-preview" className="card-frosted rounded-card p-6 sm:p-8">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-heading text-xl font-bold text-ink">
                Interactive Preview: {demo.channel.title}
              </h2>
              <DemoBadge />
            </div>
            <p className="mt-1 text-xs text-ink-2">{demo.disclaimer}</p>
            <div className="mt-5 grid gap-4 sm:grid-cols-3">
              <div className="rounded-button border border-border bg-bg-soft/75 p-4">
                <p className="text-xs font-medium text-ink-2">28-Day Views</p>
                <p className="mt-1 font-heading text-2xl font-bold text-ink">
                  {demo.overview.views.toLocaleString()}
                </p>
              </div>
              <div className="rounded-button border border-border bg-bg-soft/75 p-4">
                <p className="text-xs font-medium text-ink-2">Followers / Subscribers</p>
                <p className="mt-1 font-heading text-2xl font-bold text-ink">
                  {demo.channel.followers.toLocaleString()}
                </p>
              </div>
              <div className="rounded-button border border-border bg-bg-soft/75 p-4">
                <p className="text-xs font-medium text-ink-2">Detected Findings</p>
                <p className="mt-1 font-heading text-2xl font-bold text-ink">
                  {demo.sample_findings.length}
                </p>
              </div>
            </div>
          </section>
        )}

        <section id="how-it-works" className="space-y-5">
          <h2 className="font-heading text-2xl font-bold text-ink">
            One honest closed loop for creator growth
          </h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {CORE_LOOP.map((item) => (
              <div key={item.step} className="card-frosted rounded-card p-5">
                <h3 className="font-heading text-base font-bold text-primary">{item.step}</h3>
                <p className="mt-1.5 text-sm text-ink-2">{item.text}</p>
              </div>
            ))}
          </div>
        </section>

        <section id="trust" className="card-frosted grid gap-6 rounded-card p-6 sm:p-8 md:grid-cols-3">
          <div className="space-y-2">
            <IconTile icon={ShieldCheck} tone="primary" size="sm" />
            <h3 className="font-heading text-sm font-bold text-ink">Official OAuth Only</h3>
            <p className="text-xs text-ink-2">
              Never asks for social passwords and never scrapes creator accounts. Encrypted token
              storage with one-click disconnect.
            </p>
          </div>
          <div className="space-y-2">
            <IconTile icon={TrendingUp} tone="success" size="sm" />
            <h3 className="font-heading text-sm font-bold text-ink">Grounded Metrics Only</h3>
            <p className="text-xs text-ink-2">
              All numbers come directly from code over your synced snapshots. Forecasts show
              honest ranges or <code>insufficient_data</code>.
            </p>
          </div>
          <div className="space-y-2">
            <IconTile icon={Lock} tone="accent" size="sm" />
            <h3 className="font-heading text-sm font-bold text-ink">Full Data Control</h3>
            <p className="text-xs text-ink-2">
              Export your complete history as JSON/CSV anytime or permanently delete your account
              and tokens. Model training consent is off by default.
            </p>
          </div>
        </section>
      </main>

      <footer className="border-t border-border bg-surface/90 py-6 text-center text-xs text-ink-2">
        <p>
          {PRODUCT_NAME} · Honest Creator Analytics · Multilingual Assistant (English, Hindi,
          Marathi, Hinglish)
        </p>
      </footer>
    </div>
  );
}
