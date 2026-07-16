import type { Config } from "tailwindcss";

/**
 * AEGIS Design Tokens
 * ---------------------
 * Palette: near-black tactical HUD, not decoration — this is a command
 * console meant to be stared at for hours, so contrast and a calm base
 * matter more than flourish. Cyan = nominal/live. Amber = elevated.
 * Signal-red = critical. Violet is reserved ONLY for AI-generated content
 * (Commander explanations, agent reasoning) so analysts can visually tell
 * "the machine said this" apart from raw telemetry at a glance.
 */
const config: Config = {
  darkMode: "class",
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        void: "#0A0E14",
        surface: "#10161F",
        "surface-raised": "#151C27",
        line: "#1E2733",
        "line-bright": "#2A3644",
        cyan: {
          DEFAULT: "#4CE0D2",
          dim: "#2A8A80",
        },
        amber: {
          DEFAULT: "#F5A623",
          dim: "#8F6316",
        },
        signal: {
          DEFAULT: "#FF4757",
          dim: "#8C2530",
        },
        violet: {
          DEFAULT: "#8B7FD6",
          dim: "#4F4877",
        },
        ink: {
          primary: "#E8EDF2",
          muted: "#8792A0",
          faint: "#4A5461",
        },
      },
      fontFamily: {
        display: ["var(--font-display)", "sans-serif"],
        body: ["var(--font-body)", "sans-serif"],
        mono: ["var(--font-mono)", "monospace"],
      },
      keyframes: {
        pulse_ring: {
          "0%": { transform: "scale(0.9)", opacity: "0.8" },
          "70%": { transform: "scale(1.6)", opacity: "0" },
          "100%": { transform: "scale(1.6)", opacity: "0" },
        },
        scan: {
          "0%": { backgroundPosition: "0% 0%" },
          "100%": { backgroundPosition: "0% -200%" },
        },
        blink: {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.35" },
        },
      },
      animation: {
        pulse_ring: "pulse_ring 2s cubic-bezier(0.2, 0.6, 0.4, 1) infinite",
        scan: "scan 6s linear infinite",
        blink: "blink 1.6s ease-in-out infinite",
      },
    },
  },
  plugins: [require("tailwindcss-animate")],
};

export default config;
