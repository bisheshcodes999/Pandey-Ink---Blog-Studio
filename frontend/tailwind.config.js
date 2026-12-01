/** Tailwind supplies utility classes only. The visual language (colors,
 * radii, component classes) lives in src/styles/bwa.css; the theme
 * extension below just exposes those CSS variables to Tailwind. */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        bwa: {
          bg: "var(--bwa-bg)",
          surface: "var(--bwa-surface)",
          border: "var(--bwa-border)",
          text: "var(--bwa-text)",
          muted: "var(--bwa-text-muted)",
          faint: "var(--bwa-text-faint)",
          accent: "var(--bwa-accent)",
          accentHover: "var(--bwa-accent-hover)",
          accentSoft: "var(--bwa-accent-soft)",
          success: "var(--bwa-success)",
          warning: "var(--bwa-warning)",
          danger: "var(--bwa-danger)",
        },
      },
      borderRadius: {
        bwaSm: "var(--bwa-radius-sm)",
        bwaMd: "var(--bwa-radius-md)",
        bwaLg: "var(--bwa-radius-lg)",
      },
      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
    },
  },
  plugins: [],
};
