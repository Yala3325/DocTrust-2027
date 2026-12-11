/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        navy: "#102D54",
        primary: "#2563EB",
        secondaryBlue: "#4779EA",
        accentPurple: "#7655D9",
        canvas: "#F4F7FC",
        card: "#FFFFFF",
        ink: "#172B4D",
        muted: "#68768B",
        stroke: "#E5EAF2",
        riskLow: "#16A36A",
        riskMedium: "#F2A43A",
        riskHigh: "#E64D5A",
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', '"Inter"', "system-ui", "sans-serif"],
      },
      boxShadow: {
        card: "0 1px 3px rgba(16, 45, 84, 0.05), 0 6px 18px rgba(16, 45, 84, 0.04)",
        soft: "0 4px 12px rgba(37, 99, 235, 0.14)",
      },
    },
  },
  plugins: [],
};
