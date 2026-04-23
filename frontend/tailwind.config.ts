import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}"
  ],
  theme: {
    extend: {
      colors: {
        bgPage: "var(--bg-page)",
        bgSurface: "var(--bg-surface)",
        bgField: "var(--bg-field)",
        accentPrimary: "var(--accent-primary)",
        accentDeep: "var(--accent-deep)",
        accentMid: "var(--accent-mid)",
        muted: "var(--muted)",
        borderSoft: "var(--border-soft)",
        borderAccent: "var(--border-accent)"
      },
      fontFamily: {
        display: ["var(--font-display)", "Segoe UI", "Helvetica Neue", "Arial", "sans-serif"],
        body: ["var(--font-body)", "Segoe UI", "Helvetica Neue", "Arial", "sans-serif"]
      },
      borderRadius: {
        sm: "2px",
        DEFAULT: "3px",
        md: "4px"
      }
    }
  },
  plugins: []
};

export default config;
