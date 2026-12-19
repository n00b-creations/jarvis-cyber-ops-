import tailwindcssAnimate from "tailwindcss-animate";

/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  corePlugins: { preflight: false },
  theme: { extend: { colors: { ops: { ink: "#07111f", panel: "#0c1a29", teal: "#55e2d0" } } } },
  plugins: [tailwindcssAnimate],
};
