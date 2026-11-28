/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./app/**/*.{js,ts,jsx,tsx}", "./components/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: { slate: { 900: "#0F172A" }, verify: "#10B981", amber: { 500: "#F59E0B" }, surface: "#F8FAFC", indigo: { 500: "#6366F1" } },
      fontFamily: { mono: ["IBM Plex Mono", "ui-monospace", "monospace"], sans: ["Inter", "system-ui", "sans-serif"], data: ["JetBrains Mono", "ui-monospace", "monospace"] },
    },
  },
  plugins: [],
};
