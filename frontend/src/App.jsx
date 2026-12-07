import { useEffect, useState } from "react";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import api from "./lib/api";
import { PRODUCT_NAME } from "./lib/constants";

function HomePage() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let active = true;
    api
      .get("/health")
      .then((res) => {
        if (active) setHealth(res.data);
      })
      .catch(() => {
        if (active) setError(true);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="min-h-screen bg-bg text-ink">
      <header className="border-b border-border bg-surface">
        <div className="mx-auto flex max-w-content items-center justify-between px-4 py-4">
          <div className="flex items-center gap-2">
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-input bg-primary text-sm font-bold text-white">
              CL
            </span>
            <span className="font-heading text-lg font-bold">{PRODUCT_NAME}</span>
          </div>
          <nav className="flex items-center gap-4 text-sm font-medium text-ink-2">
            <Link to="/" className="hover:text-primary">
              Home
            </Link>
            <Link
              to="/login"
              className="rounded-button bg-primary px-4 py-2 text-white hover:bg-primary-hover"
            >
              Get Started
            </Link>
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-content px-4 py-12">
        <div className="rounded-card border border-border bg-bg-soft p-8 shadow-card">
          <h1 className="font-heading text-3xl font-bold text-ink">
            Understand your content. Grow with confidence.
          </h1>
          <p className="mt-3 max-w-2xl text-base text-ink-2">
            Connect your YouTube or Instagram account through official OAuth, inspect
            evidence-backed findings, and measure whether recommendations actually worked.
          </p>
          <div className="mt-6 text-sm text-ink-2">
            {health ? (
              <span className="inline-flex items-center gap-2 rounded-input bg-surface px-3 py-1.5 text-success border border-border">
                API connected: {health.product} ({health.env})
              </span>
            ) : error ? (
              <span className="inline-flex items-center gap-2 rounded-input bg-surface px-3 py-1.5 text-warning border border-border">
                API offline — start backend to connect
              </span>
            ) : (
              <span>Checking API status…</span>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}

function PlaceholderAuthPage() {
  return (
    <div className="mx-auto max-w-md px-4 py-16">
      <div className="rounded-card border border-border bg-surface p-6 shadow-card">
        <h1 className="font-heading text-2xl font-bold">{PRODUCT_NAME}</h1>
        <p className="mt-2 text-sm text-ink-2">
          Authentication flows are implemented in Milestone M1.
        </p>
        <Link to="/" className="mt-4 inline-block text-sm font-medium text-primary hover:underline">
          ← Back to home
        </Link>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/login" element={<PlaceholderAuthPage />} />
      </Routes>
    </BrowserRouter>
  );
}
