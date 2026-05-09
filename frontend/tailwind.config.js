/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        vectorstore: "#3b82f6",
        websearch: "#10b981",
        directllm: "#8b5cf6",
        hybrid: "#f59e0b",
      },
    },
  },
  plugins: [],
}

