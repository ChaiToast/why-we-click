import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/lib/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        paper: "#F1F2FB",
        paperAlt: "#E6E8F8",
        ink: "#1A1445",
        inkMuted: "#58547D",
        hairline: "#D8D9EC",
        stage: "#3D2FE0",
        stageDeep: "#241A9C",
        gold: "#FFC933",
        accentOwned: "#D6336C",
        accentSponsor: "#1C7ED6",
        accentHybrid: "#8A6B00",
        accentZero: "#0B7A55",
      },
      fontFamily: {
        display: ["var(--font-display)", "system-ui", "sans-serif"],
        sans: ["var(--font-body)", "system-ui", "sans-serif"],
      },
      boxShadow: {
        lift: "0 18px 40px -20px rgb(26 20 69 / 0.45)",
      },
    },
  },
  plugins: [],
};

export default config;
