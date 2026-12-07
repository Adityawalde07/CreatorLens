import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api, { getErrorMessage } from "../lib/api";
import { PRODUCT_NAME } from "../lib/constants";

export default function VerifyEmailPage() {
  const [params] = useSearchParams();
  const initialToken = params.get("token") || "";
  const [token, setToken] = useState(initialToken);
  const [resendEmail, setResendEmail] = useState("");
  const [status, setStatus] = useState("idle");
  const [message, setMessage] = useState("");

  const handleVerify = async (tok) => {
    if (!tok) return;
    setStatus("loading");
    setMessage("");
    try {
      await api.post("/auth/verify-email", { token: tok });
      setStatus("success");
      setMessage("Your email is verified! You can now connect your creator channels.");
    } catch (err) {
      setStatus("error");
      setMessage(getErrorMessage(err, "Verification link is invalid or expired."));
    }
  };

  useEffect(() => {
    if (initialToken) {
      handleVerify(initialToken);
    }
  }, [initialToken]);

  const handleResend = async (e) => {
    e.preventDefault();
    setMessage("");
    try {
      const res = await api.post("/auth/resend-verification", { email: resendEmail });
      setStatus("info");
      setMessage(res.data.message);
    } catch (err) {
      setStatus("error");
      setMessage(getErrorMessage(err));
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-bg-soft px-4">
      <div className="w-full max-w-md rounded-card border border-border bg-surface p-6 shadow-card">
        <h1 className="font-heading text-2xl font-bold text-ink">{PRODUCT_NAME}</h1>
        <h2 className="mt-1 text-base font-semibold text-ink">Verify your email</h2>

        {message && (
          <div
            role="status"
            className={`mt-4 rounded-input border px-3.5 py-2.5 text-sm ${
              status === "success"
                ? "border-success/40 bg-success/5 text-success"
                : status === "error"
                  ? "border-danger/40 bg-danger/5 text-danger"
                  : "border-border bg-bg-soft text-ink"
            }`}
          >
            {message}
          </div>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleVerify(token);
          }}
          className="mt-4 space-y-3"
        >
          <label htmlFor="verify-token" className="block text-sm font-medium text-ink">
            Verification token
          </label>
          <input
            id="verify-token"
            type="text"
            required
            value={token}
            onChange={(e) => setToken(e.target.value)}
            placeholder="Paste token from email"
            className="w-full rounded-input border border-border px-3.5 py-2.5 text-sm"
          />
          <button
            type="submit"
            disabled={status === "loading"}
            className="min-h-[44px] w-full rounded-button bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-hover"
          >
            Verify Email
          </button>
        </form>

        <form onSubmit={handleResend} className="mt-6 border-t border-border pt-4 space-y-3">
          <label htmlFor="resend-email" className="block text-xs font-medium text-ink-2">
            Need a new verification link?
          </label>
          <div className="flex gap-2">
            <input
              id="resend-email"
              type="email"
              required
              value={resendEmail}
              onChange={(e) => setResendEmail(e.target.value)}
              placeholder="you@example.com"
              className="flex-1 rounded-input border border-border px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="min-h-[44px] rounded-button border border-border bg-bg-soft px-3 py-2 text-xs font-semibold text-ink hover:border-primary"
            >
              Resend
            </button>
          </div>
        </form>

        <div className="mt-5 text-center text-sm">
          <Link to="/login" className="font-medium text-primary hover:underline">
            Back to login
          </Link>
        </div>
      </div>
    </div>
  );
}
