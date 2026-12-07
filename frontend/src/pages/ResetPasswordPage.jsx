import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api, { getErrorMessage } from "../lib/api";

export default function ResetPasswordPage() {
  const [params] = useSearchParams();
  const [token, setToken] = useState(params.get("token") || "");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setMessage("");
    setSubmitting(true);
    try {
      const res = await api.post("/auth/reset-password", {
        token,
        new_password: newPassword,
      });
      setMessage(res.data.message);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-bg-soft px-4">
      <div className="w-full max-w-md rounded-card border border-border bg-surface p-6 shadow-card">
        <h1 className="font-heading text-2xl font-bold text-ink">Choose a new password</h1>
        <p className="mt-1 text-sm text-ink-2">
          All active sessions will be signed out after your password is updated.
        </p>

        {message && (
          <div className="mt-4 rounded-input border border-success/40 bg-success/5 px-3.5 py-2.5 text-sm text-success">
            {message}
          </div>
        )}
        {error && (
          <div className="mt-4 rounded-input border border-danger/40 bg-danger/5 px-3.5 py-2.5 text-sm text-danger">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div>
            <label htmlFor="reset-token" className="block text-sm font-medium text-ink">
              Reset token
            </label>
            <input
              id="reset-token"
              type="text"
              required
              value={token}
              onChange={(e) => setToken(e.target.value)}
              className="mt-1 w-full rounded-input border border-border px-3.5 py-2.5 text-sm"
            />
          </div>
          <div>
            <label htmlFor="new-password" className="block text-sm font-medium text-ink">
              New password (min 10 characters)
            </label>
            <input
              id="new-password"
              type="password"
              required
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="mt-1 w-full rounded-input border border-border px-3.5 py-2.5 text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="min-h-[44px] w-full rounded-button bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-hover"
          >
            {submitting ? "Updating…" : "Update password"}
          </button>
        </form>

        <div className="mt-5 text-center text-sm">
          <Link to="/login" className="font-medium text-primary hover:underline">
            Sign in
          </Link>
        </div>
      </div>
    </div>
  );
}
