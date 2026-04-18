import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}"
  ],
  theme: {
    extend: {
      colors: {
        ink: "#172126",
        sand: "#f7f1e5",
        clay: "#cf7b45",
        sage: "#8aa08a",
        mist: "#dfe7df"
      },
      boxShadow: {
        panel: "0 20px 60px rgba(23, 33, 38, 0.12)"
      },
      borderRadius: {
        "4xl": "2rem"
      }
    }
  },
  plugins: []
};

export default config;

