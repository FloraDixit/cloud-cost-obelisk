import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        obelisk: {
          dark: "#0f172a",
          slate: "#1e293b",
          accent: "#0ea5e9",
          muted: "#64748b",
        },
        navy: {
          DEFAULT: "#003262",
          light: "#1a4d7a",
        },
        strategic: {
          green: "#059669",
          red: "#dc2626",
        },
      },
      fontFamily: {
        sans: [
          "system-ui",
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "Roboto",
          "Helvetica Neue",
          "Arial",
          "sans-serif",
        ],
      },
    },
  },
  plugins: [],
};

export default config;
