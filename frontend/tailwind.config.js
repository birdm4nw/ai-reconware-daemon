/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // IndiGO-inspired palette
        background: "#020817",
        surface: "#0a1628",
        card: {
          DEFAULT: "rgba(15, 23, 42, 0.6)",
          solid: "#0f172a",
        },
        border: "rgba(99, 102, 241, 0.12)",
        "border-hover": "rgba(99, 102, 241, 0.25)",
        indigo: {
          50: "#eef2ff",
          100: "#e0e7ff",
          200: "#c7d2fe",
          300: "#a5b4fc",
          400: "#818cf8",
          500: "#6366f1",
          600: "#4f46e5",
          700: "#4338ca",
          800: "#3730a3",
          900: "#312e81",
          950: "#1e1b4b",
        },
        fuchsia: {
          400: "#e879f9",
          500: "#d946ef",
          600: "#c026d3",
        },
      },
      fontFamily: {
        sans: ["'Poppins'", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "monospace"],
      },
      backgroundImage: {
        "gradient-radial": "radial-gradient(var(--tw-gradient-stops))",
        "glow-indigo": "radial-gradient(600px circle at var(--glow-x, 50%) var(--glow-y, 0%), rgba(99, 102, 241, 0.08), transparent 60%)",
        "glow-fuchsia": "radial-gradient(400px circle at 80% 20%, rgba(192, 38, 211, 0.06), transparent 60%)",
      },
      boxShadow: {
        glow: "0 0 40px -10px rgba(99, 102, 241, 0.3)",
        "glow-sm": "0 0 20px -5px rgba(99, 102, 241, 0.2)",
        "glow-fuchsia": "0 0 30px -8px rgba(192, 38, 211, 0.25)",
      },
      animation: {
        "pulse-slow": "pulse 4s cubic-bezier(0.4, 0, 0.6, 1) infinite",
      },
    },
  },
  plugins: [],
};
