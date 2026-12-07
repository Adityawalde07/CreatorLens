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
        accent: "var(--accent)",
        success: "var(--success)",
        warning: "var(--warning)",
        danger: "var(--danger)",
      },
      fontFamily: {
        heading: ["'Plus Jakarta Sans'", "Inter", "'Noto Sans Devanagari'", "system-ui", "sans-serif"],
        sans: ["Inter", "'Noto Sans Devanagari'", "system-ui", "sans-serif"],
      },
      borderRadius: {
        input: "8px",
        button: "12px",
        card: "16px",
      },
      boxShadow: {
        card: "0 2px 12px rgba(31, 27, 58, 0.05)",
        popover: "0 10px 30px rgba(31, 27, 58, 0.12)",
      },
      maxWidth: {
        content: "1200px",
      },
    },
  },
  plugins: [],
};
