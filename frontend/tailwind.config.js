/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        navy: { DEFAULT: "#111827", soft: "#1F2937", deep: "#0B1220" },
        teal: { DEFAULT: "#13B8A6", ink: "#0F766E", deep: "#115E59", mist: "#E6F7F4" },
        lavender: { DEFAULT: "#E9E5FF", ink: "#3B2F86" },
        violet: "#5B4DC7",
        paper: "#F7F8FA",
        ink: "#1F2937",
      },
      fontFamily: {
        display: ["Fraunces", "Georgia", "serif"],
        sans: ["Outfit", "Segoe UI", "sans-serif"],
      },
      boxShadow: {
        card: "0 16px 40px rgba(17, 24, 39, 0.06)",
      },
      borderRadius: {
        card: "1.5rem",
      },
      maxWidth: {
        page: "76rem",
      },
    },
  },
  plugins: [],
};
