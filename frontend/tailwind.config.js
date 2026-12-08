/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        bg: "var(--bg)",
        "bg-soft": "var(--bg-soft)",
        surface: "var(--surface)",
        border: "var(--border)",
        ink: "var(--ink)",
        "ink-2": "var(--ink-2)",
        "ink-muted": "var(--ink-muted)",
        primary: "var(--primary)",
        "primary-hover": "var(--primary-hover)",
        "primary-soft": "var(--primary-soft)",
        accent: "var(--accent)",
        "accent-soft": "var(--accent-soft)",
        success: "var(--success)",
        "success-soft": "var(--success-soft)",
        warning: "var(--warning)",
        "warning-soft": "var(--warning-soft)",
        danger: "var(--danger)",
        "danger-soft": "var(--danger-soft)",
      },
      fontFamily: {
        heading: ["'Plus Jakarta Sans'", "Inter", "'Noto Sans Devanagari'", "system-ui", "sans-serif"],
        sans: ["Inter", "'Noto Sans Devanagari'", "system-ui", "sans-serif"],
      },
      borderRadius: {
        input: "8px",
        button: "12px",
        card: "16px",
        badge: "9999px",
      },
      boxShadow: {
        card: "0 4px 20px rgba(31, 27, 58, 0.05)",
        popover: "0 12px 32px rgba(31, 27, 58, 0.12)",
      },
      maxWidth: {
        content: "1200px",
      },
    },
  },
  plugins: [],
};
